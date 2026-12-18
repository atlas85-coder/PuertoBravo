"""Pruebas del audio de la APK en el host; no simulan un teléfono."""
import ctypes
import os
from pathlib import Path
import shutil
import subprocess
import sys
import wave

import numpy as np
import pytest
import soundfile as sf

from juego import audio_flac, audio_pcm, audio_sdl, plataforma, sintesis
from juego.audio import Mezclador
from juego.plataforma import en_android


RAIZ = Path(__file__).resolve().parents[1]
RECETA = RAIZ / "android" / "recipes" / "pb_flac"


@pytest.fixture(scope="module")
def biblioteca_flac(tmp_path_factory):
    """Compila exactamente el puente C que llevará la APK."""
    compilador = shutil.which("gcc") or shutil.which("clang")
    if not compilador:
        pytest.skip("No hay compilador C en el host")
    salida = tmp_path_factory.mktemp("pb_flac") / "libpb_flac.so"
    subprocess.run([
        compilador, "-shared", "-fPIC", "-O2", "-std=c99",
        "-I" + str(RECETA), str(RECETA / "pb_flac.c"),
        "-o", str(salida), "-lm",
    ], check=True)
    return audio_flac._configurar(ctypes.CDLL(str(salida)))


@pytest.fixture
def activar_sin_soundfile(monkeypatch, biblioteca_flac):
    """Devuelve una función para bloquear imports sólo después de crear las referencias."""
    def activar():
        monkeypatch.setitem(sys.modules, "soundfile", None)
        monkeypatch.setattr(audio_flac, "_BIBLIOTECA", biblioteca_flac)
        monkeypatch.setenv("ANDROID_PRIVATE", "/tmp/puertobravo-prueba")
        assert en_android()
    return activar


def test_dr_flac_coincide_en_float_e_int16_y_conserva_el_flujo(biblioteca_flac, tmp_path):
    ruta = tmp_path / "estereo.flac"
    pcm = (np.arange(2205 * 2).reshape(2205, 2) % 30000 - 15000).astype(np.int16)
    sf.write(ruta, pcm, 22050, subtype="PCM_16")
    with audio_flac.ArchivoFLAC(ruta, biblioteca=biblioteca_flac) as archivo:
        assert (archivo.samplerate, archivo.channels, archivo.frames, archivo.bits) == (22050, 2, 2205, 16)
        flotante = archivo.read(100, dtype=np.float32)
        archivo.seek(1000)
        enteros = archivo.read(100, dtype=np.int16)
    referencia, _ = sf.read(ruta, dtype="float32", always_2d=True)
    referencia16, _ = sf.read(ruta, dtype="int16", always_2d=True)
    np.testing.assert_array_equal(flotante, referencia[:100])
    np.testing.assert_array_equal(enteros, referencia16[1000:1100])

    with ruta.open("rb") as bruto:
        posicion = bruto.tell()
        with audio_flac.ArchivoFLAC(bruto, biblioteca=biblioteca_flac) as archivo:
            np.testing.assert_array_equal(archivo.read(100, dtype=np.float32), referencia[:100])
        assert not bruto.closed and bruto.tell() != posicion
    assert audio_flac._configurar(biblioteca_flac).pb_flac_version() == b"0.12.38"


def test_leer_audio_sin_soundfile_conserva_recorte_canales_y_remuestreo(
        activar_sin_soundfile, tmp_path):
    ruta = tmp_path / "contrato.flac"
    t = np.arange(2205, dtype=np.float32) / 22050
    pcm = np.column_stack((0.25 * np.sin(2 * np.pi * 440 * t),
                           -0.25 * np.sin(2 * np.pi * 440 * t))).astype(np.float32)
    sf.write(ruta, pcm, 22050, subtype="PCM_16")
    esperado = sintesis.leer_audio(ruta, mono=False, desde=0.01, maximo=0.02)
    duracion = sintesis.duracion_audio(ruta)
    activar_sin_soundfile()
    obtenido = sintesis.leer_audio(ruta, mono=False, desde=0.01, maximo=0.02)
    np.testing.assert_allclose(obtenido, esperado, rtol=0, atol=1e-7)
    assert obtenido.shape == (882, 2) and obtenido.dtype == np.float32
    assert sintesis.duracion_audio(ruta) == pytest.approx(duracion)


