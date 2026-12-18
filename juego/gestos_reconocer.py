"""Recognizer determinista de referencia para pruebas en PC.

Recibe contactos sintéticos en dp y milisegundos; no captura pantallas, no usa
pygame y no representa un capturador Android. Implementa una máquina de estados
pequeña para ejercitar el mapa aprobado y sus cancelaciones. Los valores de 48 dp
y 500 ms son los valores de partida aprobados. Los demás tiempos y el radio de
normalización son parámetros técnicos provisionales, sujetos a validación real.

Coordenadas de entrada: `y` crece hacia abajo, como en una pantalla. Los eventos
`arrastre` de salida usan `y` positiva hacia arriba, como espera `Mando`.
"""
from dataclasses import dataclass
import math

from .gestos_modelo import Gesto

UMBRAL_DP = 48.0
MANTENIMIENTO_MS = 500.0
DOBLE_TOQUE_MS = 300.0          # provisional: el mapa no fija este tiempo
DESLIZAMIENTO_MS = 250.0        # provisional: ventana para terminar un deslizamiento
ARRASTRE_MS = 180.0             # provisional: candidato que pasa a palanca
RADIO_ARRASTRE_DP = 96.0        # provisional: desplazamiento que equivale a 1.0

_FASES_ENTRADA = frozenset(("abajo", "mover", "arriba", "cancelar"))
_DIRECCIONES = frozenset(("arriba", "abajo", "izquierda", "derecha"))
_DESLIZAMIENTOS = {
    1: _DIRECCIONES,
    2: _DIRECCIONES,
    3: frozenset(("arriba", "abajo")),
}


@dataclass(frozen=True)
class Contacto:
    """Un contacto sintético; `tiempo` es monótono y está en milisegundos."""

    id: int
    fase: str                  # abajo, mover, arriba o cancelar
    x: float
    y: float
    tiempo: float


@dataclass
class _Estado:
    x0: float
    y0: float
    x: float
    y: float
    inicio: float
    max_distancia: float = 0.0

    @property
    def dx(self):
        return self.x - self.x0

    @property
    def dy(self):
        return self.y - self.y0

    def mover(self, x, y):
        self.x, self.y = x, y
        self.max_distancia = max(self.max_distancia, math.hypot(self.dx, self.dy))

    def reiniciar(self, x, y, tiempo):
        self.x0, self.y0 = x, y
        self.x, self.y = x, y
        self.inicio = tiempo
        self.max_distancia = 0.0


@dataclass
class _Grupo:
    estados: dict
    activos: set
    inicio: float
    quieto_desde: float
    max_dedos: int
    modo: str = "pendiente"       # pendiente, candidato, mantenimiento1/2, arrastre, descartado
    candidato_desde: float | None = None
    direccion: str | None = None
    modificadores: set | None = None
    tercero: int | None = None
    tercero_inicio: float | None = None
    tercero_desde: float | None = None
    tercero_direccion: str | None = None
    tercero_modo: str = "pendiente"


@dataclass
class _Pendiente:
    gesto: Gesto
    limite: float
    x: float
    y: float


