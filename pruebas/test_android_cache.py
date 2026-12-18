"""Pruebas de invalidación de caché; no compilan ni simulan Android."""
from pathlib import Path

from android import huella_cache


ENTORNO = {
    "ImageOS": "ubuntu24",
    "ImageVersion": "20261217.1",
    "RUNNER_OS": "Linux",
    "RUNNER_ARCH": "X64",
}


def _raiz_falsa(tmp_path: Path) -> Path:
    raiz = tmp_path / "proyecto"
    for nombre in huella_cache.ARCHIVOS_FIJOS:
        archivo = raiz / nombre
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(f"contenido de {nombre}\n", encoding="utf-8")
    receta = raiz / "android/recipes/pygame_ce/__init__.py"
    receta.parent.mkdir(parents=True, exist_ok=True)
    receta.write_text("version = '2.5.8'\n", encoding="utf-8")
    (raiz / "juego").mkdir()
    (raiz / "juego/app.py").write_text("version uno\n", encoding="utf-8")
    return raiz


def test_clave_es_estable_y_no_depende_del_codigo_del_juego(tmp_path):
    raiz = _raiz_falsa(tmp_path)
    inicial = huella_cache.calcular_clave(raiz, entorno=ENTORNO)
    assert inicial == huella_cache.calcular_clave(raiz, entorno=ENTORNO)
    assert inicial.startswith(huella_cache.PREFIJO + "-")
    assert len(inicial.rsplit("-", 1)[1]) == 64

    (raiz / "juego/app.py").write_text("version dos\n", encoding="utf-8")
    (raiz / "android/entrada_android.py").write_text("otra entrada\n", encoding="utf-8")
    assert huella_cache.calcular_clave(raiz, entorno=ENTORNO) == inicial


def test_clave_cambia_con_recetas_toolchain_perfil_o_imagen(tmp_path):
    raiz = _raiz_falsa(tmp_path)
    inicial = huella_cache.calcular_clave(raiz, entorno=ENTORNO)

    receta = raiz / "android/recipes/pygame_ce/__init__.py"
    receta.write_text("version = '2.5.8'\n# parche nuevo\n", encoding="utf-8")
    assert huella_cache.calcular_clave(raiz, entorno=ENTORNO) != inicial
    receta.write_text("version = '2.5.8'\n", encoding="utf-8")

    assert huella_cache.calcular_clave(raiz, perfil="completo", entorno=ENTORNO) != inicial
    imagen_nueva = dict(ENTORNO, ImageVersion="20261218.1")
    assert huella_cache.calcular_clave(raiz, entorno=imagen_nueva) != inicial

    compilador = raiz / "android/compilar_apk.py"
    compilador.write_text("NDK_VERSION = 'otra'\n", encoding="utf-8")
    assert huella_cache.calcular_clave(raiz, entorno=ENTORNO) != inicial


def test_clave_no_tiene_restore_keys_ni_datos_del_juego():
    raiz = Path(__file__).resolve().parents[1]
    rutas = {ruta.relative_to(raiz).as_posix() for ruta in huella_cache.archivos_nativos(raiz)}
    assert "android/recipes/pygame_ce/__init__.py" in rutas
    assert "android/compilar_apk.py" in rutas
    assert not any(ruta.startswith(("juego/", "data/")) for ruta in rutas)
    workflow = (raiz / ".github/workflows/compilar-apk.yml").read_text(encoding="utf-8")
    assert "restore-keys:" not in workflow
