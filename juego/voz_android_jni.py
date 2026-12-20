"""Puente JNI mínimo con la receta Java de TextToSpeech.

No se importa PyJNIus en la cabecera: el escritorio puede importar este módulo
sin tener Android. Java implementa los listeners abstractos y entrega eventos;
la cola y las decisiones de reproducción viven en ``voz_android``.
"""
import sys
import threading

from . import registro


_CLASE = "org.puertobravo.ley.PuertoBravoTTS"
_INTERFAZ = "org/puertobravo/ley/PuertoBravoTTS$Receptor"


def _diag(etiqueta, detalle=""):
    print(f"PUERTOBRAVO_TTS_{etiqueta} {detalle}".rstrip(), file=sys.stderr, flush=True)


def _cargar_dependencias():
    """Importa p4a/PyJNIus sólo cuando Android va a abrir la salida.

    Cada pieza opcional (ciclo de vida, Runnable, mActivity) se intenta por
    separado: si el bootstrap SDL2 no trae alguna, antes todo el TTS moría
    en silencio dentro del except de voz._iniciar. Ahora se registra cuál
    falta y se sigue con la alternativa.
    """
    try:
        from jnius import PythonJavaClass, autoclass, java_method
    except (ImportError, ModuleNotFoundError) as error:
        _diag("SIN_PYJNIUS", type(error).__name__)
        raise RuntimeError("TextToSpeech requiere PyJNIus") from error
    activity = None
    try:
        from android import mActivity
        activity = mActivity
    except Exception as error:
        _diag("SIN_MACTIVITY", type(error).__name__)
    if activity is None:
        for clase, campo in (("org.libsdl.app.SDLActivity", "mSingleton"),
                             ("org.kivy.android.PythonActivity", "mActivity")):
            try:
                activity = getattr(autoclass(clase), campo)
                _diag("ACTIVITY_ALTERNATIVA", clase)
                break
            except Exception as error:
                _diag("ACTIVITY_FALLO", clase + " " + type(error).__name__)
    if activity is None:
        raise RuntimeError("Sin Activity de Android para TextToSpeech")
    registrar = desregistrar = None
    try:
        from android.activity import (register_activity_lifecycle_callbacks,
                                      unregister_activity_lifecycle_callbacks)
        registrar, desregistrar = (register_activity_lifecycle_callbacks,
                                   unregister_activity_lifecycle_callbacks)
    except Exception as error:
        _diag("SIN_CICLO_VIDA", type(error).__name__)
    runnable = None
    try:
        from android.runnable import Runnable
        runnable = Runnable
    except Exception as error:
        _diag("SIN_RUNNABLE", type(error).__name__)
    return {
        "activity": activity,
        "registrar": registrar,
        "desregistrar": desregistrar,
        "Runnable": runnable,
        "PythonJavaClass": PythonJavaClass,
        "autoclass": autoclass,
        "java_method": java_method,
    }


def vibrar_diagnostico():
    """Vibración larga inconfundible si la voz no arrancó; nunca lanza."""
    try:
        from jnius import autoclass
        activity = _cargar_dependencias()["activity"]
        vibrador = activity.getSystemService("vibrator")
        patron = autoclass("[J")  # no siempre disponible; se intenta simple
        vibrador.vibrate(600)
    except Exception:
        try:
            from jnius import autoclass
            activity = _cargar_dependencias()["activity"]
            activity.getSystemService("vibrator").vibrate(600)
        except Exception as error:
            _diag("SIN_VIBRACION", type(error).__name__)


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
    try:
        puente = d["autoclass"](_CLASE)
    except Exception as error:
        # La clase está en el dex (verificar_apk lo exige), pero si PyJNIus
        # no la carga se usa TextToSpeech de Android directamente, sin
        # puente propio: hablar importa más que la cola fina.
        _diag("PUENTE_NO_CARGA", type(error).__name__ + "; respaldo directo")
        return _crear_motor_directo(d, cola, idioma)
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
    if d.get("registrar") is not None:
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
        runnable = self._d.get("Runnable")
        if runnable is not None:
            runnable(ejecutar)()
        else:
            # Sin Runnable de p4a: Handler del hilo principal vía PyJNIus.
            try:
                autoclass = self._d["autoclass"]
                handler = autoclass("android.os.Handler")(
                    autoclass("android.os.Looper").getMainLooper())
                base = self._d["PythonJavaClass"]
                java_method = self._d["java_method"]

                class Tarea(base):
                    __javainterfaces__ = ["java/lang/Runnable"]
                    __javacontext__ = "app"

                    @java_method("()V")
                    def run(self):
                        ejecutar()

                tarea = Tarea()
                self._tareas = getattr(self, "_tareas", [])
                self._tareas.append(tarea)
                handler.post(tarea)
            except Exception as error:
                _diag("SIN_HILO_UI", type(error).__name__ + "; se ejecuta directo")
                ejecutar()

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
                if self._d.get("desregistrar") is not None:
                    self._d["desregistrar"](self.ciclo)
            except Exception:
                registro.excepcion("voz_android", "No se pudo desregistrar el ciclo de vida de TextToSpeech")
            self.ciclo = None


