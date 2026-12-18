"""Detección explícita de la ejecución dentro de python-for-android.

No basta con que una biblioteca opcional esté instalada: en el equipo de
escritorio deben conservarse PortAudio, OpenAL y soundfile aunque existan
adaptadores para Android.
"""
import ctypes
import os
import sys


def en_android():
    """True en el runtime Android de p4a, también en versiones con sys.platform="linux"."""
    return sys.platform == "android" or bool(os.environ.get("ANDROID_PRIVATE"))


def cargar_biblioteca(nombre):
    """Carga una biblioteca del APK por nombre y, si falla, por su ruta absoluta.

    p4a señala ``LD_LIBRARY_PATH`` al directorio nativo; ``files/../lib`` es
    además el acceso que usan sus propias recetas pyogg/pyopenal. Si ambos
    fallan, el error conserva todos los intentos para diagnosis por logcat.
    """
    candidatos = [nombre]
    privada = os.environ.get("ANDROID_PRIVATE")
    if privada:
        absoluta = os.path.normpath(os.path.join(privada, "..", "lib", nombre))
        if absoluta not in candidatos:
            candidatos.append(absoluta)
    errores = []
    for candidato in candidatos:
        try:
            return ctypes.CDLL(candidato)
        except OSError as error:
            errores.append(f"{candidato}: {error}")
    raise OSError(
        f"No se pudo cargar {nombre}; intentos: " + " | ".join(errores)
    )