class RecognizadorGestosSimulado:
    """Máquina de estados sin E/S; cada llamada devuelve una lista de `Gesto`.

    Un toque de un dedo se retiene durante la ventana de doble toque. Por eso un
    toque simple se emite con `avanzar()` al vencer esa ventana, no al levantarlo.
    `cancelar()` descarta ese toque pendiente y emite un `Gesto("cancelar")` para
    que el traductor libere todo lo mantenido.
    """

    def __init__(self, umbral_dp=UMBRAL_DP, mantenimiento_ms=MANTENIMIENTO_MS,
                 doble_toque_ms=DOBLE_TOQUE_MS, deslizamiento_ms=DESLIZAMIENTO_MS,
                 arrastre_ms=ARRASTRE_MS, radio_arrastre_dp=RADIO_ARRASTRE_DP):
        valores = (umbral_dp, mantenimiento_ms, doble_toque_ms, deslizamiento_ms,
                   arrastre_ms, radio_arrastre_dp)
        try:
            convertidos = [self._finito(v, "umbral") for v in valores]
        except ValueError as e:
            raise ValueError("Umbrales finitos y no negativos; radio de arrastre positivo") from e
        if any(v < 0 for v in convertidos) or convertidos[-1] <= 0:
            raise ValueError("Umbrales finitos y no negativos; radio de arrastre positivo")
        (self.umbral_dp, self.mantenimiento_ms, self.doble_toque_ms,
         self.deslizamiento_ms, self.arrastre_ms, self.radio_arrastre_dp) = convertidos
        self._grupo = None
        self._pendiente = None
        self._ultimo_tiempo = None

    @staticmethod
    def _finito(valor, nombre):
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ValueError(f"{nombre} debe ser finito")
        try:
            valor = float(valor)
        except (OverflowError, ValueError) as e:
            raise ValueError(f"{nombre} debe ser finito") from e
        if not math.isfinite(valor):
            raise ValueError(f"{nombre} debe ser finito")
        return valor

    def _validar_tiempo(self, tiempo):
        tiempo = self._finito(tiempo, "tiempo")
        if self._ultimo_tiempo is not None and tiempo < self._ultimo_tiempo:
            raise ValueError("El tiempo de los contactos debe ser monótono")
        return tiempo

    def recibir(self, contacto):
        """Procesa un `Contacto` y devuelve los eventos semánticos producidos."""
        if not isinstance(contacto, Contacto):
            raise ValueError("Se esperaba un Contacto")
        if type(contacto.id) is not int or contacto.id < 0:
            raise ValueError("El id de contacto debe ser un entero no negativo")
        if not isinstance(contacto.fase, str) or contacto.fase not in _FASES_ENTRADA:
            raise ValueError("Fase de contacto desconocida")
        x = self._finito(contacto.x, "x")
        y = self._finito(contacto.y, "y")
        tiempo = self._validar_tiempo(contacto.tiempo)
        if contacto.fase == "cancelar":
            return self._cancelar_en(tiempo)
        if contacto.fase == "abajo":
            grupo = self._grupo
            contacto_antes = (grupo is not None and len(grupo.activos) == 1
                              and grupo.modo in ("pendiente", "candidato"))
            if contacto_antes:
                # Un segundo dedo que llega en el borde forma un acorde nuevo;
                # no debe activarse antes el mantenimiento del dedo anterior.
                salida = self._abajo(contacto.id, x, y, tiempo)
                salida.extend(self._avanzar_interno(tiempo, prioridad_contacto=True))
            else:
                # Con dos dedos quietos, el temporizador debe reconocer primero
                # Mayúsculas para que el nuevo contacto sea el tercero combinado.
                salida = self._avanzar_interno(tiempo, prioridad_contacto=True)
                salida.extend(self._abajo(contacto.id, x, y, tiempo))
        elif contacto.fase == "mover":
            # La muestra de movimiento tiene prioridad sobre un temporizador que
            # vence en la misma marca de tiempo.
            salida = self._mover(contacto.id, x, y, tiempo)
            salida.extend(self._avanzar_interno(tiempo, prioridad_contacto=True))
        else:
            salida = self._preparar_arriba(contacto.id, x, y, tiempo)
            salida.extend(self._avanzar_interno(tiempo, prioridad_contacto=True))
            salida.extend(self._arriba(contacto.id, x, y, tiempo))
        self._ultimo_tiempo = tiempo
        return salida

    def avanzar(self, ahora_ms):
        """Hace vencer mantenimientos, arrastres y la ventana de doble toque."""
        tiempo = self._validar_tiempo(ahora_ms)
        salida = self._avanzar_interno(tiempo)
        self._ultimo_tiempo = tiempo
        return salida

    def cancelar(self, ahora_ms=None):
        """Cancelación de foco, rotación, suspensión o contacto; libera el traductor."""
        tiempo = self._ultimo_tiempo if ahora_ms is None else self._validar_tiempo(ahora_ms)
        if tiempo is None:
            tiempo = 0.0
        return self._cancelar_en(tiempo)

    def perder_foco(self, ahora_ms=None):
        return self.cancelar(ahora_ms)

    def _cancelar_en(self, tiempo):
        self._grupo = None
        self._pendiente = None
        self._ultimo_tiempo = tiempo
        return [Gesto("cancelar")]

    def _tomar_pendiente(self):
        if self._pendiente is None:
            return []
        gesto = self._pendiente.gesto
        self._pendiente = None
        return [gesto]

    def _nuevo_estado(self, x, y, tiempo):
        return _Estado(x, y, x, y, tiempo)

    def _nuevo_grupo(self, estados, tiempo, modo="pendiente"):
        return _Grupo(estados=estados, activos=set(estados), inicio=tiempo,
                      quieto_desde=tiempo, max_dedos=len(estados), modo=modo)

    def _reiniciar_con_nuevo(self, grupo, nuevo_id, x, y, tiempo, modo="pendiente"):
        estados = {}
        for identidad in grupo.activos:
            estado = grupo.estados[identidad]
            estado.reiniciar(estado.x, estado.y, tiempo)
            estados[identidad] = estado
        estados[nuevo_id] = self._nuevo_estado(x, y, tiempo)
        return self._nuevo_grupo(estados, tiempo, modo)

    def _abajo(self, identidad, x, y, tiempo):
        estado = self._nuevo_estado(x, y, tiempo)
        grupo = self._grupo
        if grupo is None:
            self._grupo = self._nuevo_grupo({identidad: estado}, tiempo)
            return []
        if identidad in grupo.activos:
            raise ValueError("Contacto duplicado mientras sigue activo")

        if grupo.modo == "mantenimiento2" and grupo.tercero is None and len(grupo.activos) == 2:
            grupo.estados[identidad] = estado
            grupo.activos.add(identidad)
            grupo.tercero = identidad
            grupo.tercero_inicio = tiempo
            grupo.tercero_desde = None
            grupo.tercero_direccion = None
            grupo.tercero_modo = "pendiente"
            return []

        if grupo.modo in ("mantenimiento1", "mantenimiento2", "arrastre"):
            salida = self._cancelar_modo(grupo)
            self._grupo = self._reiniciar_con_nuevo(grupo, identidad, x, y, tiempo)
            return salida

        if grupo.modo == "descartado":
            grupo.estados[identidad] = estado
            grupo.activos.add(identidad)
            grupo.max_dedos = max(grupo.max_dedos, len(grupo.activos))
            return []

        # Otro dedo convierte el posible segundo toque en un gesto múltiple.
        salida = self._tomar_pendiente()
        self._grupo = self._reiniciar_con_nuevo(grupo, identidad, x, y, tiempo)
        return salida

    def _estados_base(self, grupo):
        identificadores = grupo.modificadores if grupo.modificadores is not None else grupo.estados.keys()
        return [grupo.estados[i] for i in identificadores if i in grupo.estados]

    def _maximo_base(self, grupo):
        return max((e.max_distancia for e in self._estados_base(grupo)), default=0.0)

    def _vector_base(self, grupo):
        estados = self._estados_base(grupo)
        if not estados:
            return 0.0, 0.0
        return (sum(e.dx for e in estados) / len(estados),
                sum(e.dy for e in estados) / len(estados))

    @staticmethod
    def _direccion(dx, dy):
        if abs(dx) >= abs(dy):
            return "derecha" if dx >= 0 else "izquierda"
        return "abajo" if dy >= 0 else "arriba"

    def _actualizar_candidato(self, grupo, tiempo):
        if grupo.modo not in ("pendiente", "candidato"):
            return []
        dx, dy = self._vector_base(grupo)
        if math.hypot(dx, dy) < self.umbral_dp:
            return []
        salida = []
        if grupo.modo == "pendiente":
            salida.extend(self._tomar_pendiente())
            grupo.modo = "candidato"
            grupo.candidato_desde = tiempo
        grupo.direccion = self._direccion(dx, dy)
        return salida

    def _mover(self, identidad, x, y, tiempo):
        grupo = self._grupo
        if grupo is None or identidad not in grupo.activos:
            raise ValueError("Movimiento de un contacto desconocido")
        self._actualizar_posicion(grupo, identidad, x, y, tiempo)
        return self._preparar_movimiento(grupo, identidad, tiempo)

    def _preparar_arriba(self, identidad, x, y, tiempo):
        grupo = self._grupo
        if grupo is None or identidad not in grupo.activos:
            raise ValueError("Suelta de un contacto desconocido")
        self._actualizar_posicion(grupo, identidad, x, y, tiempo)
        return self._preparar_movimiento(grupo, identidad, tiempo, es_suelta=True)

    @staticmethod
    def _actualizar_posicion(grupo, identidad, x, y, tiempo):
        estado = grupo.estados[identidad]
        if grupo.modo == "pendiente" and (x != estado.x or y != estado.y):
            grupo.quieto_desde = tiempo
        estado.mover(x, y)

    def _preparar_movimiento(self, grupo, identidad, tiempo, es_suelta=False):
        estado = grupo.estados[identidad]
        if grupo.modo == "mantenimiento2" and identidad == grupo.tercero:
            return self._mover_tercero(grupo, tiempo)
        if grupo.modo == "mantenimiento2":
            if identidad in (grupo.modificadores or ()) and estado.max_distancia >= self.umbral_dp:
                grupo.modo = "descartado"
                grupo.tercero = None
                return [Gesto("mantenimiento", 2, fase="cancelar")]
            return []
        if grupo.modo == "mantenimiento1":
            if estado.max_distancia >= self.umbral_dp:
                grupo.modo = "arrastre"
                grupo.candidato_desde = tiempo
                return [Gesto("mantenimiento", 1, fase="cancelar"),
                        self._evento_arrastre(grupo, "inicio")]
            return []
        if grupo.modo == "arrastre":
            return [] if es_suelta else [self._evento_arrastre(grupo, "mover")]
        return self._actualizar_candidato(grupo, tiempo)

    def _mover_tercero(self, grupo, tiempo):
        if grupo.tercero_modo == "descartado":
            return []
        estado = grupo.estados[grupo.tercero]
        if estado.max_distancia >= self.umbral_dp:
            if grupo.tercero_modo == "pendiente":
                grupo.tercero_modo = "candidato"
                grupo.tercero_desde = tiempo
            grupo.tercero_direccion = self._direccion(estado.dx, estado.dy)
        return []

    def _evento_arrastre(self, grupo, fase):
        identificadores = list(grupo.activos) or list(grupo.estados)
        estado = grupo.estados[identificadores[0]]
        x = max(-1.0, min(1.0, estado.dx / self.radio_arrastre_dp))
        y = max(-1.0, min(1.0, -estado.dy / self.radio_arrastre_dp))
        return Gesto("arrastre", 1, fase=fase, x=x, y=y)

    def _cancelar_modo(self, grupo):
        if grupo.modo == "mantenimiento1":
            return [Gesto("mantenimiento", 1, fase="cancelar")]
        if grupo.modo == "mantenimiento2":
            return [Gesto("mantenimiento", 2, fase="cancelar")]
        if grupo.modo == "arrastre":
            return [self._evento_arrastre(grupo, "cancelar")]
        return []

    def _arriba(self, identidad, x, y, tiempo):
        grupo = self._grupo
        if grupo is None or identidad not in grupo.activos:
            raise ValueError("Suelta de un contacto desconocido")
        salida = []
        grupo.activos.discard(identidad)

        if grupo.modo == "mantenimiento2" and identidad == grupo.tercero:
            salida.extend(self._finalizar_tercero(grupo, identidad, tiempo))
            grupo.estados.pop(identidad, None)
            grupo.tercero = None
            grupo.tercero_inicio = None
            grupo.tercero_desde = None
            grupo.tercero_direccion = None
            grupo.tercero_modo = "pendiente"
            if not grupo.activos:
                self._grupo = None
            return salida

        if grupo.modo == "mantenimiento2":
            if identidad in (grupo.modificadores or ()):
                salida.append(Gesto("mantenimiento", 2, fase="fin"))
            grupo.modo = "descartado"
            grupo.tercero = None
            if not grupo.activos:
                self._grupo = None
            return salida

        if grupo.modo == "mantenimiento1":
            salida.append(Gesto("mantenimiento", 1, fase="fin"))
            if not grupo.activos:
                self._grupo = None
            return salida

        if grupo.modo == "arrastre":
            salida.append(self._evento_arrastre(grupo, "fin" if not grupo.activos else "cancelar"))
            if not grupo.activos:
                self._grupo = None
            return salida

        if grupo.modo == "descartado":
            if not grupo.activos:
                self._grupo = None
            return salida

        if grupo.activos:
            return salida                 # se espera al último dedo del grupo
        salida.extend(self._finalizar_grupo(grupo, tiempo))
        return salida

    def _finalizar_tercero(self, grupo, identidad, tiempo):
        estado = grupo.estados[identidad]
        if grupo.tercero_modo == "candidato":
            if (grupo.tercero_direccion in ("arriba", "abajo")
                    and tiempo - grupo.tercero_desde <= self.deslizamiento_ms):
                return [Gesto("deslizamiento", 1, grupo.tercero_direccion,
                              modificador="mayus")]
            return []
        if (grupo.tercero_modo == "pendiente" and estado.max_distancia < self.umbral_dp
                and tiempo - grupo.tercero_inicio < self.mantenimiento_ms):
            return [Gesto("toque", 1, modificador="mayus")]
        return []

    def _finalizar_grupo(self, grupo, tiempo):
        salida = []
        if grupo.modo == "candidato":
            salida.extend(self._tomar_pendiente())
            if (grupo.direccion in _DESLIZAMIENTOS.get(grupo.max_dedos, ())
                    and tiempo - grupo.candidato_desde <= self.deslizamiento_ms):
                salida.append(Gesto("deslizamiento", grupo.max_dedos, grupo.direccion))
            self._grupo = None
            return salida

        if grupo.modo != "pendiente" or tiempo - grupo.inicio >= self.mantenimiento_ms:
            self._grupo = None
            return salida
        if self._maximo_base(grupo) >= self.umbral_dp:
            self._grupo = None
            return salida

        if grupo.max_dedos == 1:
            estado = next(iter(grupo.estados.values()))
            if (self._pendiente is not None and tiempo <= self._pendiente.limite
                    and math.hypot(estado.x - self._pendiente.x, estado.y - self._pendiente.y) <= self.umbral_dp):
                self._pendiente = None
                self._grupo = None
                return [Gesto("doble_toque", 1)]
            salida.extend(self._tomar_pendiente())
            self._pendiente = _Pendiente(Gesto("toque", 1), tiempo + self.doble_toque_ms,
                                         estado.x, estado.y)
            self._grupo = None
            return salida

        if grupo.max_dedos in (2, 3):
            salida.extend(self._tomar_pendiente())
            salida.append(Gesto("toque", grupo.max_dedos))
        self._grupo = None
        return salida

    def _avanzar_interno(self, tiempo, prioridad_contacto=False):
        salida = []
        # En la misma marca de tiempo, un contacto puede completar un doble toque
        # antes de que venza su ventana. `avanzar()` conserva la expiración normal.
        pendiente_vence = (self._pendiente is not None
                           and (tiempo > self._pendiente.limite
                                or (tiempo == self._pendiente.limite and not prioridad_contacto)))
        if pendiente_vence:
            salida.extend(self._tomar_pendiente())
        grupo = self._grupo
        if grupo is None:
            return salida

        if grupo.modo == "pendiente" and tiempo - grupo.quieto_desde >= self.mantenimiento_ms:
            if self._maximo_base(grupo) >= self.umbral_dp:
                grupo.modo = "descartado"
            elif len(grupo.activos) == 1 and grupo.max_dedos == 1:
                salida.extend(self._tomar_pendiente())
                grupo.modo = "mantenimiento1"
                salida.append(Gesto("mantenimiento", 1, fase="inicio"))
            elif len(grupo.activos) == 2 and grupo.max_dedos == 2:
                salida.extend(self._tomar_pendiente())
                grupo.modo = "mantenimiento2"
                grupo.modificadores = set(grupo.activos)
                salida.append(Gesto("mantenimiento", 2, fase="inicio"))
            else:
                grupo.modo = "descartado"
        elif grupo.modo == "candidato" and tiempo - grupo.candidato_desde >= self.arrastre_ms:
            if len(grupo.activos) == 1 and grupo.max_dedos == 1:
                salida.extend(self._tomar_pendiente())
                grupo.modo = "arrastre"
                salida.append(self._evento_arrastre(grupo, "inicio"))
            else:
                grupo.modo = "descartado"
        elif grupo.modo == "mantenimiento2" and grupo.tercero is not None:
            if grupo.tercero_modo == "candidato" and tiempo - grupo.tercero_desde >= self.arrastre_ms:
                grupo.tercero_modo = "descartado"
            elif (grupo.tercero_modo == "pendiente"
                  and tiempo - grupo.tercero_inicio >= self.mantenimiento_ms):
                grupo.tercero_modo = "descartado"
        return salida
