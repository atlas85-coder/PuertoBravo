"""Calcula la clave exacta de la caché nativa de python-for-android.

No se usan claves parciales: restauraría una dist con otra receta o toolchain.
El código y los datos del juego no forman parte de la huella porque p4a los
vuelve a empaquetar al crear cada APK.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform

try:
    from . import compilar_apk
except ImportError:  # Ejecución directa: python android/huella_cache.py
    import compilar_apk


PREFIJO = "puertobravo-p4a-v1"
ARCHIVOS_FIJOS = (
    "android/compilar_apk.py",
    "android/huella_cache.py",
    ".github/workflows/compilar-apk.yml",
)


def archivos_nativos(raiz: Path) -> list[Path]:
    """Devuelve los archivos cuya modificación exige otra dist nativa."""
    raiz = raiz.resolve()
    rutas = [raiz / nombre for nombre in ARCHIVOS_FIJOS]
    recetas = raiz / "android" / "recipes"
    if recetas.is_dir():
        rutas.extend(
            ruta for ruta in recetas.rglob("*")
            if ruta.is_file()
            and "__pycache__" not in ruta.parts
            and ruta.suffix not in {".pyc", ".pyo"}
        )
    for ruta in rutas:
        if not ruta.is_file():
            raise FileNotFoundError(f"Falta un archivo para la huella de caché: {ruta}")
    return sorted(set(rutas), key=lambda ruta: ruta.relative_to(raiz).as_posix())


def configuracion_nativa(perfil: str, entorno: dict[str, str] | None = None) -> dict:
    if perfil not in compilar_apk.PERFILES:
        raise ValueError(f"Perfil desconocido: {perfil!r}")
    env = os.environ if entorno is None else entorno
    return {
        "formato_huella": 1,
        "perfil": perfil,
        "dist_name": compilar_apk.PERFILES[perfil]["dist_name"],
        "p4a": compilar_apk.P4A_VERSION,
        "python_recipe": compilar_apk.PYTHON_VERSION,
        "python_ejecuta_p4a": platform.python_version(),
        "requirements": compilar_apk.REQUISITOS,
        "android_api": compilar_apk.ANDROID_API,
        "ndk_api": compilar_apk.NDK_API,
        "ndk": compilar_apk.NDK_VERSION,
        "build_tools": compilar_apk.BUILD_TOOLS_VERSION,
        "java": compilar_apk.JAVA_VERSION,
        "arch": compilar_apk.ARCH,
        "bootstrap": compilar_apk.BOOTSTRAP,
        "build_mode": "debug",
        "reutilizar_dist": True,
        "runner": {
            nombre: env.get(nombre, "desconocido")
            for nombre in ("ImageOS", "ImageVersion", "RUNNER_OS", "RUNNER_ARCH")
        },
    }


def calcular_clave(raiz: Path, perfil: str = "ligero", entorno=None) -> str:
    """Hash de configuración y contenido; nunca devuelve una clave parcial."""
    raiz = raiz.resolve()
    digest = hashlib.sha256()
    configuracion = configuracion_nativa(perfil, entorno)
    digest.update(json.dumps(
        configuracion,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8"))
    for ruta in archivos_nativos(raiz):
        digest.update(b"\0archivo\0")
        digest.update(ruta.relative_to(raiz).as_posix().encode("utf-8"))
        digest.update(b"\0contenido\0")
        digest.update(ruta.read_bytes())
    return f"{PREFIJO}-{digest.hexdigest()}"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--perfil", choices=sorted(compilar_apk.PERFILES), default="ligero")
    args = parser.parse_args(argv)
    print(calcular_clave(args.raiz, args.perfil))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
