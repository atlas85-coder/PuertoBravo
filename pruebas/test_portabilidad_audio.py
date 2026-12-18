"""Contrato PCM y de lectura de audio comprobable en PC, sin dispositivo."""
import math

import numpy as np
import soundfile as sf

from juego import sintesis
from juego.audio import Mezclador, SR


def _mezclador_con_tono():
    mezclador = Mezclador(dispositivo=False, bloque=4)
    mezclador.vols["maestro"] = 1.0
    mezclador.vols["interfaz"] = 1.0
    datos = np.array([0.1, -0.2, 0.3, -0.4, 0.5, -0.6, 0.7, -0.8, 0.0, 0.0], dtype=np.float32)
    mezclador.registrar("tono_contrato", datos)
    mezclador.sonar("tono_contrato", cat="interfaz")
    return mezclador, datos


def test_render_devuelve_pcm_estereo_float32_finito_y_limitado():
    mezclador, datos = _mezclador_con_tono()
    salida = mezclador.render(4)
    ganancia = 1.3 / math.sqrt(2.0)       # mono al centro, volumen maestro e interfaz a 1
    mono = np.tanh(datos[:4] * ganancia)
    esperado = np.column_stack((mono, mono))
    assert salida.shape == (4, 2)
    assert salida.dtype == np.float32 and salida.flags.c_contiguous
    assert np.isfinite(salida).all() and (np.abs(salida) <= 1.0).all()
    assert np.array_equal(salida[:, 0], salida[:, 1])
    np.testing.assert_allclose(salida, esperado, rtol=1e-6, atol=1e-7)
    assert mezclador.canales[0].pos == 4


def test_igual_estado_e_igual_secuencia_de_bloques_dan_igual_pcm():
    a, _ = _mezclador_con_tono()
    b, _ = _mezclador_con_tono()
    for bloque in (4, 3, 2):
        np.testing.assert_array_equal(a.render(bloque), b.render(bloque))
    assert a.canales[0].pos == b.canales[0].pos == 9


def test_silencio_y_modo_mono_cumplen_el_mismo_formato():
    silencioso = Mezclador(dispositivo=False).render(7)
    assert silencioso.shape == (7, 2) and silencioso.dtype == np.float32
    np.testing.assert_array_equal(silencioso, np.zeros((7, 2), np.float32))

    mezclador = Mezclador(dispositivo=False)
    mezclador.registrar("estereo_contrato", np.array([[0.5, -0.25]] * 8, np.float32))
    mezclador.sonar("estereo_contrato", cat="interfaz")
    mezclador.mono = True
    salida = mezclador.render(8)
    assert np.array_equal(salida[:, 0], salida[:, 1])
    assert np.any(salida != 0.0)


def test_leer_audio_adapta_frecuencia_canales_y_recortes(tmp_path):
    frecuencia = 22050
    t = np.arange(2205, dtype=np.float32) / frecuencia
    stereo = np.column_stack((0.25 * np.sin(2 * np.pi * 440 * t),
                               -0.25 * np.sin(2 * np.pi * 440 * t))).astype(np.float32)
    ruta = tmp_path / "contrato.wav"
    sf.write(ruta, stereo, frecuencia, subtype="PCM_16")

    leido = sintesis.leer_audio(str(ruta), mono=False)
    assert leido.shape == (4410, 2)
    assert leido.dtype == np.float32 and leido.flags.c_contiguous
    assert abs(sintesis.duracion_audio(str(ruta)) - 0.1) < 1e-12

    mono = sintesis.leer_audio(str(ruta), mono=True)
    assert mono.shape == (4410,) and mono.dtype == np.float32
    recorte = sintesis.leer_audio(str(ruta), mono=False, desde=0.01, maximo=0.02)
    assert recorte.shape == (882, 2)       # 441 tramas de entrada, a 44100/22050 = 2

    ruta_mono = tmp_path / "mono.wav"
    sf.write(ruta_mono, stereo[:, 0], frecuencia, subtype="PCM_16")
    assert sintesis.leer_audio(str(ruta_mono), mono=False).ndim == 1
    assert SR == 44100
