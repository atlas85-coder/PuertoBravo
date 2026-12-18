"""Puente JNI mínimo con la receta Java de TextToSpeech.

No se importa PyJNIus en la cabecera: el escritorio puede importar este módulo
sin tener Android. Java implementa los listeners abstractos y entrega eventos;
la cola y las decisiones de reproducción viven en ``voz_android``.
"""
import threading

from . import registro


_CLASE = "org.puertobravo.ley.PuertoBravoTTS"
_INTERFAZ = "org/puertobravo/ley/PuertoBravoTTS$Receptor"


def _cargar_dependencias():
    """Importa p4a/PyJNIus sólo cuando Android va a abrir la salida."""
    try:
        from android import mActivity
        from android.activity import register_activity_lifecycle_callbacks, unregister_activity_lifecycle_callbacks
        from android.runnable import Runnable
        from jnius import PythonJavaClass, autoclass, java_method
    except (ImportError, ModuleNotFoundError) as error:
        raise RuntimeError("TextToSpeech requiere python-for-android y PyJNIus") from error
    return {
        "activity": mActivity,
        "registrar": register_activity_lifecycle_callbacks,
        "desregistrar": unregister_activity_lifecycle_callbacks,
        "Runnable": Runnable,
        "PythonJavaClass": PythonJavaClass,
        "autoclass": autoclass,
        "java_method": java_method,
    }


def crear_motor(idioma, dependencias=None):
    """Crea el motor real; ``dependencias`` es una frontera para pruebas host."""
    d = _cargar_dependencias() if dependencias is None else dependencias
    cola = ColaEventos()
    base = d["PythonJavaClass"]
    java_method = d["java_method"]

    class ReceptorPython(base):
        __javainterfaces__ = [_INTERFAZ]
        __javacontext__ = "app"

        def __init__(self, eventos):
            super().__init__()
            self.eventos = eventos

        @java_method("(I)V")
        def onInit(self, estado):
            self.eventos.poner(("init", int(estado)))

        @java_method("(Ljava/lang/String;I)V")
        def onIdioma(self, idioma, resultado):
            self.eventos.poner(("idioma", str(idioma), int(resultado)))

        @java_method("(Ljava/lang/String;Ljava/lang/String;I)V")
        def onProgreso(self, tipo, identificador, codigo):
            self.eventos.poner(("progreso", str(tipo), str(identificador), int(codigo)))

        @java_method("(I)V")
        def onFoco(self, cambio):
            self.eventos.poner(("foco", int(cambio)))

        @java_method("(Ljava/lang/String;Ljava/lang/String;)V")
        def onError(self, etapa, detalle):
            self.eventos.poner(("error", str(etapa), str(detalle)))

    receptor = ReceptorPython(cola)
    puente = d["autoclass"](_CLASE)
    motor = MotorJNI(d, puente, receptor, cola, idioma)

    def al_pausar(_activity):
        # El bucle SDL puede estar parado: no esperar a voz.paso() para callar.
        if not motor.fondo_permitido():
            motor.parar()
            motor.liberar_foco()
        cola.poner(("ciclo", "pausa"))

    def al_destruir(_activity):
        motor.cerrar()
        cola.poner(("ciclo", "destruye"))       # _cerrar_java vacía la cola antes

    # p4a mantiene una referencia fuerte al objeto de lifecycle; los callbacks
    # conservan motor y éste conserva receptor mientras Java pueda llamarlos.
    motor.ciclo = d["registrar"](
        onActivityPaused=al_pausar,
        onActivityResumed=lambda _activity: cola.poner(("ciclo", "reanuda")),
        onActivityDestroyed=al_destruir,
    )
    motor.programar_creacion()
    return motor


class ColaEventos:
    """Búfer acotado y seguro entre los hilos de Android y el bucle del juego."""

    def __init__(self, limite=256):
        self._limite = limite
        self._cola = []
        self._candado = threading.Lock()
        self._descartados = 0

    def poner(self, evento):
        with self._candado:
            if len(self._cola) >= self._limite:
                self._descartados += 1
                return False
            self._cola.append(evento)
            return True

    def recoger(self):
        with self._candado:
            eventos = self._cola
            descartados = self._descartados
            self._cola = []
            self._descartados = 0
        if descartados:
            eventos.insert(0, ("error", "eventos", f"{descartados} descartados"))
        return eventos

    def vaciar(self):
        with self._candado:
            self._cola = []
            self._descartados = 0


class MotorJNI:
    """Programación en el hilo UI y transporte de eventos, sin segunda cola TTS."""

    def __init__(self, dependencias, puente, receptor, cola, idioma):
        self._d = dependencias
        self._activity = dependencias["activity"]
        self._puente = puente
        self._receptor = receptor
        self._cola = cola
        self._idioma = idioma
        self._java = None
        self._cerrado = False
        self._permitir_fondo = False
        self.ciclo = None
        self._ajustes = {}
        self._candado_ajustes = threading.Lock()

    def programar_creacion(self):
        self._programar(self._crear)

    def _programar(self, funcion, *args, forzar=False):
        if self._cerrado and not forzar:
            return
        def ejecutar():
            try:
                funcion(*args)
            except Exception as error:
                # El hilo del juego registra el fallo; desde UI sólo se encola,
                # sin texto hablado ni escrituras concurrentes en el registro.
                etapa = getattr(funcion, "__name__", "java")
                self._cola.poner(("error", etapa, type(error).__name__))
        self._d["Runnable"](ejecutar)()

    def _crear(self):
        if self._cerrado:
            return
        self._java = self._puente(self._activity, self._receptor)
        with self._candado_ajustes:
            ajustes = list(self._ajustes.items())
        for metodo, valor in ajustes:
            getattr(self._java, metodo)(valor)
        self._java.inicializar(self._idioma)

    def recoger_eventos(self):
        return self._cola.recoger()

    def set_permitir_fondo(self, permitir):
        self._permitir_fondo = bool(permitir)

    def fondo_permitido(self):
        return self._permitir_fondo

    def _hablar_java(self, identificador, texto, interrumpir):
        if self._java is None:
            self._cola.poner(("error", "hablar", "no_inicializado"))
            return
        self._java.hablar(identificador, texto, bool(interrumpir))

    def hablar(self, identificador, texto, interrumpir):
        self._programar(self._hablar_java, identificador, texto, interrumpir)

    def _llamar_java(self, metodo, *args):
        if self._java is not None:
            getattr(self._java, metodo)(*args)

    def parar(self):
        self._programar(self._llamar_java, "parar")

    def liberar_foco(self):
        self._programar(self._llamar_java, "liberarFoco")

    def _ajustar(self, metodo, valor):
        with self._candado_ajustes:
            self._ajustes[metodo] = valor
        if self._java is not None:
            self._programar(self._llamar_java, metodo, valor)
        # Si Java aún no existe, _crear aplica la caché antes de inicializar TTS.

    def set_rate(self, valor):
        self._ajustar("setRate", float(valor))

    def set_pitch(self, valor):
        self._ajustar("setPitch", float(valor))

    def set_volume(self, valor):
        self._ajustar("setVolume", float(valor))

    def _cerrar_java(self):
        java, self._java = self._java, None
        if java is not None:
            java.cerrar()
        self._cola.vaciar()

    def cerrar(self):
        if self._cerrado:
            return
        self._cerrado = True
        self._programar(self._cerrar_java, forzar=True)
        if self.ciclo is not None:
            try:
                self._d["desregistrar"](self.ciclo)
            except Exception:
                registro.excepcion("voz_android", "No se pudo desregistrar el ciclo de vida de TextToSpeech")
            self.ciclo = None
