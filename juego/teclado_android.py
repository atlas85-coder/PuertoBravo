"""Teclado accesible de Android: diálogo nativo (AlertDialog + EditText).

El diálogo lo crea Java (android/recipes/pb_teclado) y el resultado vuelve por
una cola que el bucle del juego recoge en cada fotograma: nunca se bloquea ni
se registra el texto tecleado. Si el diálogo no se puede abrir, quien llama
usa el respaldo SDL_StartTextInput y lo dice en voz alta.
"""
import queue
import sys

from .voz_android_jni import _cargar_dependencias

_CLASE = "org.puertobravo.ley.PuertoBravoTeclado"
_INTERFAZ = "org/puertobravo/ley/PuertoBravoTeclado$Receptor"


def _diag(detalle):
    print(f"PUERTOBRAVO_TECLADO {detalle}", file=sys.stderr, flush=True)


class DialogoTextoAndroid:
    """Un diálogo abierto: recoger() devuelve (aceptado, texto) o None si sigue abierto."""

    def __init__(self, dependencias=None):
        self._cola = queue.Queue(maxsize=1)
        self._dependencias = dependencias
        self._receptor = None

    def abrir(self, titulo, inicial="", secreto=False, maximo=120, tipo="texto"):
        """True si el diálogo se pidió a Java; False si hay que usar el respaldo."""
        try:
            d = self._dependencias or _cargar()
            cola = self._cola
            base, java_method = d["PythonJavaClass"], d["java_method"]

            class ReceptorPython(base):
                __javainterfaces__ = [_INTERFAZ]
                __javacontext__ = "app"

                @java_method("(ZLjava/lang/String;)V")
                def onResultado(self, aceptado, texto):
                    try:
                        cola.put_nowait((bool(aceptado), str(texto)))
                    except queue.Full:
                        pass

            self._receptor = ReceptorPython()
            clase = d["autoclass"](_CLASE)
            clase.mostrar(d["activity"], str(titulo), str(titulo), str(inicial or ""),
                          "contrasena" if secreto else str(tipo), int(maximo), self._receptor)
            _diag(f"pedido tipo={'contrasena' if secreto else tipo}")
            return True
        except Exception as error:      # frontera JNI: el respaldo SDL sigue disponible
            _diag(f"no_abierto error={type(error).__name__}")
            return False

    def recoger(self):
        try:
            resultado = self._cola.get_nowait()
        except queue.Empty:
            return None
        _diag("aceptado" if resultado[0] else "cancelado")
        return resultado


def _cargar():
    return _cargar_dependencias()
