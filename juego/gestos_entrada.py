"""Traducción de gestos **ya reconocidos** a la entrada funcional del juego.

La capa táctil/Android reconoce toques, deslizamientos, mantenimientos y arrastres;
este módulo no mide píxeles, dp ni milisegundos. Convierte esos eventos semánticos en
las teclas que ya entienden `App` y `Mando`, sin volver a aplicar la reasignación de
teclado físico ni llamar directamente a acciones de `Partida` o de los menús.

`Gesto.dedos` cuenta los dedos del gesto discreto. Los dos dedos que mantienen
Mayúsculas son un estado aparte: un toque/deslizamiento de un dedo mientras están
mantenidos es la combinación con un tercero descrita en el mapa aprobado. También se
puede marcar explícitamente con `modificador="mayus"` (o `"shift"`). Una combinación
discreta no listada se ignora, en vez de ejecutar por accidente la acción sin el modificador.

En los arrastres, `x` e `y` están normalizados a [-1, 1] e `y` positivo significa
arriba. La palanca virtual de `Mando` aplica la zona muerta, el fondo, la repetición,
el modo giro y las demás reglas ya existentes; aquí no se duplican.
"""
import math

import pygame

from .gestos_modelo import Gesto


# Gesto discreto -> (tecla funcional, modificador del evento). Es una transcripción
# del mapa aprobado; no es una tabla de acciones nueva.
_TECLAS = {
    ("toque", 1, None): (pygame.K_RETURN, 0),
    ("toque", 2, None): (pygame.K_ESCAPE, 0),
    ("toque", 3, None): (pygame.K_F1, 0),
    ("doble_toque", 1, None): (pygame.K_PERIOD, 0),
    ("deslizamiento", 1, "arriba"): (pygame.K_UP, 0),
    ("deslizamiento", 1, "abajo"): (pygame.K_DOWN, 0),
    ("deslizamiento", 1, "izquierda"): (pygame.K_LEFT, 0),
    ("deslizamiento", 1, "derecha"): (pygame.K_RIGHT, 0),
    ("deslizamiento", 2, "arriba"): (pygame.K_PAGEUP, 0),
    ("deslizamiento", 2, "abajo"): (pygame.K_PAGEDOWN, 0),
    ("deslizamiento", 2, "izquierda"): (pygame.K_TAB, pygame.KMOD_SHIFT),
    ("deslizamiento", 2, "derecha"): (pygame.K_TAB, 0),
    ("deslizamiento", 3, "arriba"): (pygame.K_PAGEUP, pygame.KMOD_CTRL),
    ("deslizamiento", 3, "abajo"): (pygame.K_PAGEDOWN, pygame.KMOD_CTRL),
}
_SHIFT = frozenset(("mayus", "shift"))


