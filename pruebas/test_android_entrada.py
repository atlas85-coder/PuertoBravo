"""Pruebas de la entrada Android; no simulan un teléfono."""
from types import SimpleNamespace

import pytest

from android import entrada_android


def test_entrada_devuelve_el_resultado_sin_crear_un_error(tmp_path):
    assert entrada_android.ejecutar(lambda: 7, tmp_path) == 7
    assert not (tmp_path / entrada_android.NOMBRE_ARCHIVO_ERROR).exists()


def test_entrada_guarda_y_muestra_el_traceback(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("ANDROID_PRIVATE", raising=False)
    visibles = []
    monkeypatch.setattr(entrada_android, "mostrar_error_nativo", lambda texto, ruta: False)
    monkeypatch.setattr(
        entrada_android,
        "mostrar_error",
        lambda texto, ruta: visibles.append((texto, ruta)),
    )

    def falla():
        raise ValueError("fallo de prueba")

    assert entrada_android.ejecutar(falla, tmp_path) == 1
    ruta = tmp_path / entrada_android.NOMBRE_ARCHIVO_ERROR
    assert ruta.is_file()
    assert "ValueError: fallo de prueba" in ruta.read_text(encoding="utf-8")
    assert len(visibles) == 1
    assert visibles[0][1] == ruta
    assert "ValueError: fallo de prueba" in visibles[0][0]
    registro = capsys.readouterr().err
    assert "PUERTOBRAVO_TRACEBACK_INICIO" in registro
    assert "PUERTOBRAVO_TRACEBACK_FIN" in registro
    assert f"PUERTOBRAVO_CRASH_FILE={ruta}" in registro


def test_etapa_queda_en_el_directorio_privado(tmp_path, monkeypatch, capsys):
    privado = tmp_path / "privado"
    monkeypatch.setenv("ANDROID_PRIVATE", str(privado))
    ruta = entrada_android.registrar_etapa("ejecutando_juego", tmp_path / "unpack")
    assert ruta == privado / entrada_android.NOMBRE_ARCHIVO_ETAPA
    assert ruta.read_text(encoding="utf-8") == "ejecutando_juego\n"
    assert "PUERTOBRAVO_ETAPA=ejecutando_juego" in capsys.readouterr().err


def test_registro_usa_el_directorio_privado_de_android(tmp_path, monkeypatch):
    privado = tmp_path / "privado"
    monkeypatch.setenv("ANDROID_PRIVATE", str(privado))
    ruta = entrada_android.registrar_error("Traceback de prueba\n", tmp_path / "unpack")
    assert ruta == privado / entrada_android.NOMBRE_ARCHIVO_ERROR
    assert ruta.is_file()
    assert not (tmp_path / "unpack" / entrada_android.NOMBRE_ARCHIVO_ERROR).exists()


def test_dialogo_nativo_exitoso_evita_depender_de_pygame(tmp_path, monkeypatch):
    monkeypatch.setattr(entrada_android, "mostrar_error_nativo", lambda texto, ruta: True)
    monkeypatch.setattr(
        entrada_android,
        "mostrar_error",
        lambda texto, ruta: (_ for _ in ()).throw(AssertionError("no debe usar pygame")),
    )

    def sale():
        raise SystemExit(3)

    assert entrada_android.ejecutar(sale, tmp_path) == 1
    assert "SystemExit: 3" in (tmp_path / entrada_android.NOMBRE_ARCHIVO_ERROR).read_text(encoding="utf-8")


def test_dialogo_sdl_contiene_el_final_y_la_ruta(tmp_path, monkeypatch):
    import ctypes

    llamadas = []

    class Funcion:
        argtypes = None
        restype = None

        def __call__(self, *args):
            llamadas.append(args)
            return 0

    class SDL:
        SDL_ShowSimpleMessageBox = Funcion()

    monkeypatch.setattr(ctypes, "CDLL", lambda nombre: SDL())
    ruta = tmp_path / entrada_android.NOMBRE_ARCHIVO_ERROR
    assert entrada_android.mostrar_error_nativo("inicio\n" + "x" * 2000 + "\nValueError: final", ruta)
    flags, titulo, mensaje, ventana = llamadas[0]
    assert flags == 0x10
    assert ventana is None
    assert b"Error de arranque" in titulo
    assert b"ValueError: final" in mensaje
    assert str(ruta).encode() in mensaje
    assert len(mensaje) < 2500


def test_lineas_del_error_se_ajustan_a_la_pantalla():
    lineas = entrada_android._lineas_ajustadas("x" * 200, ancho=80)
    assert len(lineas) > 1
    assert all(len(linea) <= 80 for linea in lineas)
    assert "".join(lineas) == "x" * 200


def test_pantalla_alternativa_dibuja_y_cierra_con_evento(tmp_path, monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    monkeypatch.setenv("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    pygame = pytest.importorskip("pygame")
    eventos = iter(([], [SimpleNamespace(type=pygame.QUIT)]))
    monkeypatch.setattr(pygame.event, "get", lambda: next(eventos))

    entrada_android.mostrar_error(
        "Traceback de prueba\nValueError: visible", tmp_path / "puertobravo-crash.txt",
    )
