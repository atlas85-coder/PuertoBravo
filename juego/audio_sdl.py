"""Salida PCM estéreo por SDL2 para Android, sin sounddevice/PortAudio.

SDL convierte el float32 pedido al formato del hardware. El callback alimenta
el mismo mezclador del juego; no usa pygame.mixer ni compite por sus canales.
"""
import ctypes
import sys

import numpy as np

from . import registro
from .plataforma import cargar_biblioteca


SDL_INIT_AUDIO = 0x00000010
AUDIO_F32LSB = 0x8120


class AudioSpec(ctypes.Structure):
    _fields_ = (
        ("freq", ctypes.c_int),
        ("format", ctypes.c_uint16),
        ("channels", ctypes.c_uint8),
        ("silence", ctypes.c_uint8),
        ("samples", ctypes.c_uint16),
        ("padding", ctypes.c_uint16),
        ("size", ctypes.c_uint32),
        ("callback", ctypes.c_void_p),
        ("userdata", ctypes.c_void_p),
    )


_CALLBACK = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int)


def _cargar_sdl():
    sdl = cargar_biblioteca("libSDL2.so")
    sdl.SDL_InitSubSystem.argtypes = [ctypes.c_uint32]
    sdl.SDL_InitSubSystem.restype = ctypes.c_int
    sdl.SDL_OpenAudioDevice.argtypes = [
        ctypes.c_char_p, ctypes.c_int, ctypes.POINTER(AudioSpec),
        ctypes.POINTER(AudioSpec), ctypes.c_int,
    ]
    sdl.SDL_OpenAudioDevice.restype = ctypes.c_uint32
    sdl.SDL_PauseAudioDevice.argtypes = [ctypes.c_uint32, ctypes.c_int]
    sdl.SDL_PauseAudioDevice.restype = None
    sdl.SDL_CloseAudioDevice.argtypes = [ctypes.c_uint32]
    sdl.SDL_CloseAudioDevice.restype = None
    sdl.SDL_GetError.argtypes = []
    sdl.SDL_GetError.restype = ctypes.c_char_p
    sdl.SDL_GetCurrentAudioDriver.argtypes = []
    sdl.SDL_GetCurrentAudioDriver.restype = ctypes.c_char_p
    return sdl


def _error_sdl(sdl, accion):
    valor = sdl.SDL_GetError()
    detalle = valor.decode("utf-8", "replace") if valor else "sin detalle"
    return OSError(f"{accion}: {detalle}")


class FlujoSDL:
    """Dispositivo de salida con la parte de ``OutputStream`` que usa el juego."""

    def __init__(self, callback, samplerate=44100, channels=2, blocksize=1024, sdl=None):
        if channels != 2:
            raise ValueError("La salida SDL del juego es estéreo")
        if not 1 <= int(blocksize) <= 65535:
            raise ValueError("Bloque SDL fuera de rango")
        self.samplerate = int(samplerate)
        self.channels = 2
        self.blocksize = int(blocksize)
        self.latency = self.blocksize / float(self.samplerate)
        self.device = None
        self.nombre = ""
        self.error_callback = None
        self._id = 0
        self._callback = None
        self._llenar_callback = callback
        self._sdl = sdl if sdl is not None else _cargar_sdl()
        if self._sdl.SDL_InitSubSystem(SDL_INIT_AUDIO) != 0:
            raise _error_sdl(self._sdl, "SDL_InitSubSystem(AUDIO)")
        self._callback = _CALLBACK(self._llenar)
        deseado = AudioSpec()
        deseado.freq = self.samplerate
        deseado.format = AUDIO_F32LSB
        deseado.channels = 2
        deseado.samples = self.blocksize
        deseado.callback = ctypes.cast(self._callback, ctypes.c_void_p)
        obtenido = AudioSpec()
        self._id = int(self._sdl.SDL_OpenAudioDevice(
            None, 0, ctypes.pointer(deseado), ctypes.pointer(obtenido), 0,
        ))
        if not self._id:
            self._callback = None
            raise _error_sdl(self._sdl, "SDL_OpenAudioDevice")
        self.blocksize = int(obtenido.samples or self.blocksize)
        self.latency = self.blocksize / float(self.samplerate)
        driver = self._sdl.SDL_GetCurrentAudioDriver()
        driver = driver.decode("utf-8", "replace") if driver else "desconocido"
        self.nombre = f"SDL2/{driver}"
        self.device = self.nombre

    def _llenar(self, _userdata, stream, length):
        """Callback nativo: una vista NumPy escribe directamente en el búfer de SDL."""
        tramas = int(length) // 8                 # float32, dos canales
        if stream and int(length) > tramas * 8:
            ctypes.memset(stream + tramas * 8, 0, int(length) - tramas * 8)
        if not stream or tramas <= 0:
            return
        vista = None
        try:
            crudo = (ctypes.c_float * (tramas * 2)).from_address(stream)
            vista = np.ctypeslib.as_array(crudo).reshape(tramas, 2)
            self._llenar_callback(vista, tramas, None, None)
        except Exception as error:
            if vista is not None:
                vista.fill(0)
            else:
                ctypes.memset(stream, 0, tramas * 8)
            if self.error_callback is None:
                self.error_callback = f"{type(error).__name__}: {error}"
                registro.aviso("sonido", "Error en el callback de audio SDL", error=self.error_callback)
                print("PUERTOBRAVO_SDL_AUDIO_ERROR=" + self.error_callback, file=sys.stderr, flush=True)

    def start(self):
        if not self._id:
            raise RuntimeError("El dispositivo SDL está cerrado")
        self._sdl.SDL_PauseAudioDevice(self._id, 0)

    def stop(self):
        if self._id:
            self._sdl.SDL_PauseAudioDevice(self._id, 1)

    def close(self):
        identificador, self._id = self._id, 0
        if identificador:
            # SDL espera a que termine el callback antes de devolver.
            self._sdl.SDL_CloseAudioDevice(identificador)
        self._callback = None
        self.device = None
