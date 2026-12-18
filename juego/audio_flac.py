"""Lectura FLAC por tramas mediante la biblioteca propia ``libpb_flac``.

En Android no se incluye libsndfile/soundfile. Este módulo es la ABI pequeña
expuesta por ``android/recipes/pb_flac/pb_flac.c``; en escritorio soundfile
sigue siendo la vía preferida y este adaptador sólo se usa como reserva.
"""
import ctypes
import os

import numpy as np

from . import registro
from .plataforma import cargar_biblioteca


_BIBLIOTECA = None


def _configurar(biblioteca):
    """Declara la ABI antes de pasar punteros; devuelve la misma biblioteca."""
    unsigned = ctypes.POINTER(ctypes.c_uint)
    frames = ctypes.POINTER(ctypes.c_uint64)
    biblioteca.pb_flac_version.argtypes = []
    biblioteca.pb_flac_version.restype = ctypes.c_char_p
    biblioteca.pb_flac_open_file.argtypes = [
        ctypes.c_char_p, unsigned, unsigned, frames, unsigned,
    ]
    biblioteca.pb_flac_open_file.restype = ctypes.c_void_p
    biblioteca.pb_flac_open_memory.argtypes = [
        ctypes.c_void_p, ctypes.c_size_t, unsigned, unsigned, frames, unsigned,
    ]
    biblioteca.pb_flac_open_memory.restype = ctypes.c_void_p
    for nombre, tipo in (("pb_flac_read_f32", ctypes.c_void_p),
                         ("pb_flac_read_s16", ctypes.c_void_p)):
        funcion = getattr(biblioteca, nombre)
        funcion.argtypes = [ctypes.c_void_p, ctypes.c_uint64, tipo]
        funcion.restype = ctypes.c_uint64
    biblioteca.pb_flac_seek.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
    biblioteca.pb_flac_seek.restype = ctypes.c_int
    biblioteca.pb_flac_close.argtypes = [ctypes.c_void_p]
    biblioteca.pb_flac_close.restype = None
    return biblioteca


def cargar():
    """Carga una sola vez libpb_flac; un error se propaga, no se convierte en silencio."""
    global _BIBLIOTECA
    if _BIBLIOTECA is None:
        nombre = os.environ.get("PUERTOBRAVO_FLAC_LIBRARY")
        if nombre:
            try:
                biblioteca = ctypes.CDLL(nombre)
            except OSError as error:
                raise OSError(
                    f"No se pudo cargar PUERTOBRAVO_FLAC_LIBRARY={nombre}: {error}"
                ) from error
        else:
            biblioteca = cargar_biblioteca("libpb_flac.so")
        _BIBLIOTECA = _configurar(biblioteca)
    return _BIBLIOTECA


def version():
    """Versión del decodificador cargado, para el registro de diagnóstico."""
    valor = cargar().pb_flac_version()
    return valor.decode("ascii", "replace") if valor else "desconocida"


class ArchivoFLAC:
    """Un FLAC abierto por ruta o por un flujo binario que no se cierra aquí."""

    def __init__(self, ruta, biblioteca=None):
        self._lib = biblioteca if biblioteca is not None else cargar()
        self._handle = None
        self._memoria = None
        self._pos = 0
        canales = ctypes.c_uint()
        frecuencia = ctypes.c_uint()
        tramas = ctypes.c_uint64()
        bits = ctypes.c_uint()
        try:
            if isinstance(ruta, (str, bytes, os.PathLike)):
                handle = self._lib.pb_flac_open_file(
                    os.fsencode(ruta), ctypes.byref(canales), ctypes.byref(frecuencia),
                    ctypes.byref(tramas), ctypes.byref(bits),
                )
            else:
                datos = ruta.read()
                if not isinstance(datos, bytes):
                    raise TypeError("El flujo FLAC debe abrirse en modo binario")
                # dr_flac no copia estos bytes: la referencia vive hasta close().
                self._memoria = ctypes.create_string_buffer(datos)
                handle = self._lib.pb_flac_open_memory(
                    self._memoria, len(datos), ctypes.byref(canales), ctypes.byref(frecuencia),
                    ctypes.byref(tramas), ctypes.byref(bits),
                )
            if not handle:
                raise OSError("dr_flac no pudo abrir el audio FLAC")
            self._handle = handle
            self.channels = int(canales.value)
            self.samplerate = int(frecuencia.value)
            self.frames = int(tramas.value)
            self.bits = int(bits.value)
            if not 1 <= self.channels <= 8 or self.samplerate <= 0 or not 1 <= self.bits <= 32:
                raise OSError(
                    f"FLAC con formato no admitido: {self.channels} canales, "
                    f"{self.samplerate} Hz, {self.bits} bits"
                )
        except Exception as error:
            self.close()
            registro.aviso("audio", "No se pudo abrir el FLAC; recursos cerrados", error=error)
            raise

    def __enter__(self):
        return self

    def __exit__(self, _tipo, _valor, _traza):
        self.close()

    def __del__(self):
        try:
            self.close()
        except (AttributeError, OSError, RuntimeError, TypeError, ValueError, ctypes.ArgumentError):
            # Durante la destrucción o el cierre del intérprete no es seguro registrar.
            pass

    def close(self):
        handle, self._handle = self._handle, None
        if handle:
            self._lib.pb_flac_close(handle)
        self._memoria = None

    def seek(self, trama):
        """Sitúa la próxima lectura en una trama; no cierra ni reemplaza el archivo."""
        if not self._handle:
            raise ValueError("El archivo FLAC está cerrado")
        trama = int(trama)
        if trama < 0 or (self.frames and trama > self.frames):
            raise ValueError("Posición fuera del audio FLAC")
        if self.frames and trama == self.frames:
            self._pos = trama
            return
        if not self._lib.pb_flac_seek(self._handle, trama):
            raise OSError(f"dr_flac no pudo buscar la trama {trama}")
        self._pos = trama

    def read(self, frames=-1, dtype=np.float32):
        """Devuelve ``(tramas, canales)`` C-contiguo, con float32 o int16."""
        if not self._handle:
            raise ValueError("El archivo FLAC está cerrado")
        dtype = np.dtype(dtype)
        if dtype not in (np.dtype(np.float32), np.dtype(np.int16)):
            raise TypeError("El adaptador FLAC sólo lee float32 o int16")
        if frames is None or int(frames) < 0:
            if self.frames:
                return self.read(max(0, self.frames - self._pos), dtype=dtype)
            partes = []
            while True:
                parte = self.read(65536, dtype=dtype)
                if not len(parte):
                    break
                partes.append(parte)
            if not partes:
                return np.empty((0, self.channels), dtype=dtype)
            return np.concatenate(partes, axis=0)
        cantidad = int(frames)
        if self.frames:
            cantidad = min(cantidad, max(0, self.frames - self._pos))
        if cantidad <= 0:
            return np.empty((0, self.channels), dtype=dtype)
        salida = np.empty((cantidad, self.channels), dtype=dtype, order="C")
        funcion = (self._lib.pb_flac_read_f32 if dtype == np.dtype(np.float32)
                   else self._lib.pb_flac_read_s16)
        leidas = int(funcion(self._handle, cantidad, salida.ctypes.data_as(ctypes.c_void_p)))
        self._pos += leidas
        if leidas != cantidad:
            return salida[:leidas].copy()
        return salida