class TraductorGestos:
    """Mantiene solo el estado de los gestos; no reconoce ni captura eventos táctiles."""

    def __init__(self, app):
        self.app = app
        self._espacio = False
        self._mayus = False
        self._arrastre = False
        # key -> True si este traductor la añadió; False si otra fuente ya la tenía.
        self._mantenidas = {}
        self._epoch = 0                 # una pantalla puede cambiar durante el despacho

    def _es_texto(self):
        from .menus import EntradaTexto
        pila = getattr(self.app, "pila", ())
        return bool(pila) and isinstance(pila[-1], EntradaTexto)

    def _soltar(self, key):
        propia = self._mantenidas.pop(key, False)
        if propia:
            self.app.teclas.discard(key)

    def _pulsar(self, key, mod=0):
        """Pulsación + suelta funcional; durante el evento Shift también está en `app.teclas`."""
        shift_temporal = (bool(mod & pygame.KMOD_SHIFT) and not self._mayus
                          and key != pygame.K_LSHIFT and pygame.K_LSHIFT not in self.app.teclas)
        if shift_temporal:
            self.app.teclas.add(pygame.K_LSHIFT)
        try:
            self.app.mando.tecla_funcional(key, mod)
        finally:
            if shift_temporal:
                self.app.teclas.discard(pygame.K_LSHIFT)
        return True

    def _mantener(self, key, mod=0):
        """Pulsa una tecla mantenida una sola vez y recuerda si debe soltarla."""
        if key in self._mantenidas:
            return
        self._mantenidas[key] = key not in self.app.teclas
        epoch = self._epoch
        self.app.mando.tecla_funcional(key, mod, mantener=True)
        if epoch != self._epoch or key not in self.app.teclas:
            # La pantalla cambió, o App rechazó la tecla: no inventar un mantenimiento.
            self._mantenidas.pop(key, None)

    def cancelar(self):
        """Suelta Espacio, Mayúsculas y la palanca virtual sin ejecutar otra acción."""
        self._epoch += 1
        for key, propia in tuple(self._mantenidas.items()):
            if propia:
                self.app.teclas.discard(key)
        self._mantenidas.clear()
        self._espacio = False
        self._mayus = False
        self._arrastre = False
        soltar = getattr(self.app.mando, "soltar_palanca_virtual", None)
        if soltar is not None:
            soltar()

    def _destino(self, gesto):
        """Devuelve la tecla aprobada, o None si el recognizer envió algo no mapeado."""
        if gesto.modificador is not None and gesto.modificador not in _SHIFT:
            return None
        explicito = gesto.modificador in _SHIFT
        activo = self._mayus or explicito
        tercero = ((gesto.dedos == 1 and activo) or (gesto.dedos == 3 and explicito))
        if activo:
            # Solo las combinaciones del tercero aprobadas. No dejar caer una
            # combinación desconocida en la acción sin Shift, que sería otra acción.
            if tercero and gesto.tipo == "toque":
                return pygame.K_RETURN, pygame.KMOD_SHIFT
            if tercero and gesto.tipo == "deslizamiento" and gesto.direccion in ("arriba", "abajo"):
                key = pygame.K_PAGEUP if gesto.direccion == "arriba" else pygame.K_PAGEDOWN
                return key, pygame.KMOD_SHIFT
            return None
        return _TECLAS.get((gesto.tipo, gesto.dedos, gesto.direccion))

    def atender(self, gesto):
        """Procesa un `Gesto`; devuelve True si se consumió y False si debe ignorarse."""
        if not isinstance(gesto, Gesto):
            return False
        if gesto.tipo == "cancelar":
            self.cancelar()
            return True
        if self._es_texto():
            # TEXTINPUT y la composición del teclado del sistema siguen siendo los únicos
            # responsables de escribir. Una entrada mantenida anterior no debe quedar pisada.
            self.cancelar()
            return False
        if gesto.tipo == "mantenimiento":
            return self._mantenimiento(gesto)
        if gesto.tipo == "arrastre":
            return self._arrastrar(gesto)
        destino = self._destino(gesto)
        if destino is None or gesto.fase != "pulso":
            return False
        return self._pulsar(*destino)

    def _mantenimiento(self, gesto):
        if gesto.dedos not in (1, 2):
            return False
        key = pygame.K_SPACE if gesto.dedos == 1 else pygame.K_LSHIFT
        if gesto.fase == "inicio":
            activo = self._espacio if gesto.dedos == 1 else self._mayus
            if activo:
                return True
            if gesto.dedos == 1:
                self._espacio = True
            else:
                self._mayus = True
            mod = pygame.KMOD_SHIFT if gesto.dedos == 2 or self._mayus else 0
            self._mantener(key, mod)
            activo = key in self._mantenidas
            if gesto.dedos == 1:
                self._espacio = activo
            else:
                self._mayus = activo
            return True
        if gesto.fase in ("fin", "cancelar"):
            if gesto.dedos == 1:
                self._espacio = False
            else:
                self._mayus = False
            self._soltar(key)
            return True
        return False

    def _arrastrar(self, gesto):
        if gesto.dedos != 1:
            return False
        md = self.app.mando
        if gesto.fase in ("fin", "cancelar"):
            # La cancelación no depende de que el recognizer pueda enviar coordenadas.
            self._arrastre = False
            md.soltar_palanca_virtual()
            return True
        if gesto.fase not in ("inicio", "mover"):
            return False
        try:
            valida = math.isfinite(gesto.x) and math.isfinite(gesto.y)
        except (TypeError, ValueError, OverflowError):
            valida = False
        if not valida:
            # No dejar la última posición válida moviendo el juego indefinidamente.
            self._arrastre = False
            md.soltar_palanca_virtual()
            return False
        if gesto.fase == "mover" and not self._arrastre:
            return False
        self._arrastre = True
        md.palanca_virtual(gesto.x, gesto.y, True)
        return True
