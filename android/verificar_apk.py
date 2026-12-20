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
PERFILES_CONTENIDO = {
    "completo": None,
    "ligero": ("data/datos/", "data/sonidos/por_defecto/"),
}


def _segura(nombre: str) -> bool:
    ruta = PurePosixPath(nombre)
    return bool(ruta.parts) and not ruta.is_absolute() and ".." not in ruta.parts and "\\" not in nombre


def inspeccionar(apk: Path, perfil: str = "completo") -> dict:
    try:
        prefijos_permitidos = PERFILES_CONTENIDO[perfil]
    except KeyError:
        raise ValueError(f"Perfil de inspección desconocido: {perfil!r}") from None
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
        for requerido in (
            "assets/private.tar", "lib/arm64-v8a/libSDL2.so",
            "lib/arm64-v8a/libpb_flac.so", "lib/arm64-v8a/libmain.so",
        ):
            if requerido not in nombres:
                raise ValueError("Falta en la APK: " + requerido)
        if any(n.startswith(("lib/x86/", "lib/x86_64/", "lib/armeabi/", "lib/armeabi-v7a/")) for n in nombres):
            raise ValueError("La APK contiene una arquitectura no solicitada")
        with paquete.open("assets/private.tar") as privado:
            with tarfile.open(fileobj=privado, mode="r:gz") as tar:
                miembros = tar.getmembers()
        if "AndroidManifest.xml" not in nombres:
            raise ValueError("Falta AndroidManifest.xml en la APK")
        manifiesto = paquete.read("AndroidManifest.xml")
        # El manifiesto binario guarda las cadenas en UTF-16LE (o UTF-8):
        # sin la acción TTS_SERVICE en <queries>, Android 11+ oculta el
        # motor de voz y el juego no lee nada.
        accion_tts = "android.intent.action.TTS_SERVICE"
        if (accion_tts.encode("utf-16-le") not in manifiesto
                and accion_tts.encode("utf-8") not in manifiesto):
            raise ValueError(
                "El manifiesto no declara TTS_SERVICE en <queries>; "
                "extra-manifest-xml no se aplicó")
        nombres_dex = sorted(n for n in nombres if n == "classes.dex" or (
            n.startswith("classes") and n.endswith(".dex") and n[7:-4].isdigit()))
        dex = b"".join(paquete.read(n) for n in nombres_dex)
    rutas = []
    archivos_datos = 0
    bytes_datos = 0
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
        if miembro.isfile() and nombre.startswith("data/"):
            archivos_datos += 1
            bytes_datos += miembro.size
            if prefijos_permitidos is not None and not nombre.startswith(prefijos_permitidos):
                raise ValueError("Contenido fuera del perfil ligero en private.tar: " + nombre)
        rutas.append(nombre)
    for requerido in ("main.py", "puertobravo_main.py", "juego/app.py", "juego/gestos_pygame.py",
                      "juego/voz_android.py", "juego/voz_android_jni.py"):
        if requerido not in rutas and requerido + "c" not in rutas:
            raise ValueError("Falta código en private.tar: " + requerido)
    if not nombres_dex:
        raise ValueError("Falta classes.dex en la APK")
    for descriptor, nombre in (
        (b"org/puertobravo/ley/PuertoBravoTTS", "PuertoBravoTTS"),
        (b"org/jnius/NativeInvocationHandler", "NativeInvocationHandler"),
    ):
        if descriptor not in dex:
            raise ValueError(f"Falta {nombre} en classes.dex; el puente TTS no está completo")
    return {
        "apk": apk.name,
        "bytes": apk.stat().st_size,
        "sha256": sha256.hexdigest(),
        "entradas_private_tar": len(rutas),
        "perfil": perfil,
        "archivos_datos": archivos_datos,
        "bytes_datos": bytes_datos,
        "arquitectura": "arm64-v8a",
        "datos_privados_detectados": [],
        "puentes_dex_detectados": ["PuertoBravoTTS", "NativeInvocationHandler"],
        "queries_tts_service_en_manifiesto": True,
        "resultado": "Estructura, descriptores DEX y allowlist correctos; funcionalidad Android no validada",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--json", type=Path, dest="json_salida")
    parser.add_argument("--perfil", choices=sorted(PERFILES_CONTENIDO), default="completo")
    args = parser.parse_args(argv)
    informe = inspeccionar(args.apk, args.perfil)
    texto = json.dumps(informe, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.json_salida:
        args.json_salida.write_text(texto, encoding="utf-8", newline="\n")
    print(texto, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
