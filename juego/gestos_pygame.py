"""Convierte eventos táctiles reales de pygame en gestos del juego.

SDL entrega las coordenadas de ``FINGER*`` normalizadas a la ventana. Aquí se
convierten a dp con el tamaño real de la ventana y la densidad que Android
publica mediante SDL; el recognizador y el mapa de acciones no cambian.
"""
import ctypes
import math
import sys
import time

import pygame

from . import registro
from .gestos_reconocer import Contacto, RecognizadorGestosSimulado
from .plataforma import cargar_biblioteca


_FASES = {
    pygame.FINGERDOWN: "abajo",
    pygame.FINGERMOTION: "mover",
    pygame.FINGERUP: "arriba",
}
_ERRORES_SDL = (AttributeError, OSError, ctypes.ArgumentError, RuntimeError, ValueError)


def _aviso(mensaje):
    registro.aviso("gestos android", mensaje)
    print("PUERTOBRAVO_TOUCH_AVISO=" + mensaje, file=sys.stderr, flush=True)


def _desactivar_raton_sintetico(sdl):
    """Evita que un dedo llegue también como ratón; devuelve si SDL lo aceptó."""
    poner_hint = sdl.SDL_SetHint
    poner_hint.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    poner_hint.restype = ctypes.c_int
    return poner_hint(b"SDL_TOUCH_MOUSE_EVENTS", b"0") == 1


def _densidad_sdl(sdl):
    """Devuelve píxeles por dp y el origen de la medida publicada por Android."""
    consultar = sdl.SDL_GetDisplayDPI
    consultar.argtypes = [
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
    ]
    consultar.restype = ctypes.c_int
    diagonal, horizontal, vertical = (ctypes.c_float() for _ in range(3))
    resultado = consultar(
        0, ctypes.byref(diagonal), ctypes.byref(horizontal), ctypes.byref(vertical),
    )
    if resultado != 0:
        raise RuntimeError(f"SDL_GetDisplayDPI devolvió {resultado}")
    # Android llena ddpi con densityDpi: es la densidad lógica que define dp.
    if math.isfinite(diagonal.value) and diagonal.value > 0:
        return diagonal.value / 160.0, "SDL_densityDpi"
    fisicos = [v.value for v in (horizontal, vertical) if math.isfinite(v.value) and v.value > 0]
    if fisicos:
        return sum(fisicos) / len(fisicos) / 160.0, "SDL_dpi_fisico_reserva"
    raise RuntimeError("SDL_GetDisplayDPI no publicó una densidad positiva")


def crear_entrada_android(app):
    """Configura SDL sin impedir el arranque si una consulta no está disponible."""
    densidad, origen, raton = 1.0, "reserva_no_disponible", "no_comprobado"
    try:
        sdl = cargar_biblioteca("libSDL2.so")
    except OSError as error:
        _aviso(f"No se pudo abrir SDL para configurar el tacto: {error}")
    else:
        try:
            raton = "desactivado" if _desactivar_raton_sintetico(sdl) else "rechazado_por_SDL"
            if raton != "desactivado":
                _aviso("SDL no aceptó SDL_TOUCH_MOUSE_EVENTS=0")
        except _ERRORES_SDL as error:
            _aviso(f"No se pudo desactivar el ratón sintético: {error}")
        try:
            densidad, origen = _densidad_sdl(sdl)
        except _ERRORES_SDL as error:
            _aviso(f"No se pudo consultar el DPI; se usa 1 px/dp sólo como reserva: {error}")
    entrada = EntradaGestosPygame(app, densidad=densidad, origen_densidad=origen)
    print(
        f"PUERTOBRAVO_TOUCH_INICIALIZADO densidad={densidad:.4f} origen={origen} "
        f"raton_sintetico={raton}",
        file=sys.stderr,
        flush=True,
    )
    return entrada