class _MotorDirecto:
    """Respaldo sin PuertoBravoTTS: android.speech.tts.TextToSpeech directo.

    Emite progreso done al entregar la frase al motor (su cola interna
    ordena; interrumpir usa QUEUE_FLUSH) para que voz_android no se quede
    esperando un onDone que este respaldo no escucha.
    """

    def __init__(self, dependencias, cola, idioma):
        self._d = dependencias
        self._cola = cola
        self._idioma = idioma
        self._tts = None
        self._listo = False
        self._cerrado = False
        self._ajustes = {}
        self.ciclo = None
        base = dependencias["PythonJavaClass"]
        java_method = dependencias["java_method"]
        cola_local = cola
        motor = self

        class Oyente(base):
            __javainterfaces__ = ["android/speech/tts/TextToSpeech$OnInitListener"]
            __javacontext__ = "app"

            @java_method("(I)V")
            def onInit(self, estado):
                motor._listo = int(estado) == 0
                if motor._listo:
                    motor._aplicar()
                cola_local.poner(("init", int(estado)))

        self._oyente = Oyente()

    def _aplicar(self):
        if self._tts is None:
            return
        autoclass = self._d["autoclass"]
        try:
            locale = autoclass("java.util.Locale").forLanguageTag(
                self._idioma.replace("_", "-"))
            resultado = self._tts.setLanguage(locale)
            if resultado < 0:
                resultado = self._tts.setLanguage(autoclass("java.util.Locale")("es"))
            self._cola.poner(("idioma", self._idioma, int(resultado)))
        except Exception as error:
            _diag("DIRECTO_IDIOMA", type(error).__name__)
        for metodo, valor in self._ajustes.items():
            try:
                getattr(self._tts, metodo)(valor)
            except Exception:
                pass

    def programar_creacion(self):
        try:
            autoclass = self._d["autoclass"]
            contexto = self._d["activity"].getApplicationContext()
            self._tts = autoclass("android.speech.tts.TextToSpeech")(
                contexto, self._oyente)
            _diag("DIRECTO_CREADO")
        except Exception as error:
            _diag("DIRECTO_FALLO", type(error).__name__)
            self._cola.poner(("error", "init", type(error).__name__))

    def recoger_eventos(self):
        return self._cola.recoger()

    def set_permitir_fondo(self, permitir):
        pass

    def fondo_permitido(self):
        return True

    def hablar(self, identificador, texto, interrumpir):
        if self._tts is None or not self._listo:
            self._cola.poner(("error", "hablar", "no_inicializado"))
            return
        try:
            autoclass = self._d["autoclass"]
            parametros = autoclass("android.os.Bundle")()
            parametros.putFloat("volume", float(self._ajustes.get("_volumen", 1.0)))
            modo = 0 if interrumpir else 1  # QUEUE_FLUSH / QUEUE_ADD
            resultado = self._tts.speak(texto, modo, parametros, identificador)
            self._cola.poner(("progreso", "start", identificador, 0))
            self._cola.poner(("progreso",
                              "done" if resultado == 0 else "error",
                              identificador, int(resultado)))
        except Exception as error:
            _diag("DIRECTO_HABLAR", type(error).__name__)
            self._cola.poner(("progreso", "error", identificador, -1))

    def parar(self):
        if self._tts is not None:
            try:
                self._tts.stop()
            except Exception:
                pass

    def liberar_foco(self):
        pass

    def set_rate(self, valor):
        self._ajustes["setSpeechRate"] = float(valor)
        if self._listo:
            self._aplicar()

    def set_pitch(self, valor):
        self._ajustes["setPitch"] = float(valor)
        if self._listo:
            self._aplicar()

    def set_volume(self, valor):
        self._ajustes["_volumen"] = float(valor)

    def cerrar(self):
        self._cerrado = True
        if self._tts is not None:
            try:
                self._tts.shutdown()
            except Exception:
                pass
            self._tts = None


def _crear_motor_directo(dependencias, cola, idioma):
    motor = _MotorDirecto(dependencias, cola, idioma)
    motor.programar_creacion()
    return motor
