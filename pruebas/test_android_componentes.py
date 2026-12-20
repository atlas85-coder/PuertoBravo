"""Componentes en Android: repo configurable, dependencias, borrar, catálogo."""
import hashlib
import json
import os
import zipfile

import pytest

from juego import actualizador as A, componentes as C, rutas

pytestmark = pytest.mark.unit


def test_repositorio_configurable():
    assert A.repositorio("atlas85-coder/PuertoBravo") == "atlas85-coder/PuertoBravo"
    assert C.url_github("atlas85-coder/PuertoBravo").startswith(
        "https://github.com/atlas85-coder/PuertoBravo/releases/download/componentes/")
    with pytest.raises(A.ErrorActualizacion):
        A.repositorio("sin-barra")


def test_dependencias_y_espacio_antes_de_descargar(monkeypatch):
    c = C.Componente({"id": "x", "tipo": "sonidos", "nombre": "X", "version": 1,
                      "file": "x.zip", "sha256": "0" * 64, "size": 10,
                      "dependencias": ["no-esta"]},
                     "https://example.com/componentes.json", "github")
    monkeypatch.setattr(C, "instalados", lambda **k: {})
    with pytest.raises(A.ErrorActualizacion):
        C.instalar(c, abrir=lambda *a, **k: (_ for _ in ()).throw(AssertionError("no debe descargar")))


def test_desinstalar_solo_lo_propio(tmp_path, monkeypatch):
    monkeypatch.setattr(rutas, "DATA", str(tmp_path))
    destino = tmp_path / "sonidos" / "pack" / "a.flac"
    destino.parent.mkdir(parents=True)
    destino.write_bytes(b"x")
    (tmp_path / "componentes.json").write_text(json.dumps(
        {"instalados": {"sonidos-pack": 1},
         "archivos": {"sonidos-pack": ["data/sonidos/pack/a.flac"]}}), encoding="utf-8")
    C.desinstalar("sonidos-pack")
    assert not destino.exists()
    assert C.instalados(solo_propios=True, comprobar=False) == {}
    with pytest.raises(A.ErrorActualizacion):
        C.desinstalar("sonidos-pack")


def test_catalogo_firmado_y_sha(tmp_path):
    import importlib.util
    ruta = os.path.join(rutas.base(), "herramientas", "componentes_android.py")
    if not os.path.isfile(ruta):
        pytest.skip("herramientas/componentes_android.py no está en este checkout")
    spec = importlib.util.spec_from_file_location("componentes_android", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    raiz = tmp_path / "juego"
    pack = raiz / "data" / "sonidos" / "realista"
    pack.mkdir(parents=True)
    (pack / "menu.flac").write_bytes(b"sonido")
    (raiz / "data" / "sonidos" / "por_defecto").mkdir()
    semilla = bytes(range(32))
    salida = tmp_path / "salida"
    componentes = modulo.empaquetar(str(salida), 3, semilla.hex(), raiz=str(raiz))
    assert [c["id"] for c in componentes] == ["sonidos-realista"]
    manifiesto = json.loads((salida / "componentes.json").read_text(encoding="utf-8"))
    from juego import ed25519
    A.verificar_firma(manifiesto, claves=[ed25519.publica(semilla).hex()])
    datos = (salida / "sonidos-realista.zip").read_bytes()
    assert hashlib.sha256(datos).hexdigest() == componentes[0]["sha256"]
    with zipfile.ZipFile(salida / "sonidos-realista.zip") as z:
        assert z.namelist() == ["data/sonidos/realista/menu.flac"]
