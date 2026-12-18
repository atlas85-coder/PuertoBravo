"""Reserva de audio sin soundfile: WAV PCM con ``wave`` y FLAC con dr_flac.

No sustituye a soundfile en escritorio. La APK ligera lo usa cuando aquel
módulo no está incluido; OGG y MP3 siguen fuera de este perfil.
"""
import os
from typing import NamedTuple
import wave

import numpy as np

from . import audio_flac
from .rutas_audio import abrir as _abrir_audio


class InfoAudio(NamedTuple):
    samplerate: int
    channels: int
    frames: int
    bits: int
    formato: str


def _extension(ruta):
    if not isinstance(ruta, (str, bytes, os.PathLike)):
        return ""
    return os.path.splitext(os.fsdecode(ruta))[1].lower()


def _detectar(ruta, archivo):
    extension = _extension(ruta)
    if extension:
        return extension
    try:
        posicion = archivo.tell()
        firma = archivo.read(12)
        archivo.seek(posicion)
    except (OSError, AttributeError) as error:
        raise RuntimeError("Sin soundfile, el flujo de audio debe permitir buscar") from error
    if firma.startswith(b"fLaC"):
        return ".flac"
    if len(firma) >= 12 and firma[:4] == b"RIFF" and firma[8:12] == b"WAVE":
        return ".wav"
    return ""


def _comprobar_extension(extension):
    if extension in (".ogg", ".mp3"):
        raise RuntimeError(
            f"{extension} necesita soundfile/libsndfile y no está incluido en la APK ligera; "
            "usa FLAC o WAV PCM"
        )


def _info_flac(archivo):
    return InfoAudio(archivo.samplerate, archivo.channels, archivo.frames, archivo.bits, "FLAC")


def _info_wav(archivo):
    return InfoAudio(
        archivo.getframerate(), archivo.getnchannels(), archivo.getnframes(),
        archivo.getsampwidth() * 8, "WAV",
    )


def info(ruta):
    """Metadatos sin decodificar las muestras."""
    extension = _extension(ruta)
    _comprobar_extension(extension)
    if extension == ".flac" and isinstance(ruta, (str, bytes, os.PathLike)):
        with audio_flac.ArchivoFLAC(ruta) as archivo:
            return _info_flac(archivo)
    with _abrir_audio(ruta, "rb") as bruto:
        tipo = _detectar(ruta, bruto)
        _comprobar_extension(tipo)
        if tipo == ".flac":
            with audio_flac.ArchivoFLAC(bruto) as archivo:
                return _info_flac(archivo)
        if tipo == ".wav":
            with wave.open(bruto, "rb") as archivo:
                return _info_wav(archivo)
    raise RuntimeError("Formato de audio no reconocido sin soundfile")


def _muestras_wav(crudo, anchura, canales, dtype):
    """Convierte PCM little-endian a tramas entrelazadas, sin pasar por float para int16."""
    if anchura not in (1, 2, 3, 4):
        raise RuntimeError(f"WAV PCM de {anchura * 8} bits no admitido")
    if len(crudo) % (anchura * canales):
        raise RuntimeError("WAV truncado a mitad de una trama")
    if dtype == np.dtype(np.int16):
        if anchura != 2:
            raise RuntimeError("La comparación exacta sin soundfile sólo admite PCM de 16 bits")
        muestras = np.frombuffer(crudo, dtype="<i2").astype(np.int16, copy=True)
    elif anchura == 1:
        muestras = (np.frombuffer(crudo, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif anchura == 2:
        muestras = np.frombuffer(crudo, dtype="<i2").astype(np.float32) / 32768.0
    elif anchura == 3:
        bytes_ = np.frombuffer(crudo, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        enteros = bytes_[:, 0] | (bytes_[:, 1] << 8) | (bytes_[:, 2] << 16)
        enteros = (enteros ^ 0x800000) - 0x800000
        muestras = enteros.astype(np.float32) / 8388608.0
    else:
        muestras = np.frombuffer(crudo, dtype="<i4").astype(np.float32) / 2147483648.0
    return np.ascontiguousarray(muestras.reshape(-1, canales), dtype=dtype)


def _leer_flac(ruta, dtype, maximo, desde):
    with audio_flac.ArchivoFLAC(ruta) as archivo:
        metadatos = _info_flac(archivo)
        if desde > 0:
            archivo.seek(min(int(desde * archivo.samplerate), archivo.frames))
        cantidad = int(maximo * archivo.samplerate) if maximo else -1
        return archivo.read(cantidad, dtype=dtype), metadatos


def _leer_wav(bruto, dtype, maximo, desde):
    with wave.open(bruto, "rb") as archivo:
        metadatos = _info_wav(archivo)
        if dtype == np.dtype(np.int16) and metadatos.bits != 16:
            raise RuntimeError("La comparación exacta sin soundfile sólo admite PCM de 16 bits")
        if desde > 0:
            archivo.setpos(min(int(desde * metadatos.samplerate), metadatos.frames))
        restantes = max(0, metadatos.frames - archivo.tell())
        cantidad = min(int(maximo * metadatos.samplerate), restantes) if maximo else restantes
        crudo = archivo.readframes(cantidad)
        muestras = _muestras_wav(crudo, metadatos.bits // 8, metadatos.channels, dtype)
        return muestras, metadatos


def _leer(ruta, dtype, maximo=None, desde=0.0):
    dtype = np.dtype(dtype)
    if dtype not in (np.dtype(np.float32), np.dtype(np.int16)):
        raise TypeError("Sólo se admite lectura float32 o int16")
    extension = _extension(ruta)
    _comprobar_extension(extension)
    if extension == ".flac" and isinstance(ruta, (str, bytes, os.PathLike)):
        return _leer_flac(ruta, dtype, maximo, desde)
    with _abrir_audio(ruta, "rb") as bruto:
        tipo = _detectar(ruta, bruto)
        _comprobar_extension(tipo)
        if tipo == ".flac":
            return _leer_flac(bruto, dtype, maximo, desde)
        if tipo == ".wav":
            return _leer_wav(bruto, dtype, maximo, desde)
    raise RuntimeError("Formato de audio no reconocido sin soundfile")


def leer(ruta, maximo=None, desde=0.0):
    """Devuelve ``(float32 always_2d, frecuencia)``, como la ruta soundfile."""
    muestras, metadatos = _leer(ruta, np.float32, maximo, desde)
    return muestras, metadatos.samplerate


def leer_pcm16(ruta):
    """Devuelve ``(int16 always_2d, frecuencia, bits)`` para comparar duplicados."""
    muestras, metadatos = _leer(ruta, np.int16)
    return muestras, metadatos.samplerate, metadatos.bits
