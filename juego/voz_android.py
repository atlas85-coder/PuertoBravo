"""Cola de voz para TextToSpeech de Android.

Este módulo no importa PyJNIus. ``voz_android_jni`` suministra el motor
asíncrono y esta clase decide la cola, la interrupción y el ciclo de vida. Sólo
se envía una utterance cada vez; las demás esperan a ``onDone``/``onError``.
"""
from collections import deque
from dataclasses import dataclass
import sys
import time

from . import i18n, registro, voz_android_jni


EXITO = 0
COLA_MAX = 32


@dataclass
class _Frase:
    identificador: str
    texto: str
    interrumpir: bool = False
    iniciada: bool = False


def _diagnostico(etiqueta, **datos):
    """Escribe datos técnicos para logcat, nunca el texto de la frase."""
    detalle = " ".join(f"{clave}={valor}" for clave, valor in datos.items())
    print(f"PUERTOBRAVO_TTS_{etiqueta}" + (f" {detalle}" if detalle else ""), file=sys.stderr, flush=True)


class SalidaTTSAndroid:
    """Máquina de estados probada con un motor falso en PC.

    Los eventos del motor son tuplas: ``init``, ``idioma``, ``progreso``,
    ``foco``, ``ciclo`` y ``error``. Los IDs de utterance invalidan callbacks
    de frases interrumpidas; no se usan temporizadores para suponer que una
    frase terminó.
    """

    def __init__(self, motor, idioma):
        self.motor = motor
        self.idioma = idioma
        self._pendientes = deque()
        self._actual = None
        self._contador = 0
        self._estado = "iniciando"
        self._primer_plano = True
        self._foco_ventana = True
        self._foco_audio = True
        self._permitir_fondo = False
        self._aviso_cola = False
        self._creada_en = time.monotonic()
        self.al_fallar = None        # función(etapa): diagnóstico audible en app
        self._eventos_tardios = 0

    @property
    def lista(self):
        return self._estado == "listo"

    @property
    def cerrada(self):
        return self._estado == "cerrado"

    @property
    def pendientes(self):
        return len(self._pendientes)

    def _activa(self):
        """La pérdida de foco de audio se trata al llegar el evento.

        Una frase nueva puede pedir foco otra vez; no se reanuda automáticamente
        lo que fue cancelado al perderlo.
        """
        return self._permitir_fondo or (self._primer_plano and self._foco_ventana)

    def configurar_fondo(self, permitir):
        """Aplica «callar_sin_foco» también a la pausa nativa de Android."""
        permitir = bool(permitir)
        if permitir == self._permitir_fondo or self._estado in ("error", "cerrado"):
            return
        self._permitir_fondo = permitir
        self._llamar("set_permitir_fondo", permitir)
        if not permitir and not (self._primer_plano and self._foco_ventana):
            self._detener("fondo_no_permitido")

    def _avisar(self, mensaje, **datos):
        registro.aviso("voz_android", mensaje, **datos)
        _diagnostico("AVISO", **datos)

    def _fallar(self, etapa, detalle):
        if self._estado in ("error", "cerrado"):
            return
        self._estado = "error"
        self._pendientes.clear()
        self._actual = None
        registro.error("voz_android", "Falló la salida TextToSpeech: " + etapa, etapa=etapa, detalle=detalle)
        _diagnostico("ERROR", etapa=etapa, detalle=detalle)
        if self.al_fallar is not None:
            try:
                self.al_fallar(etapa)
            except Exception:
                pass

    def _llamar(self, metodo, *args):
        try:
            getattr(self.motor, metodo)(*args)
            return True
        except Exception as error:
            registro.excepcion("voz_android", "No se pudo ejecutar " + metodo + " en TextToSpeech", metodo=metodo)
            self._fallar(metodo, type(error).__name__)
            return False

    def _avanzar(self):
        if (self._estado != "listo" or not self._activa() or self._actual is not None
                or not self._pendientes):
            return
        frase = self._pendientes.popleft()
        self._actual = frase
        if not self._llamar("hablar", frase.identificador, frase.texto, frase.interrumpir):
            self._actual = None

    def _terminar(self):
        self._actual = None
        if not self._pendientes:
            self._llamar("liberar_foco")
        self._avanzar()

    def _detener(self, motivo, parar=True):
        self._pendientes.clear()
        self._actual = None
        if parar:
            self._llamar("parar")
        self._llamar("liberar_foco")
        _diagnostico("DETENIDA", motivo=motivo)

    def speak(self, texto, interrupt=False):
        """Admite una frase; devuelve False si la salida no puede aceptarla."""
        if not texto or self._estado in ("error", "cerrado"):
            return False
        if self._estado == "iniciando":
            # Antes de listo no se descarta: se guarda sólo la última frase
            # (la opción actual del menú) y se dice al quedar listo.
            self._contador += 1
            self._pendientes.clear()
            self._pendientes.append(
                _Frase(f"pb-{self._contador}", str(texto), bool(interrupt)))
            return True
        if not self._activa():
            return False
        if interrupt:
            self._actual = None                 # invalida el ID antes de QUEUE_FLUSH
            self._pendientes.clear()
            # Java habla con QUEUE_FLUSH: cancela lo anterior en la misma
            # operación; no hace falta enviar además un stop() previo.
        self._contador += 1
        frase = _Frase(f"pb-{self._contador}", str(texto), bool(interrupt))
        self._pendientes.append(frase)
        while len(self._pendientes) + (self._actual is not None) > COLA_MAX:
            self._pendientes.popleft()
            if not self._aviso_cola:
                self._aviso_cola = True
                self._avisar("La cola de voz superó el límite; se descartó la frase más antigua", limite=COLA_MAX)
        self._avanzar()
        return True

    def callar(self):
        if self._estado != "cerrado":
            self._detener("callar")

    def silence(self):
        self.callar()

    def braille(self, texto):
        """Android TTS no escribe braille; Voz conserva el historial."""
        return False

    def foco(self, presente):
        """Aplica foco de ventana sin reanudar frases ya canceladas."""
        if self._estado == "cerrado":
            return
        self._foco_ventana = bool(presente)
        if not presente:
            if not self._permitir_fondo:
                self._detener("foco_ventana")
            else:
                _diagnostico("FOCO_VENTANA", presente=False, permitido=True)
        else:
            _diagnostico("FOCO_VENTANA", presente=True)
            self._avanzar()

    def ciclo(self, evento):
        """Pausa/reanudación/destrucción llegaron desde p4a."""
        if evento == "pausa":
            if self._estado != "cerrado":
                self._primer_plano = False
                if not self._permitir_fondo:
                    self._detener("pausa")
                else:
                    _diagnostico("PAUSA", permitido=True)
        elif evento == "reanuda":
            if self._estado != "cerrado":
                self._primer_plano = True
                _diagnostico("REANUDA")
                self._avanzar()
        elif evento == "destruye":
            self.cerrar()
        else:
            raise ValueError("Ciclo TextToSpeech desconocido")

    @property
    def estado(self):
        return self._estado

    def paso(self):
        """Procesa en el hilo del juego los callbacks recibidos de Android."""
        if self._estado == "cerrado":
            return
        if (self._estado == "iniciando"
                and time.monotonic() - self._creada_en > 10.0):
            # Ni listo ni error en 10 s: el init nunca volvió. Fallar con
            # diagnóstico audible en vez de silencio eterno.
            self._fallar("init_timeout", "sin_respuesta_10s")
            return
        try:
            eventos = self.motor.recoger_eventos()
        except Exception as error:
            registro.excepcion("voz_android", "No se pudieron leer los eventos de TextToSpeech")
            self._fallar("eventos", type(error).__name__)
            return
        for evento in eventos or ():
            if self._estado in ("error", "cerrado"):
                break
            try:
                self._procesar(evento)
            except Exception as error:
                registro.excepcion("voz_android", "Evento de TextToSpeech no válido", tipo=type(error).__name__)
                self._fallar("evento", type(error).__name__)
                break

    def _procesar(self, evento):
        if not isinstance(evento, (tuple, list)) or not evento:
            raise ValueError("Evento vacío")
        tipo = evento[0]
        if tipo == "init" and len(evento) == 2:
            if self._estado != "iniciando":
                _diagnostico("INIT_TARDIO", estado=evento[1])
                return
            if evento[1] == EXITO:
                self._estado = "listo"
                registro.info("voz_android", "TextToSpeech preparado", idioma=self.idioma)
                _diagnostico("LISTO", idioma=self.idioma)
                self._avanzar()
            else:
                self._fallar("init", evento[1])
            return
        if tipo == "idioma" and len(evento) == 3:
            if evento[2] < 0:
                self._avisar("El motor no tiene el idioma pedido; se usa el predeterminado del teléfono",
                             idioma=evento[1], resultado=evento[2])
            return
        if tipo == "error" and len(evento) == 3:
            if evento[1] in ("hablar", "stop", "foco"):
                # Un fallo al hablar una frase no mata la salida para siempre.
                _diagnostico("ERROR_NO_FATAL", etapa=evento[1], detalle=evento[2])
                if self._actual is not None:
                    self._terminar()
                return
            self._fallar(evento[1], evento[2])
            return
        if tipo == "progreso" and len(evento) == 4:
            self._progreso(evento[1], evento[2], evento[3])
            return
        if tipo == "foco" and len(evento) == 2:
            cambio = evento[1]
            self._foco_audio = cambio > 0
            # Perder el foco de audio ya no calla la voz: Java habla igual.
            _diagnostico("FOCO_AUDIO", cambio=cambio)
            return
        if tipo == "ciclo" and len(evento) == 2:
            self.ciclo(evento[1])
            return
        raise ValueError("Evento TextToSpeech desconocido")

    def _progreso(self, tipo, identificador, codigo):
        actual = self._actual
        if actual is None or actual.identificador != identificador:
            self._eventos_tardios += 1
            _diagnostico("EVENTO_TARDIO", tipo=tipo, identificador=identificador)
            return
        if tipo == "start":
            actual.iniciada = True
            _diagnostico("INICIO", identificador=identificador)
            return
        if tipo == "done":
            _diagnostico("FIN", identificador=identificador)
            self._terminar()
            return
        if tipo == "error":
            registro.error("voz_android", "TextToSpeech no pudo reproducir una frase",
                           identificador=identificador, codigo=codigo)
            _diagnostico("ERROR_FRASE", identificador=identificador, codigo=codigo)
            self._terminar()
            return
        if tipo == "stop":
            self._detener("stop_externo", parar=False)
            return
        raise ValueError("Progreso TextToSpeech desconocido")

    def hablando(self):
        """False si ya falló o no queda nada; None con inicialización o pausa."""
        if self._estado == "error":
            return False
        if self._estado == "cerrado":
            return False
        if self._estado != "listo" or not self._activa():
            return None
        return bool(self._actual is not None or self._pendientes)

    def set_rate(self, valor):
        self._llamar("set_rate", max(0.5, min(2.0, float(valor))))

    def set_pitch(self, valor):
        self._llamar("set_pitch", max(0.5, min(2.0, float(valor))))

    def set_volume(self, valor):
        self._llamar("set_volume", max(0.0, min(1.0, float(valor))))

    def cerrar(self):
        if self._estado == "cerrado":
            return
        self._estado = "cerrado"
        self._pendientes.clear()
        self._actual = None
        try:
            self.motor.parar()
            self.motor.liberar_foco()
            self.motor.cerrar()
        except Exception as error:
            registro.excepcion("voz_android", "No se pudo cerrar TextToSpeech", error=type(error).__name__)
        _diagnostico("CERRADA")


def crear_salida(idioma=None, motor=None):
    """Crea la salida real en Android; ``motor`` permite sustituirla en pruebas."""
    idioma = (idioma or i18n.actual() or i18n.ORIGEN).replace("_", "-")
    if motor is None:
        motor = voz_android_jni.crear_motor(idioma)
    return SalidaTTSAndroid(motor, idioma)
