"""Almacenamiento persistente Android: serie enlazada, mutable fuera del unpack."""
import os

import pytest

from juego import rutas

pytestmark = pytest.mark.unit


def _serie(tmp_path):
    serie = tmp_path / "app" / "data"
    (serie / "datos").mkdir(parents=True)
    (serie / "datos" / "mundo.json").write_text("{}", encoding="utf-8")
    (serie / "sonidos" / "por_defecto").mkdir(parents=True)
    (serie / "sonidos" / "por_defecto" / "menu.flac").write_bytes(b"serie")
    (serie / "config").mkdir()
    (serie / "config" / "opciones.json").write_text('{"a":1}', encoding="utf-8")
    (serie / "partidas").mkdir()
    (serie / "partidas" / "una.pbs").write_bytes(b"partida")
    return serie


def test_persistente_enlaza_serie_y_migra_mutable(tmp_path, capsys):
    serie = _serie(tmp_path)
    persistente = tmp_path / "puertobravo-datos" / "data"
    rutas.preparar_datos_android(str(serie), str(persistente))
    assert (persistente / "datos" / "mundo.json").read_text() == "{}"
    assert (persistente / "sonidos" / "por_defecto" / "menu.flac").read_bytes() == b"serie"
    assert not (persistente / "config" / "opciones.json").is_symlink()
    assert (persistente / "partidas" / "una.pbs").read_bytes() == b"partida"
    assert "PUERTOBRAVO_DATOS" in capsys.readouterr().err


def test_escribir_no_toca_serie_y_no_se_pisa_migracion(tmp_path):
    serie = _serie(tmp_path)
    persistente = tmp_path / "p" / "data"
    rutas.preparar_datos_android(str(serie), str(persistente))
    destino = persistente / "sonidos" / "por_defecto" / "menu.flac"
    nuevo = str(destino) + ".nuevo"
    with open(nuevo, "wb") as f:
        f.write(b"descargado")
    os.replace(nuevo, destino)          # como instala un componente
    (persistente / "config" / "opciones.json").write_text('{"a":2}', encoding="utf-8")
    rutas.preparar_datos_android(str(serie), str(persistente))
    assert (serie / "sonidos" / "por_defecto" / "menu.flac").read_bytes() == b"serie"
    assert destino.read_bytes() == b"descargado"
    assert (persistente / "config" / "opciones.json").read_text() == '{"a":2}'


def test_carpeta_persistente_fuera_de_app(tmp_path, monkeypatch):
    monkeypatch.setenv("ANDROID_PRIVATE", str(tmp_path / "files" / "app"))
    ruta = rutas.carpeta_persistente_android()
    assert ruta == str(tmp_path / "files" / "puertobravo-datos" / "data")