class EntradaGestosPygame:
    """Adapta contactos `FINGER*` y hace vencer los temporizadores del recognizer."""

    def __init__(self, app, *, reloj=None, tamano=None, densidad=1.0,
                 origen_densidad="parámetro"):
        if isinstance(densidad, bool) or not isinstance(densidad, (int, float)):
            raise ValueError("La densidad debe ser un número finito positivo")
        densidad = float(densidad)
        if not math.isfinite(densidad) or densidad <= 0:
            raise ValueError("La densidad debe ser un número finito positivo")
        self.app = app
        self.reconocedor = RecognizadorGestosSimulado()
        self.densidad = densidad
        self.origen_densidad = origen_densidad
        self._reloj = reloj or (lambda: time.monotonic() * 1000.0)
        self._tamano = tamano or pygame.display.get_window_size
        self._activos = {}
        self._siguiente_id = 0
        self._ultimo_ms = 0.0
        self._generacion = 0
        self._diagnosticos = 0

    def _marca(self, ahora_ms=None):
        valor = self._reloj() if ahora_ms is None else ahora_ms
        if isinstance(valor, bool):
            raise ValueError("El reloj táctil debe ser finito y monótono")
        try:
            valor = float(valor)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError("El reloj táctil debe ser finito y monótono") from error
        if not math.isfinite(valor) or valor < self._ultimo_ms:
            raise ValueError("El reloj táctil debe ser finito y monótono")
        self._ultimo_ms = valor
        return valor

    def _posicion_dp(self, ev):
        ancho, alto = self._tamano()
        ancho, alto = float(ancho), float(alto)
        x, y = float(ev.x), float(ev.y)
        if not all(math.isfinite(v) for v in (ancho, alto, x, y)) or ancho <= 0 or alto <= 0:
            raise ValueError("Ventana o coordenada táctil no finita")
        # Un dedo puede salir de la superficie durante un arrastre; SDL normaliza
        # respecto a ella y la frontera útil termina en sus bordes.
        x = max(0.0, min(1.0, x))
        y = max(0.0, min(1.0, y))
        return x * ancho / self.densidad, y * alto / self.densidad

    def _entregar(self, gestos):
        generacion = self._generacion
        for gesto in gestos:
            # Abrir una pantalla cancela la entrada; no debe entregarse después
            # otra fase del gesto que acaba de quedar cancelado.
            if generacion != self._generacion:
                break
            if gesto.tipo not in ("cancelar",) and not (
                    gesto.tipo == "arrastre" and gesto.fase == "mover"):
                print(
                    f"PUERTOBRAVO_GESTO tipo={gesto.tipo} dedos={gesto.dedos} "
                    f"direccion={gesto.direccion} fase={gesto.fase}",
                    file=sys.stderr,
                    flush=True,
                )
            self.app.atender_gesto(gesto)

    def evento(self, ev, ahora_ms=None):
        """Procesa un evento pygame; devuelve True sólo para eventos `FINGER*`."""
        fase = _FASES.get(getattr(ev, "type", None))
        if fase is None:
            return False
        tiempo = self._ultimo_ms
        try:
            tiempo = self._marca(ahora_ms)
            clave = (int(ev.touch_id), int(ev.finger_id))
            x, y = self._posicion_dp(ev)
        except (AttributeError, TypeError, ValueError, OverflowError, pygame.error) as error:
            _aviso(f"Evento táctil inválido; se cancela el gesto: {error}")
            self.cancelar(tiempo)
            return True

        if fase == "abajo" and clave in self._activos:
            _aviso("Contacto duplicado; se reinicia el gesto")
            self.cancelar(tiempo)
        if fase != "abajo" and clave not in self._activos:
            _aviso(f"Contacto sin pulsación previa; se ignora {fase}")
            return True

        if fase == "abajo":
            identidad = self._siguiente_id
            self._siguiente_id += 1
            self._activos[clave] = identidad
        else:
            identidad = self._activos[clave]
        if self._diagnosticos < 12:
            self._diagnosticos += 1
            print(
                f"PUERTOBRAVO_TOUCH_EVENTO tipo={ev.type} fase={fase} "
                f"contacto={identidad} x={x:.2f}dp y={y:.2f}dp tiempo={tiempo:.1f}ms",
                file=sys.stderr,
                flush=True,
            )
        try:
            gestos = self.reconocedor.recibir(Contacto(identidad, fase, x, y, tiempo))
        except ValueError as error:
            # La cola SDL puede perder una suelta si se satura; una secuencia
            # inconsistente no debe cerrar todo el juego.
            _aviso(f"Secuencia táctil inconsistente; se cancela el gesto: {error}")
            self.cancelar(tiempo)
            return True
        if fase == "arriba":
            self._activos.pop(clave, None)
        self._entregar(gestos)
        return True

    def avanzar(self, ahora_ms=None):
        """Emite toques retenidos, mantenimientos y arrastres al vencer su plazo."""
        tiempo = self._marca(ahora_ms)
        self._entregar(self.reconocedor.avanzar(tiempo))

    def cancelar(self, ahora_ms=None):
        """Olvidar contactos y liberar cualquier acción mantenida."""
        tiempo = self._marca(ahora_ms)
        self._generacion += 1
        self._activos.clear()
        self._entregar(self.reconocedor.cancelar(tiempo))
