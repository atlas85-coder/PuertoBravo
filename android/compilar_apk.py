"""Compila una APK de diagnóstico con python-for-android.

La orden se ejecuta en GitHub Actions.  No instala nada en el teléfono ni
declara que el juego completo funcione: esa comprobación exige una prueba
humana en Android y el registro de sus resultados.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile


PAQUETE = "org.puertobravo.ley"
NOMBRE = "Puerto Bravo NO VALIDADO"
VERSION = "0.1.0-android.1"
REQUISITOS = "python3,sdl2,pygame_ce,numpy"
PERFILES = {
    "completo": {
        "nombre": NOMBRE,
        "version": VERSION,
        "numeric_version": "1002401",
        "dist_name": "puertobravo-android",
        "archivo": "PuertoBravo-NO_VALIDADO-arm64.apk",
    },
    "ligero": {
        "nombre": "Puerto Bravo LIGERA NO VALIDADO",
        "version": "0.1.0-android.2-lite.1",
        "numeric_version": "1002402",
        "dist_name": "puertobravo-android-ligero",
        "archivo": "PuertoBravo-LIGERA-NO_VALIDADO-arm64.apk",
    },
}


def _ejecutar(comando: list[str], *, cwd: Path, env: dict[str, str]) -> None:
    print("+", " ".join(comando), flush=True)
    subprocess.run(comando, cwd=cwd, env=env, check=True)


def _buscar_apk(directorio: Path) -> Path:
    apks = sorted(directorio.rglob("*.apk"), key=lambda p: p.stat().st_mtime)
    if not apks:
        raise RuntimeError("p4a terminó sin producir una APK")
    if len(apks) != 1:
        raise RuntimeError("Se esperaban una APK y aparecieron: " + ", ".join(map(str, apks)))
    with zipfile.ZipFile(apks[0]) as apk:
        defectuoso = apk.testzip()
        if defectuoso:
            raise RuntimeError("Entrada ZIP dañada en la APK: " + defectuoso)
        nombres = set(apk.namelist())
        if not any(n.startswith("lib/arm64-v8a/") for n in nombres):
            raise RuntimeError("La APK no contiene bibliotecas arm64-v8a")
    return apks[0]


def compilar(raiz: Path, p4a: str | None = None, perfil: str = "completo") -> Path:
    try:
        configuracion = PERFILES[perfil]
    except KeyError:
        raise ValueError(f"Perfil de compilación desconocido: {perfil!r}") from None
    raiz = raiz.resolve()
    build = raiz / "build"
    staging = build / "android_src"
    salida = build / "apk-output"
    artefactos = build / "outputs"
    for directorio in (salida, artefactos):
        if directorio.exists():
            shutil.rmtree(directorio)
        directorio.mkdir(parents=True)
    _ejecutar(
        [sys.executable, str(raiz / "herramientas" / "preparar_android.py"),
         "--raiz", str(raiz), "--destino", str(staging), "--perfil", perfil],
        cwd=raiz,
        env=os.environ.copy(),
    )
    ejecutable = p4a or shutil.which("p4a")
    if not ejecutable:
        raise RuntimeError("No se encontró p4a; instala python-for-android==2026.5.9")
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    ndk = os.environ.get("ANDROID_NDK_HOME") or os.environ.get("ANDROID_NDK_ROOT")
    if not sdk or not ndk:
        raise RuntimeError("Define ANDROID_HOME y ANDROID_NDK_HOME antes de compilar")
    env = os.environ.copy()
    env.update({
        "ANDROID_HOME": sdk,
        "ANDROID_SDK_ROOT": sdk,
        "ANDROID_NDK_HOME": ndk,
        "ANDROID_NDK_ROOT": ndk,
        "PYTHONUTF8": "1",
        "PYTHONUNBUFFERED": "1",
        "PUERTOBRAVO_IDIOMA": "es",
    })
    comando = [
        ejecutable, "apk", "--debug", "--color", "never",
        "--sdk-dir", sdk,
        "--ndk-dir", ndk,
        "--android-api", "35",
        "--ndk-api", "24",
        "--arch", "arm64-v8a",
        "--bootstrap", "sdl2",
        "--java-build-tool", "gradle",
        "--storage-dir", str(build / "p4a-storage"),
        "--local-recipes", str(raiz / "android" / "recipes"),
        "--private", str(staging),
        "--requirements", REQUISITOS,
        "--dist-name", configuracion["dist_name"],
        "--force-build",
        "--allow-replace-dist",
        "--package", PAQUETE,
        "--name", configuracion["nombre"],
        "--version", configuracion["version"],
        "--numeric-version", configuracion["numeric_version"],
        "--minsdk", "24",
        "--wakelock",
        "--allow-backup", "false",
        "--permission=INTERNET",
    ]
    _ejecutar(comando, cwd=salida, env=env)
    apk = _buscar_apk(salida)
    destino = artefactos / configuracion["archivo"]
    shutil.copy2(apk, destino)
    try:
        revision = subprocess.check_output(
            ["git", "-C", str(raiz), "rev-parse", "HEAD"], text=True,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = "desconocida"
    if perfil == "ligero":
        alcance = (
            "Contenido: código, data/datos y data/sonidos/por_defecto solamente.\n"
            "Se excluyen voces, música, radio, mods, docs, Phonon, otros idiomas\n"
            "y los paquetes de sonido alternativo, realista, retro y envolvente.\n"
            "La ausencia de contenido opcional puede limitar las funciones del juego."
        )
    else:
        alcance = "Contenido: perfil completo de datos de serie."
    leeme = artefactos / "LEEME-ANDROID.txt"
    leeme.write_text(
        "PUERTO BRAVO — APK DE DIAGNÓSTICO, NO VALIDADA\n\n"
        f"Paquete: {PAQUETE}\nVersión: {configuracion['version']}\n"
        f"Perfil: {perfil}\nRevisión: {revision}\n"
        "Arquitectura: arm64-v8a; Android mínimo: 24; API de compilación: 35.\n"
        "Compilación: python-for-android 2026.5.9, Python 3.14.2, SDL2.\n\n"
        f"{alcance}\n\n"
        "Esto sólo demuestra que el empaquetado terminó. No demuestra que la\n"
        "variante funcione en Android. Pendientes de porte y prueba física: audio\n"
        "PCM y códecs, voz/TTS, almacenamiento, gestos/touch/TalkBack, ciclo\n"
        "de vida, portapapeles y cifrado. La tabla de gestos no ha cambiado.\n\n"
        "Instala la APK sólo en un teléfono de pruebas. Para diagnosticar un\n"
        "fallo, conecta el teléfono con adb y conserva `adb logcat` junto con\n"
        "el modelo, la versión de Android y los pasos exactos. No envíes\n"
        "partidas, configuración, voces propias ni otros datos personales.\n",
        encoding="utf-8",
        newline="\n",
    )
    manifiesto = staging / "ANDROID_STAGING.json"
    if manifiesto.is_file():
        shutil.copy2(manifiesto, artefactos / "ANDROID_STAGING.json")
    print(destino, flush=True)
    return destino


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--p4a", help="Ruta al ejecutable p4a (opcional)")
    parser.add_argument("--perfil", choices=sorted(PERFILES), default="completo")
    args = parser.parse_args(argv)
    compilar(args.raiz, args.p4a, args.perfil)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
