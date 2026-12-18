"""Contrato de rutas, aislamiento y formatos de datos comprobable en PC."""
import json
import os
import subprocess
import sys
from types import SimpleNamespace

import pytest

import datos_por_proceso
from juego import cifrado, rutas


DERIVADAS = ("DATOS", "MODS", "SONIDOS_MODS", "PACKS", "SONIDOS", "RADIO",
             "MI_MUSICA", "MUSICA", "DOCS", "CONFIG")


def test_la_ruta_por_defecto_no_depende_de_la_data_montada_de_las_pruebas():
    codigo = "from juego import rutas; print(rutas.DATA); print(rutas.CONFIG)"
    entorno = os.environ.copy()
    entorno["PUERTOBRAVO_IDIOMA"] = "es"
    for nombre in (datos_por_proceso.VAR_ID, datos_por_proceso.VAR_DATA):
        entorno.pop(nombre, None)
    proceso = subprocess.run([sys.executable, "-c", codigo], cwd=rutas.base(), env=entorno,
                             capture_output=True, text=True, check=True)
    assert proceso.stdout.splitlines() == [os.path.join(rutas.base(), "data"),
                                           os.path.join(rutas.base(), "data", "config")]


def test_todas_las_rutas_derivadas_cuelgan_de_data():
    assert rutas.data("config", "opciones.json") == os.path.join(rutas.DATA, "config", "opciones.json")
    for nombre in DERIVADAS:
        valor = getattr(rutas, nombre)
        assert os.path.commonpath((rutas.DATA, valor)) == rutas.DATA, nombre


def test_la_data_montada_reubica_rutas_y_aisla_las_escrituras(tmp_path, monkeypatch):
    data_global = rutas.DATA
    real = tmp_path / "real"
    (real / "config").mkdir(parents=True)
    (real / "datos").mkdir()
    (real / "sonidos" / "por_defecto").mkdir(parents=True)
    (real / "sonidos" / "pack").mkdir()
    (real / "config" / "opciones.json").write_text('{"volumen": 8}', encoding="utf-8")
    (real / "datos" / "mundo.json").write_text('{"lugares": []}', encoding="utf-8")
    (real / "sonidos" / "por_defecto" / "tono.flac").write_bytes(b"original")
    (real / "sonidos" / "pack" / "tono.flac").write_bytes(b"pack")

    monkeypatch.setattr(datos_por_proceso, "RAIZ_TEMPORAL", str(tmp_path / "montadas"))
    monkeypatch.setenv(datos_por_proceso.VAR_ID, "contrato_portabilidad")
    monkeypatch.delenv(datos_por_proceso.VAR_DATA, raising=False)
    montada = datos_por_proceso.montar(str(real))
    try:
        copia = SimpleNamespace(DATA=str(real), CONFIG=str(real / "config"), DATOS=str(real / "datos"),
                                SONIDOS=str(real / "sonidos" / "por_defecto"), POR_DEFECTO="por_defecto")
        datos_por_proceso.usar(copia, montada)
        assert copia.DATA == montada
        assert copia.CONFIG == os.path.join(montada, "config")
        assert copia.DATOS == os.path.join(montada, "datos")
        assert copia.SONIDOS == os.path.join(montada, "sonidos", "por_defecto")
        assert copia.POR_DEFECTO == "por_defecto"

        with open(os.path.join(copia.CONFIG, "opciones.json"), "w", encoding="utf-8") as f:
            f.write('{"volumen": 3}')
        with open(os.path.join(copia.CONFIG, "nueva.json"), "w", encoding="utf-8") as f:
            f.write("{}")
        assert json.loads((real / "config" / "opciones.json").read_text(encoding="utf-8")) == {"volumen": 8}
        assert not (real / "config" / "nueva.json").exists()
        with open(os.path.join(copia.CONFIG, "opciones.json"), encoding="utf-8") as f:
            assert json.load(f) == {"volumen": 3}
        with open(os.path.join(copia.DATOS, "mundo.json"), encoding="utf-8") as f:
            assert json.load(f) == {"lugares": []}
        assert rutas.DATA == data_global  # la copia no cambia el módulo global
    finally:
        datos_por_proceso.borrar(os.path.dirname(montada))


def test_json_legible_conserva_unicode_lf_y_escritura_atomica(tmp_path):
    ruta = tmp_path / "config" / "opciones.json"
    objeto = {"texto": "Camión 你好", "numero": 3, "lista": [True, None]}
    cifrado.escribir_json(str(ruta), objeto, cifrado=False, sangria=2)
    crudo = ruta.read_bytes()
    assert b"\r" not in crudo and "Camión 你好".encode("utf-8") in crudo
    assert not (tmp_path / "config" / "opciones.json.tmp").exists()
    assert cifrado.leer_json(str(ruta)) == objeto

    con_bom = tmp_path / "bom.json"
    con_bom.write_bytes(b'\xef\xbb\xbf' + '{"texto":"á"}'.encode("utf-8"))
    assert cifrado.leer_json(str(con_bom)) == {"texto": "á"}


def test_json_protegido_es_portable_y_rechaza_manipulacion(tmp_path, monkeypatch):
    monkeypatch.setattr(cifrado.os, "urandom", lambda n: bytes(range(n)))
    objeto = {"partida": "Camión", "dinero": 25, "logros": ["primero"]}
    protegido = cifrado.cifrar(objeto)
    assert protegido == cifrado.cifrar(objeto)     # misma sal fija: bytes deterministas
    ruta = tmp_path / "partida.pbs"
    ruta.write_bytes(protegido)
    assert cifrado.esta_cifrado(str(ruta))
    assert cifrado.leer_json(str(ruta)) == objeto

    manipulado = bytearray(protegido)
    manipulado[-1] ^= 1
    ruta.write_bytes(manipulado)
    with pytest.raises(ValueError, match="dañado o ha sido modificado"):
        cifrado.leer_json(str(ruta))
