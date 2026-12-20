"""Empaqueta el contenido opcional como componentes para Releases de GitHub.

La APK base es el perfil ligero (data/datos + sonidos por defecto). Todo lo
demás sale como ZIP por componente con su entrada en componentes.json
(id, nombre, descripción, versión, tamaño, SHA-256, archivo y dependencias),
firmado con la semilla de PUERTOBRAVO_FIRMA_SEMILLA (hex, secreto de Actions;
su clave pública debe estar en CLAVES_PUBLICAS de juego/actualizador.py).
Sin semilla no se genera catálogo: el juego rechaza lo no firmado.

Uso: python herramientas/componentes_android.py --salida dist/componentes --version 1
Publicar una versión nueva: subir --version y lanzar el workflow
«Publicar componentes» (o gh release upload componentes dist/componentes/*).
"""
import argparse
import base64
import hashlib
import json
import os
import sys
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")
from juego import VERSION, actualizador as A, ed25519  # noqa: E402

# (tipo, carpeta en data, prefijo id, nombre, descripción); una subcarpeta = un componente
GRUPOS = (
    ("sonidos", "sonidos", "sonidos-", "Pack de sonidos {n}", "Otro pack de sonidos para el juego."),
    ("musica", "musica", "musica-", "Música de ambiente {n}", "Música de ambiente grabada; sin ella se genera en memoria."),
    ("radio", "radio", "radio-", "Radio {n}", "Programas y música de las emisoras."),
    ("idioma", "idiomas", "idioma-", "Idioma {n}", "El juego en otro idioma."),
    ("voces", "voces", "voces-", "Voces {n}", "Voces grabadas de las escenas."),
    ("mod", "mods", "mod-", "Mod {n}", "Una ampliación hecha con el editor de mods."),
)
EXCLUIR = {"por_defecto", "mi_musica", "propias"}


def inventario(raiz=RAIZ):
    """[(id, tipo, nombre, descripción, [rutas relativas data/...])] desde data/."""
    salida = []
    docs = os.path.join(raiz, "data", "docs")
    if os.path.isdir(docs):
        archivos = [f"data/docs/{n}" for n in sorted(os.listdir(docs)) if os.path.isfile(os.path.join(docs, n))]
        if archivos:
            salida.append(("docs-es", "documentacion", "Manuales", "El manual y las guías del juego.", archivos))
    for tipo, carpeta, prefijo, nombre, descripcion in GRUPOS:
        base = os.path.join(raiz, "data", carpeta)
        if not os.path.isdir(base):
            continue
        for n in sorted(os.listdir(base)):
            ruta = os.path.join(base, n)
            if n in EXCLUIR or n.startswith("."):
                continue
            if os.path.isdir(ruta):
                archivos = []
                for dirpath, _dirs, nombres in os.walk(ruta):
                    for nombre_archivo in sorted(nombres):
                        rel = os.path.relpath(os.path.join(dirpath, nombre_archivo), raiz)
                        archivos.append(rel.replace(os.sep, "/"))
                if archivos:
                    salida.append((prefijo + n, tipo, nombre.format(n=n), descripcion, archivos))
            elif tipo == "mod" and os.path.isfile(ruta):
                salida.append((prefijo + os.path.splitext(n)[0], tipo, nombre.format(n=n), descripcion,
                               [f"data/{carpeta}/{n}"]))
    return salida


def empaquetar(salida, version, semilla_hex, raiz=RAIZ):
    if not semilla_hex:
        raise SystemExit("Falta PUERTOBRAVO_FIRMA_SEMILLA: sin firma el juego no instala componentes.")
    semilla = bytes.fromhex(semilla_hex.strip())
    os.makedirs(salida, exist_ok=True)
    componentes = []
    for cid, tipo, nombre, descripcion, archivos in inventario(raiz):
        archivo = f"{cid}.zip"
        ruta_zip = os.path.join(salida, archivo)
        with zipfile.ZipFile(ruta_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for rel in archivos:
                z.write(os.path.join(raiz, *rel.split("/")), rel)
        datos = open(ruta_zip, "rb").read()
        componentes.append({
            "id": cid, "tipo": tipo, "nombre": nombre, "descripcion": descripcion,
            "version": int(version), "file": archivo, "size": len(datos),
            "sha256": hashlib.sha256(datos).hexdigest(),
            "requiere_juego": VERSION, "dependencias": [],
        })
    manifiesto = {"componentes": componentes}
    manifiesto[A.CAMPO_FIRMA] = base64.b64encode(
        ed25519.firmar(semilla, A.serializar_canonico(manifiesto))).decode("ascii")
    with open(os.path.join(salida, "componentes.json"), "w", encoding="utf-8") as f:
        json.dump(manifiesto, f, ensure_ascii=False, indent=1)
    return componentes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", default=os.path.join(RAIZ, "dist", "componentes"))
    parser.add_argument("--version", type=int, default=1)
    args = parser.parse_args()
    componentes = empaquetar(args.salida, args.version, os.environ.get("PUERTOBRAVO_FIRMA_SEMILLA", ""))
    print(json.dumps({"componentes": len(componentes),
                      "bytes": sum(c["size"] for c in componentes)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
