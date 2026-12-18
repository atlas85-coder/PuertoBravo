"""Pruebas locales del empaquetado Android; no simulan un teléfono."""
from __future__ import annotations

import io
from pathlib import Path, PurePosixPath
import tarfile
import zipfile

import pytest

from android.verificar_apk import inspeccionar
from herramientas import preparar_android


def test_allowlist_admite_datos_de_serie_y_rechaza_lo_mutable():
    for nombre in (
        "data/datos/mundo.json",
        "data/mods/costa_dorada.json",
        "data/sonidos/por_defecto/paso.flac",
        "data/voces/historia_principal_es/oc01.ogg",
    ):
        assert preparar_android.es_dato_de_serie(nombre)
    for nombre in (
        "data/config/opciones.json",
        "data/partidas/uno.pbs",
        "data/partidas_pruebas_1/uno.pbs",
        "data/radio/mi_musica/cancion.ogg",
        "data/voces/propias/mi_voz.ogg",
        "data/voces_generadas/frase.ogg",
        "data/phonon/model.q8.gguf",
        "data/sonidos/_prueba/tono.flac",
        "data/otra_carpeta/archivo.json",
    ):
        assert not preparar_android.es_dato_de_serie(nombre), nombre


def test_allowlist_rechaza_rutas_absolutas_y_traversal():
    for nombre in ("/data/datos/mundo.json", "../data/datos/mundo.json", "data/../../secreto"):
        with pytest.raises(ValueError):
            preparar_android.es_dato_de_serie(nombre)


def test_staging_copia_solo_tracked_y_crea_destinos_mutables(tmp_path, monkeypatch):
    raiz = tmp_path / "proyecto"
    (raiz / "juego").mkdir(parents=True)
    (raiz / "juego" / "app.py").write_text("# app\n", encoding="utf-8")
    (raiz / "main.py").write_text("def main():\n    return 0\n", encoding="utf-8")
    for nombre in (
        "data/datos/mundo.json",
        "data/config/opciones.json",
        "data/partidas/uno.pbs",
        "data/voces/propias/mi_voz.ogg",
    ):
        archivo = raiz / nombre
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(nombre, encoding="utf-8")
    tracked = [PurePosixPath(n) for n in (
        "data/datos/mundo.json", "data/config/opciones.json",
        "data/partidas/uno.pbs", "data/voces/propias/mi_voz.ogg",
    )]
    monkeypatch.setattr(preparar_android, "_archivos_tracked", lambda _raiz: tracked)
    destino = raiz / "build" / "android_src"
    manifiesto = preparar_android.preparar(raiz, destino)
    assert (destino / "data/datos/mundo.json").is_file()
    assert not (destino / "data/config/opciones.json").exists()
    assert not (destino / "data/partidas/uno.pbs").exists()
    assert not (destino / "data/voces/propias/mi_voz.ogg").exists()
    assert (destino / "data/config").is_dir()
    assert (destino / "data/partidas").is_dir()
    assert (destino / "main.py").is_file()
    assert manifiesto["archivos_datos_de_serie"] == 1
    assert len(manifiesto["rutas_privadas_excluidas"]) == 3
    with pytest.raises(ValueError):
        preparar_android.preparar(raiz, raiz / "build")


def _apk_falsa(ruta: Path, privado: str = "data/datos/mundo.json") -> None:
    memoria = io.BytesIO()
    with tarfile.open(fileobj=memoria, mode="w:gz") as tar:
        for nombre in ("main.py", "puertobravo_main.py", "juego/app.py", privado):
            datos = nombre.encode("utf-8")
            info = tarfile.TarInfo(nombre)
            info.size = len(datos)
            tar.addfile(info, io.BytesIO(datos))
    with zipfile.ZipFile(ruta, "w") as apk:
        apk.writestr("assets/private.tar", memoria.getvalue())
        apk.writestr("lib/arm64-v8a/libSDL2.so", b"SDL")
        apk.writestr("lib/arm64-v8a/libmain.so", b"main")


def test_inspector_acepta_estructura_sin_datos_privados(tmp_path):
    apk = tmp_path / "diagnostico.apk"
    _apk_falsa(apk)
    informe = inspeccionar(apk)
    assert informe["arquitectura"] == "arm64-v8a"
    assert informe["datos_privados_detectados"] == []
    assert informe["entradas_private_tar"] == 4


def test_inspector_rechaza_una_partida_incluida(tmp_path):
    apk = tmp_path / "privada.apk"
    _apk_falsa(apk, "data/partidas/uno.pbs")
    with pytest.raises(ValueError, match="Dato privado"):
        inspeccionar(apk)


def test_inspector_rechaza_traversal_en_private_tar(tmp_path):
    apk = tmp_path / "insegura.apk"
    memoria = io.BytesIO()
    with tarfile.open(fileobj=memoria, mode="w:gz") as tar:
        info = tarfile.TarInfo("../secreto")
        info.size = 1
        tar.addfile(info, io.BytesIO(b"x"))
    with zipfile.ZipFile(apk, "w") as paquete:
        paquete.writestr("assets/private.tar", memoria.getvalue())
        paquete.writestr("lib/arm64-v8a/libSDL2.so", b"SDL")
        paquete.writestr("lib/arm64-v8a/libmain.so", b"main")
    with pytest.raises(ValueError, match="Ruta insegura"):
        inspeccionar(apk)
