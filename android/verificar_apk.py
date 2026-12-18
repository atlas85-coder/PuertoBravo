"""Inspecciona una APK sin extraerla y rechaza datos personales empaquetados."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import tarfile
import zipfile


PRIVADOS = (
    "data/actualizacion/", "data/comunidad_descargada.json", "data/config/",
    "data/config_pruebas.json", "data/error.log", "data/ia_local/",
    "data/informes_fallo/", "data/logs/", "data/mis_opciones/",
    "data/partidas/", "data/partidas_pruebas/", "data/partidas_pruebas_",
    "data/phonon/model.q8.gguf", "data/radio/mi_musica/",
    "data/sonidos/_prueba/", "data/voces/propias/", "data/voces_generadas/",
)


def _segura(nombre: str) -> bool:
    ruta = PurePosixPath(nombre)
    return bool(ruta.parts) and not ruta.is_absolute() and ".." not in ruta.parts and "\\" not in nombre


def inspeccionar(apk: Path) -> dict:
    apk = apk.resolve()
    sha256 = hashlib.sha256()
    with apk.open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
            sha256.update(bloque)
    with zipfile.ZipFile(apk) as paquete:
        defectuoso = paquete.testzip()
        if defectuoso:
            raise ValueError("Entrada ZIP dañada: " + defectuoso)
        nombres = set(paquete.namelist())
        for requerido in ("assets/private.tar", "lib/arm64-v8a/libSDL2.so", "lib/arm64-v8a/libmain.so"):
            if requerido not in nombres:
                raise ValueError("Falta en la APK: " + requerido)
        if any(n.startswith(("lib/x86/", "lib/x86_64/", "lib/armeabi/", "lib/armeabi-v7a/")) for n in nombres):
            raise ValueError("La APK contiene una arquitectura no solicitada")
        with paquete.open("assets/private.tar") as privado:
            with tarfile.open(fileobj=privado, mode="r:gz") as tar:
                miembros = tar.getmembers()
    rutas = []
    for miembro in miembros:
        crudo = miembro.name
        if crudo.startswith("/") or "\\" in crudo:
            raise ValueError("Ruta insegura en private.tar: " + crudo)
        nombre = crudo[2:] if crudo.startswith("./") else crudo
        if not _segura(nombre):
            raise ValueError("Ruta insegura en private.tar: " + crudo)
        if miembro.issym() or miembro.islnk() or miembro.isdev():
            raise ValueError("Enlace o dispositivo en private.tar: " + miembro.name)
        if nombre.startswith(PRIVADOS):
            raise ValueError("Dato privado incluido en private.tar: " + nombre)
        rutas.append(nombre)
    for requerido in ("main.py", "puertobravo_main.py", "juego/app.py"):
        if requerido not in rutas and requerido + "c" not in rutas:
            raise ValueError("Falta código en private.tar: " + requerido)
    return {
        "apk": apk.name,
        "bytes": apk.stat().st_size,
        "sha256": sha256.hexdigest(),
        "entradas_private_tar": len(rutas),
        "arquitectura": "arm64-v8a",
        "datos_privados_detectados": [],
        "resultado": "Estructura y allowlist correctas; funcionalidad Android no validada",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--json", type=Path, dest="json_salida")
    args = parser.parse_args(argv)
    informe = inspeccionar(args.apk)
    texto = json.dumps(informe, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.json_salida:
        args.json_salida.write_text(texto, encoding="utf-8", newline="\n")
    print(texto, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
