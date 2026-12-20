"""Compila una APK de diagnóstico con python-for-android.

La orden se ejecuta en GitHub Actions.  No instala nada en el teléfono ni
declara que el juego completo funcione: esa comprobación exige una prueba
humana en Android y el registro de sus resultados.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile


PAQUETE = "org.puertobravo.ley"
NOMBRE = "Puerto Bravo NO VALIDADO"
VERSION = "0.1.0-android.1"
P4A_VERSION = "2026.5.9"
PYTHON_VERSION = "3.14.2"
ANDROID_API = "35"
NDK_API = "24"
NDK_VERSION = "28.2.13676358"
BUILD_TOOLS_VERSION = "35.0.0"
JAVA_VERSION = "17"
ARCH = "arm64-v8a"
BOOTSTRAP = "sdl2"
REQUISITOS = "python3,sdl2,pygame_ce,numpy,pb_flac,pb_tts,pb_teclado"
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
        "version": "0.1.0-android.2-lite.6",
        "numeric_version": "1002407",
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


def construir_comando_p4a(
    *,
    ejecutable: str,
    raiz: Path,
    build: Path,
    staging: Path,
    sdk: str,
    ndk: str,
    configuracion: dict[str, str],
    reutilizar_dist: bool,
) -> list[str]:
    """Construye la orden; la reutilización sólo se activa explícitamente en CI."""
    comando = [
        ejecutable, "apk", "--debug", "--color", "never",
        "--sdk-dir", sdk,
        "--ndk-dir", ndk,
        "--android-api", ANDROID_API,
        "--ndk-api", NDK_API,
        "--arch", ARCH,
        "--bootstrap", BOOTSTRAP,
        "--java-build-tool", "gradle",
        "--storage-dir", str(build / "p4a-storage"),
        "--local-recipes", str(raiz / "android" / "recipes"),
        "--private", str(staging),
        "--requirements", REQUISITOS,
        "--dist-name", configuracion["dist_name"],
        "--package", PAQUETE,
        "--name", configuracion["nombre"],
        "--version", configuracion["version"],
        "--numeric-version", configuracion["numeric_version"],
        "--minsdk", NDK_API,
        "--wakelock",
        "--allow-backup", "false",
        "--permission=INTERNET",
        # Android 11+ oculta el motor TTS si no se declara en <queries>:
        # sin esto TextToSpeech no inicializa y el juego no lee nada.
        "--extra-manifest-xml",
        "<queries><intent>"
        "<action android:name=\"android.intent.action.TTS_SERVICE\" />"
        "</intent></queries>",
    ]
    if reutilizar_dist:
        # p4a sustituye dist de forma predeterminada: hay que desactivarlo de
        # forma explícita para que una incompatible detenga el run.
        # La clave incluye versiones y recetas para evitar binarios antiguos.
        return comando + ["--no-allow-replace-dist"]
    # Una compilación local conserva el comportamiento seguro ante recetas
    # modificadas: no reutiliza una dist cuyo contenido pueda haber cambiado.
    return comando + ["--force-build", "--allow-replace-dist"]


def validar_dist_para_reutilizar(build: Path, configuracion: dict[str, str]) -> bool:
    """Rechaza una dist restaurada a la que falten archivos de empaquetado."""
    dist = build / "p4a-storage" / "dists" / configuracion["dist_name"]
    info_path = dist / "dist_info.json"
    if not info_path.is_file():
        return False
    try:
        info = json.loads(info_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"No se pudo leer {info_path}: {error}") from error
    faltantes = []
    hostpython = info.get("hostpython")
    if not hostpython:
        faltantes.append("dist_info.json no declara hostpython")
    else:
        ejecutable = Path(hostpython)
        if not ejecutable.is_absolute():
            ejecutable = dist / ejecutable
        if not ejecutable.is_file():
            faltantes.append(f"hostpython no existe: {ejecutable}")
    for relativo in (
        "build.py",
        "gradlew",
        f"_python_bundle__{ARCH}",
        f"libs/{ARCH}",
    ):
        if not (dist / relativo).exists():
            faltantes.append(f"falta {relativo}")
    if faltantes:
        raise RuntimeError(
            "La dist restaurada no se puede reutilizar de forma segura: "
            + "; ".join(faltantes)
        )
    return True


def compilar(
    raiz: Path,
    p4a: str | None = None,
    perfil: str = "completo",
    reutilizar_dist: bool = False,
) -> Path:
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
        raise RuntimeError(f"No se encontró p4a; instala python-for-android=={P4A_VERSION}")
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
    dist_validada = (
        validar_dist_para_reutilizar(build, configuracion)
        if reutilizar_dist else False
    )
    comando = construir_comando_p4a(
        ejecutable=ejecutable,
        raiz=raiz,
        build=build,
        staging=staging,
        sdk=sdk,
        ndk=ndk,
        configuracion=configuracion,
        reutilizar_dist=reutilizar_dist,
    )
    inicio = time.monotonic()
    try:
        _ejecutar(comando, cwd=salida, env=env)
    finally:
        tiempos = {
            "perfil": perfil,
            "segundos_p4a": round(time.monotonic() - inicio, 3),
            "reutilizar_dist_solicitada": reutilizar_dist,
            "dist_existente_validada": dist_validada,
            "cache_hit": os.environ.get("PUERTOBRAVO_CACHE_HIT", "no_informado"),
            "p4a": P4A_VERSION,
            "ndk": NDK_VERSION,
            "android_api": ANDROID_API,
            "ndk_api": NDK_API,
            "arch": ARCH,
        }
        (build / "compilacion-tiempo.json").write_text(
            json.dumps(tiempos, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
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
        f"Compilación: python-for-android {P4A_VERSION}, Python {PYTHON_VERSION}, SDL2.\n\n"
        f"{alcance}\n\n"
        "Esto sólo demuestra que el empaquetado terminó. No demuestra que la\n"
        "variante funcione en Android. Incluye decodificación FLAC (dr_flac),\n"
        "WAV PCM, salida SDL, el adaptador FINGER* y TextToSpeech Android con\n"
        "cola por IDs, foco y ciclo de vida. TTS tiene pruebas con motor falso en\n"
        "PC y está pendiente de validación física. OGG/MP3, generación\n"
        "local de voces, almacenamiento, TalkBack, portapapeles y cifrado siguen\n"
        "pendientes. Los gestos tampoco tienen validación física.\n\n"
        "Gestos provisionales: un toque con un dedo pulsa Intro; con dos, Escape;\n"
        "con tres, F1. Doble toque con un dedo: punto. Deslizar con un dedo usa\n"
        "las flechas; con dos, páginas y pestañas; con tres, páginas con Control.\n"
        "Mantener un dedo pulsa Espacio; mantener dos, Mayúsculas. Un arrastre\n"
        "largo actúa como palanca. El toque simple espera 300 ms para distinguir\n"
        "el doble toque. La tabla de acciones no ha cambiado.\n\n"
        "Instala la APK sólo en un teléfono de pruebas. Si una excepción de\n"
        "Python impide arrancar, se intentará mostrar un diálogo nativo de SDL;\n"
        "si éste falla, una pantalla desplazable con pygame. Pulsa OK/Cerrar\n"
        "sólo después de leer o copiar la última línea. El traceback completo\n"
        "queda en files/puertobravo-crash.txt dentro del almacenamiento privado\n"
        "de org.puertobravo.ley y entre PUERTOBRAVO_TRACEBACK_INICIO/FIN en\n"
        "logcat. Una señal nativa fatal puede no permitir ninguno de esos avisos.\n\n"
        "Con adb, la copia se puede leer con:\n"
        "  adb run-as org.puertobravo.ley cat files/puertobravo-crash.txt\n"
        "Conserva `adb logcat -e PUERTOBRAVO`, el modelo, la versión de Android\n"
        "y los pasos exactos. No envíes partidas, configuración, voces propias\n"
        "ni otros datos personales.\n",
        encoding="utf-8",
        newline="\n",
    )
    manifiesto = staging / "ANDROID_STAGING.json"
    if manifiesto.is_file():
        shutil.copy2(manifiesto, artefactos / "ANDROID_STAGING.json")
    tiempos = build / "compilacion-tiempo.json"
    if tiempos.is_file():
        shutil.copy2(tiempos, artefactos / "compilacion-tiempo.json")
    print(destino, flush=True)
    return destino


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--p4a", help="Ruta al ejecutable p4a (opcional)")
    parser.add_argument("--perfil", choices=sorted(PERFILES), default="completo")
    parser.add_argument(
        "--reutilizar-dist",
        action="store_true",
        help="Permite reutilizar una dist compatible; sólo usar con la clave de caché de CI",
    )
    args = parser.parse_args(argv)
    compilar(args.raiz, args.p4a, args.perfil, reutilizar_dist=args.reutilizar_dist)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