@pytest.mark.parametrize("anchura", [1, 2, 3, 4])
def test_wav_pcm_sin_soundfile(anchura, activar_sin_soundfile, tmp_path):
    ruta = tmp_path / f"pcm{anchura * 8}.wav"
    canales = 2
    tramas = 16
    if anchura == 1:
        crudo = np.arange(tramas * canales, dtype=np.uint8).tobytes()
    elif anchura == 2:
        crudo = (np.arange(tramas * canales, dtype=np.int16) * 1000 - 7000).astype("<i2").tobytes()
    elif anchura == 3:
        enteros = (np.arange(tramas * canales, dtype=np.int32) * 100000 - 700000).astype(np.int32)
        bytes_ = enteros.astype("<i4").view(np.uint8).reshape(-1, 4)[:, :3]
        crudo = bytes_.tobytes()
    else:
        crudo = (np.arange(tramas * canales, dtype=np.int32) * 10000000 - 70000000).astype("<i4").tobytes()
    with wave.open(str(ruta), "wb") as archivo:
        archivo.setnchannels(canales)
        archivo.setsampwidth(anchura)
        archivo.setframerate(44100)
        archivo.writeframes(crudo)
    esperado = sintesis.leer_audio(ruta, mono=False)
    activar_sin_soundfile()
    obtenido = sintesis.leer_audio(ruta, mono=False)
    np.testing.assert_allclose(obtenido, esperado, rtol=0, atol=1e-7)
    assert audio_pcm.info(ruta).bits == anchura * 8


def test_escritura_android_es_wav_real_y_no_disfraza_flac(activar_sin_soundfile, tmp_path):
    activar_sin_soundfile()
    datos = np.linspace(-0.8, 0.8, 4410, dtype=np.float32)
    ruta = Path(sintesis.escribir_audio(str(tmp_path / "tono"), datos))
    assert ruta.suffix == ".wav" and ruta.read_bytes()[:4] == b"RIFF"
    with wave.open(str(ruta), "rb") as archivo:
        assert (archivo.getframerate(), archivo.getnchannels(), archivo.getsampwidth()) == (44100, 1, 2)
    np.testing.assert_allclose(sintesis.leer_audio(ruta), datos, rtol=0, atol=1 / 32767)
    with pytest.raises(RuntimeError, match="nunca un WAV disfrazado"):
        sintesis.escribir_wav(tmp_path / "disfraz.flac", datos)


