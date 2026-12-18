"""Pruebas host del transporte JNI y de la receta TTS; no compilan Android."""
import importlib.util
from pathlib import Path
import sys
import types

from android import compilar_apk
from herramientas import preparar_android
from juego.voz_android_jni import ColaEventos, crear_motor


class PythonJavaClassFalsa:
    def __init__(self):
        pass


def java_method_falso(firma):
    def decorar(funcion):
        funcion.__javasignature__ = firma
        return funcion
    return decorar


class RunnableFalso:
    """Ejecuta la operación como si el hilo UI estuviera disponible."""
    def __init__(self, funcion):
        self.funcion = funcion

    def __call__(self):
        self.funcion()


class PuenteFalso:
    instancias = []

    def __init__(self, activity, receptor):
        self.activity = activity
        self.receptor = receptor
        self.llamadas = []
        PuenteFalso.instancias.append(self)

    def inicializar(self, idioma):
        self.llamadas.append(("inicializar", idioma))
        self.receptor.onInit(0)

    def hablar(self, identificador, texto, interrumpir):
        self.llamadas.append(("hablar", identificador, texto, interrumpir))

    def parar(self):
        self.llamadas.append(("parar",))

    def liberarFoco(self):
        self.llamadas.append(("liberarFoco",))

    def setRate(self, valor):
        self.llamadas.append(("setRate", valor))

    def setPitch(self, valor):
        self.llamadas.append(("setPitch", valor))

    def setVolume(self, valor):
        self.llamadas.append(("setVolume", valor))

    def cerrar(self):
        self.llamadas.append(("cerrar",))


def _dependencias():
    PuenteFalso.instancias = []
    ciclos = {}
    desregistrados = []

    def registrar(**callbacks):
        ciclos.update(callbacks)
        return "ciclo-falso"

    def desregistrar(instancia):
        desregistrados.append(instancia)

    def autoclass(nombre):
        assert nombre == "org.puertobravo.ley.PuertoBravoTTS"
        return PuenteFalso

    dependencias = {
        "activity": object(),
        "registrar": registrar,
        "desregistrar": desregistrar,
        "Runnable": RunnableFalso,
        "PythonJavaClass": PythonJavaClassFalsa,
        "autoclass": autoclass,
        "java_method": java_method_falso,
    }
    return dependencias, ciclos, desregistrados


def test_runnable_aplazado_conserva_orden_de_ajustes_parla_y_cierre():
    dependencias, _, _ = _dependencias()
    programadas = []

    class RunnableAplazado:
        def __init__(self, funcion):
            self.funcion = funcion

        def __call__(self):
            programadas.append(self.funcion)

    dependencias["Runnable"] = RunnableAplazado
    motor = crear_motor("es", dependencias)
    motor.set_rate(1.5)
    assert programadas and PuenteFalso.instancias == []
    while programadas:
        programadas.pop(0)()
    java = PuenteFalso.instancias[0]
    assert java.llamadas == [("setRate", 1.5), ("inicializar", "es")]

    motor.hablar("pb-1", "frase", False)
    motor.parar()
    motor.liberar_foco()
    motor.cerrar()
    while programadas:
        programadas.pop(0)()
    assert java.llamadas[2:] == [
        ("hablar", "pb-1", "frase", False),
        ("parar",),
        ("liberarFoco",),
        ("cerrar",),
    ]


def test_proxy_solo_expone_interfaz_y_reenvia_eventos_con_id():
    dependencias, ciclos, _ = _dependencias()
    motor = crear_motor("es", dependencias)
    receptor = motor._receptor
    assert receptor.__javainterfaces__ == ["org/puertobravo/ley/PuertoBravoTTS$Receptor"]
    assert receptor.__javacontext__ == "app"
    assert motor.recoger_eventos() == [("init", 0)]

    receptor.onIdioma("es", -1)
    receptor.onProgreso("start", "pb-7", 0)
    receptor.onProgreso("done", "pb-7", 0)
    receptor.onProgreso("error", "pb-8", -1)
    receptor.onProgreso("stop", "pb-8", 1)
    receptor.onFoco(-2)
    assert motor.recoger_eventos() == [
        ("idioma", "es", -1),
        ("progreso", "start", "pb-7", 0),
        ("progreso", "done", "pb-7", 0),
        ("progreso", "error", "pb-8", -1),
        ("progreso", "stop", "pb-8", 1),
        ("foco", -2),
    ]

    java = PuenteFalso.instancias[0]
    ciclos["onActivityPaused"](object())
    assert java.llamadas[-2:] == [("parar",), ("liberarFoco",)]  # sin esperar a paso()
    ciclos["onActivityResumed"](object())
    assert motor.recoger_eventos() == [("ciclo", "pausa"), ("ciclo", "reanuda")]
    ciclos["onActivityDestroyed"](object())
    assert java.llamadas[-1] == ("cerrar",)                     # tampoco espera al bucle SDL
    assert motor.recoger_eventos() == [("ciclo", "destruye")]