def test_limpieza_sin_soundfile_borra_solo_pcm16_identico(activar_sin_soundfile, tmp_path):
    original = np.linspace(-25000, 25000, 4410).astype(np.int16)
    for nombre in ("identical", "changed"):
        sf.write(tmp_path / f"{nombre}.flac", original, 44100, subtype="PCM_16")
    sf.write(tmp_path / "identical.wav", original, 44100, subtype="PCM_16")
    sf.write(tmp_path / "changed.wav", original // 2, 44100, subtype="PCM_16")
    sf.write(tmp_path / "24bits.flac", original, 44100, subtype="PCM_24")
    sf.write(tmp_path / "24bits.wav", original, 44100, subtype="PCM_24")
    activar_sin_soundfile()
    assert sintesis.limpiar_formato_anterior(tmp_path) == 1
    assert not (tmp_path / "identical.wav").exists()
    assert (tmp_path / "changed.wav").is_file()
    assert (tmp_path / "24bits.wav").is_file()


def test_limpieza_sin_pares_no_importa_soundfile_ni_carga_flac(monkeypatch, tmp_path):
    (tmp_path / "menu_ok.flac").write_bytes(b"no se debe abrir")
    monkeypatch.setitem(sys.modules, "soundfile", None)
    monkeypatch.setattr(audio_flac, "cargar", lambda: pytest.fail("no debía cargar el decodificador"))
    assert sintesis.limpiar_formato_anterior(tmp_path) == 0


def test_ogg_informa_de_la_limitacion_en_vez_de_quedar_mudo(activar_sin_soundfile, tmp_path):
    ruta = tmp_path / "audio.ogg"
    ruta.write_bytes(b"OggS")
    activar_sin_soundfile()
    with pytest.raises(RuntimeError, match="no está incluido en la APK ligera"):
        sintesis.leer_audio(ruta)


def test_generar_ogg_tambien_informa_de_la_limitacion(activar_sin_soundfile, tmp_path):
    from juego import vozgen
    activar_sin_soundfile()
    with pytest.raises(RuntimeError, match="OGG Vorbis no está incluido.*generación local de voces"):
        vozgen.escribir_ogg(tmp_path / "voz.ogg", np.zeros(8, dtype=np.float32), 44100)


def test_escritorio_conserva_el_error_si_soundfile_no_carga(monkeypatch):
    monkeypatch.delenv("ANDROID_PRIVATE", raising=False)
    monkeypatch.setitem(sys.modules, "soundfile", None)
    with pytest.raises(ModuleNotFoundError):
        sintesis._importar_soundfile()


def test_android_acepta_un_error_nativo_al_importar_soundfile(monkeypatch):
    import builtins
    real = builtins.__import__

    def fallo(nombre, *args, **kwargs):
        if nombre == "soundfile":
            raise OSError("libsndfile.so no disponible")
        return real(nombre, *args, **kwargs)

    monkeypatch.setenv("ANDROID_PRIVATE", "/tmp/puertobravo-prueba")
    monkeypatch.setattr(builtins, "__import__", fallo)
    assert sintesis._importar_soundfile() is None


def test_carga_biblioteca_prueba_ruta_absoluta_y_diagnostica(monkeypatch, tmp_path):
    privada = tmp_path / "files"
    absoluta = os.path.normpath(str(tmp_path / "lib" / "libpb_flac.so"))
    monkeypatch.setenv("ANDROID_PRIVATE", str(privada))
    llamadas = []

    def cargar(nombre):
        llamadas.append(nombre)
        if nombre == "libpb_flac.so":
            raise OSError("no está en LD_LIBRARY_PATH")
        return "biblioteca"

    monkeypatch.setattr(plataforma.ctypes, "CDLL", cargar)
    assert plataforma.cargar_biblioteca("libpb_flac.so") == "biblioteca"
    assert llamadas == ["libpb_flac.so", absoluta]

    def fallar(nombre):
        raise OSError("error de " + nombre)

    monkeypatch.setattr(plataforma.ctypes, "CDLL", fallar)
    with pytest.raises(OSError) as error:
        plataforma.cargar_biblioteca("libpb_flac.so")
    assert "libpb_flac.so" in str(error.value) and absoluta in str(error.value)
    assert "intentos" in str(error.value)


def test_cargar_sin_soundfile_registra_errores_y_entrega_los_validos(activar_sin_soundfile, tmp_path):
    sf.write(tmp_path / "efecto_prueba.flac", np.linspace(-0.5, 0.5, 4410, dtype=np.float32), 44100)
    (tmp_path / "roto.ogg").write_bytes(b"OggS")
    (tmp_path / "_version.txt").write_text(str(sintesis.VERSION_CACHE), encoding="utf-8")

    class MezcladorFalso:
        def __init__(self):
            self.sonidos = {}
        def registrar(self, nombre, datos):
            self.sonidos[nombre] = datos

    activar_sin_soundfile()
    mezclador = MezcladorFalso()
    cargados = sintesis.cargar(
        mezclador, tmp_path, saltar=set(sintesis.NOMBRES_BASICOS),
    )
    assert set(cargados) == {"efecto_prueba"}
    assert set(mezclador.sonidos) == {"efecto_prueba"}
    assert set(mezclador.errores_carga) == {"roto"}
    assert "no está incluido" in mezclador.errores_carga["roto"]


def test_todos_los_flac_incluidos_abren_y_coinciden_en_el_inicio(biblioteca_flac):
    archivos = sorted((RAIZ / "data" / "sonidos" / "por_defecto").glob("*.flac"))
    assert len(archivos) == 891
    for ruta in archivos:
        with audio_flac.ArchivoFLAC(ruta, biblioteca=biblioteca_flac) as archivo:
            obtenido = archivo.read(17, dtype=np.float32)
            metadatos = (archivo.samplerate, archivo.channels, archivo.frames, archivo.bits)
        info = sf.info(ruta)
        assert metadatos == (info.samplerate, info.channels, info.frames, 16), ruta.name
        referencia, _ = sf.read(ruta, frames=17, dtype="float32", always_2d=True)
        np.testing.assert_array_equal(obtenido, referencia, err_msg=ruta.name)


def test_carga_completa_sin_soundfile_en_una_copia(activar_sin_soundfile, tmp_path):
    carpeta = tmp_path / "sonidos"
    shutil.copytree(RAIZ / "data" / "sonidos" / "por_defecto", carpeta)

    class MezcladorFalso:
        def __init__(self):
            self.sonidos = {}
        def registrar(self, nombre, datos):
            self.sonidos[nombre] = datos

    activar_sin_soundfile()
    mezclador = MezcladorFalso()
    cargados = sintesis.cargar(mezclador, carpeta)
    assert len(cargados) == 891
    assert len(mezclador.sonidos) == 891
    assert mezclador.errores_carga == {}
    assert not set(sintesis.NOMBRES_BASICOS) - set(mezclador.sonidos)


class _Funcion:
    def __init__(self, funcion):
        self.funcion = funcion

    def __call__(self, *args):
        return self.funcion(*args)


class _SDLFalso:
    """Ejecuta el callback al reanudar; no implementa hardware ni Android."""
    def __init__(self):
        self.pausas = []
        self.cerrados = []
        self.buffer = None
        self.llamada = None
        self.SDL_InitSubSystem = _Funcion(lambda _flags: 0)
        self.SDL_GetError = _Funcion(lambda: b"error falso")
        self.SDL_GetCurrentAudioDriver = _Funcion(lambda: b"android")
        self.SDL_OpenAudioDevice = _Funcion(self._abrir)
        self.SDL_PauseAudioDevice = _Funcion(self._pausar)
        self.SDL_CloseAudioDevice = _Funcion(self.cerrados.append)

    def _abrir(self, _nombre, _captura, deseado, obtenido, _cambios):
        self.especificacion = deseado.contents
        obtenido.contents.samples = deseado.contents.samples
        return 2

    def _pausar(self, identificador, pausa):
        self.pausas.append((identificador, pausa))
        if pausa == 0 and self.buffer is None:
            tramas = 4
            self.buffer = (ctypes.c_float * (tramas * 2))()
            self.llamada = audio_sdl._CALLBACK(self.especificacion.callback)
            self.llamada(None, ctypes.addressof(self.buffer), tramas * 8)


def test_especificacion_sdl_arm64_y_callback_render(
        monkeypatch, capsys):
    if ctypes.sizeof(ctypes.c_void_p) == 8:
        assert ctypes.sizeof(audio_sdl.AudioSpec) == 32
        assert audio_sdl.AudioSpec.callback.offset == 16
        assert audio_sdl.AudioSpec.userdata.offset == 24
    sdl = _SDLFalso()

    def render(vista, tramas, _tiempo, _estado):
        vista[:] = np.arange(tramas * 2, dtype=np.float32).reshape(tramas, 2) / 10

    flujo = audio_sdl.FlujoSDL(render, blocksize=4, sdl=sdl)
    flujo.start()
    esperado = np.arange(8, dtype=np.float32).reshape(4, 2) / 10
    np.testing.assert_array_equal(np.ctypeslib.as_array(sdl.buffer).reshape(4, 2), esperado)
    assert flujo.nombre == "SDL2/android" and flujo.blocksize == 4
    flujo.stop()
    flujo.close()
    flujo.close()
    assert sdl.pausas == [(2, 0), (2, 1)] and sdl.cerrados == [2]

    sdl_error = _SDLFalso()
    def falla(_vista, _tramas, _tiempo, _estado):
        raise ValueError("fallo de mezcla")
    flujo_error = audio_sdl.FlujoSDL(falla, blocksize=4, sdl=sdl_error)
    flujo_error.start()
    assert "ValueError" in flujo_error.error_callback
    assert not np.ctypeslib.as_array(sdl_error.buffer).any()
    assert "PUERTOBRAVO_SDL_AUDIO_ERROR" in capsys.readouterr().err
    flujo_error.close()


def test_mezclador_elige_sdl_en_android_sin_sounddevice(monkeypatch):
    eventos = []

    class FlujoFalso:
        def __init__(self, callback, samplerate, channels, blocksize):
            self.nombre = "SDL falso"
            self.blocksize = blocksize
            self.samplerate = samplerate
            self.channels = channels
            self.latency = blocksize / samplerate
            self.device = self.nombre
        def start(self): eventos.append("start")
        def stop(self): eventos.append("stop")
        def close(self): eventos.append("close")

    monkeypatch.setenv("ANDROID_PRIVATE", "/tmp/puertobravo-prueba")
    monkeypatch.setitem(sys.modules, "sounddevice", None)
    monkeypatch.setattr(audio_sdl, "FlujoSDL", FlujoFalso)
    mezclador = Mezclador(dispositivo=True, bloque=64)
    assert mezclador._usa_sdl and mezclador.error is None
    assert mezclador.stream.nombre == "SDL falso"
    mezclador.cerrar()
    assert eventos == ["start", "stop", "close"] and mezclador.stream is None