def test_pausa_nativa_respeta_el_permiso_de_hablar_en_fondo():
    dependencias, ciclos, _ = _dependencias()
    motor = crear_motor("es", dependencias)
    java = PuenteFalso.instancias[0]
    motor.recoger_eventos()
    motor.set_permitir_fondo(True)
    antes = list(java.llamadas)
    ciclos["onActivityPaused"](object())
    assert java.llamadas == antes
    assert motor.recoger_eventos() == [("ciclo", "pausa")]


def test_motor_programa_operaciones_y_cierra_una_sola_vez():
    dependencias, _, desregistrados = _dependencias()
    motor = crear_motor("es", dependencias)
    java = PuenteFalso.instancias[0]
    motor.recoger_eventos()
    motor.hablar("pb-1", "dirección", False)
    motor.parar()
    motor.liberar_foco()
    motor.set_rate(1.25)
    motor.set_pitch(0.75)
    motor.set_volume(0.5)
    # La primera llamada es init; las seis siguientes son las operaciones.
    assert java.llamadas[1:] == [
        ("hablar", "pb-1", "dirección", False),
        ("parar",),
        ("liberarFoco",),
        ("setRate", 1.25),
        ("setPitch", 0.75),
        ("setVolume", 0.5),
    ]
    motor.cerrar()
    motor.cerrar()
    assert java.llamadas[-1] == ("cerrar",)
    assert java.llamadas.count(("cerrar",)) == 1
    assert desregistrados == ["ciclo-falso"]


def test_cola_acotada_informa_descarte_y_se_puede_vaciar():
    cola = ColaEventos(limite=2)
    assert cola.poner(("init", 0))
    assert cola.poner(("foco", 1))
    assert not cola.poner(("foco", -1))
    eventos = cola.recoger()
    assert eventos[0] == ("error", "eventos", "1 descartados")
    assert eventos[1:] == [("init", 0), ("foco", 1)]
    assert cola.recoger() == []
    cola.poner(("ciclo", "pausa"))
    cola.vaciar()
    assert cola.recoger() == []


def _cargar_receta(monkeypatch):
    paquete = types.ModuleType("pythonforandroid")
    paquete.__path__ = []
    logger = types.ModuleType("pythonforandroid.logger")
    logger.info = lambda *args, **kwargs: None
    recipe = types.ModuleType("pythonforandroid.recipe")
    recipe.Recipe = type("Recipe", (), {})
    monkeypatch.setitem(sys.modules, "pythonforandroid", paquete)
    monkeypatch.setitem(sys.modules, "pythonforandroid.logger", logger)
    monkeypatch.setitem(sys.modules, "pythonforandroid.recipe", recipe)
    ruta = Path(__file__).resolve().parents[1] / "android" / "recipes" / "pb_tts" / "__init__.py"
    spec = importlib.util.spec_from_file_location("_receta_pb_tts_bajo_prueba", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_empaquetado_prepara_tts_y_una_version_nueva_sin_compilar():
    assert "pb_tts" in compilar_apk.REQUISITOS.split(",")
    ligera = compilar_apk.PERFILES["ligero"]
    assert ligera["version"].endswith("lite.4")
    assert ligera["numeric_version"] == "1002405"
    assert "accessible-output2/SAPI" not in preparar_android.DEPENDENCIAS_PENDIENTES


def test_receta_copia_la_clase_java_al_directorio_de_p4a(monkeypatch, tmp_path):
    modulo = _cargar_receta(monkeypatch)
    receta = object.__new__(modulo.PbTTSRecipe)
    receta.ctx = types.SimpleNamespace(javaclass_dir=str(tmp_path / "javaclasses"))
    origen = Path(__file__).resolve().parents[1] / "android" / "recipes" / "pb_tts"
    receta.get_recipe_dir = lambda: str(origen)
    arch = types.SimpleNamespace(arch="arm64-v8a")
    assert not receta.should_build(arch)
    receta.postbuild_arch(arch)
    copia = tmp_path / "javaclasses" / "org" / "puertobravo" / "ley" / "PuertoBravoTTS.java"
    assert copia.read_bytes() == (origen / "PuertoBravoTTS.java").read_bytes()
