"""Prepara el árbol fuente de Android sin copiar datos personales.

Este script no compila ni valida el juego. Copia el código y los datos de serie
controlados por git a ``build/android_src``; python-for-android usa esa copia.
El perfil ``ligero`` limita los datos a lo básico y a los sonidos por defecto.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path, PurePosixPath

PREFIJOS_DATOS = (
    "data/datos/",
    "data/docs/",
    "data/idiomas/",
    "data/mods/",
    "data/musica/",
    "data/phonon/",
    "data/radio/",
    "data/sonidos/",
    "data/voces/",
)
PERFILES_DATOS = {
    "completo": PREFIJOS_DATOS,
    "ligero": (
        "data/datos/",
        "data/sonidos/por_defecto/",
    ),
}
PREFIJOS_PRIVADOS = (
    "data/actualizacion/",
    "data/comunidad_descargada.json",
    "data/config/",
    "data/config_pruebas.json",
    "data/error.log",
    "data/ia_local/",
    "data/informes_fallo/",
    "data/logs/",
    "data/mis_opciones/",
    "data/partidas/",
    "data/partidas_pruebas/",
    "data/partidas_pruebas_",
    "data/phonon/model.q8.gguf",
    "data/radio/mi_musica/",
    "data/sonidos/_prueba/",
    "data/voces/propias/",
    "data/voces_generadas/",
)
DIRECTORIOS_MUTABLES = (
    "data/config",
    "data/partidas",
    "data/radio/mi_musica",
    "data/voces_generadas",
    "data/logs",
)
DEPENDENCIAS_PENDIENTES = {
    "sounddevice/PortAudio": "La salida PCM necesita un adaptador Android.",
    "soundfile/libsndfile": "FLAC, Ogg y MP3 necesitan una biblioteca Android o un decodificador equivalente.",
    "accessible-output2/SAPI": "La voz necesita Android TextToSpeech y su ciclo asíncrono.",
    "ptts": "El motor local de voces no tiene una receta Android validada.",
    "pywin32/wxPython": "Son dependencias de Windows; no se incluyen en la APK.",
}


def _ruta_relativa(valor: str) -> PurePosixPath:
    ruta = PurePosixPath(valor)
    if ruta.is_absolute() or ".." in ruta.parts or not ruta.parts:
        raise ValueError(f"Ruta de datos no segura: {valor!r}")
    return ruta


def _prefijos_perfil(perfil: str) -> tuple[str, ...]:
    try:
        return PERFILES_DATOS[perfil]
    except KeyError:
        raise ValueError(f"Perfil de contenido desconocido: {perfil!r}") from None


def es_dato_de_serie(valor: str, perfil: str = "completo") -> bool:
    """Indica si una ruta tracked pertenece al perfil y no es privada."""
    ruta = _ruta_relativa(valor).as_posix()
    return (
        ruta.startswith(_prefijos_perfil(perfil))
        and not ruta.startswith(PREFIJOS_PRIVADOS)
    )


def _archivos_tracked(raiz: Path) -> list[PurePosixPath]:
    resultado = subprocess.run(
        ["git", "-C", str(raiz), "ls-files", "-z", "--", "data"],
        check=True,
        stdout=subprocess.PIPE,
    )
    return [_ruta_relativa(v) for v in resultado.stdout.decode("utf-8").split("\0") if v]


def _copiar(archivo: Path, destino: Path) -> None:
    if archivo.is_symlink() or not archivo.is_file():
        raise ValueError(f"Solo se admiten archivos regulares: {archivo}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(archivo, destino)


def _copiar_codigo(raiz: Path, destino: Path) -> None:
    def ignorar(_carpeta, nombres):
        return {
            n for n in nombres
            if n in {".git", ".venv", "__pycache__"} or n.endswith((".pyc", ".pyo"))
        }

    shutil.copytree(raiz / "juego", destino / "juego", ignore=ignorar)
    _copiar(raiz / "main.py", destino / "puertobravo_main.py")
    for nombre in ("LICENSE", "LICENCIAS.md", "LEEME.txt"):
        archivo = raiz / nombre
        if archivo.is_file():
            _copiar(archivo, destino / nombre)
    (destino / "main.py").write_text(
        '"""Entrada de la APK; la lógica sigue en puertobravo_main.py."""\n'
        "import os\n"
        "import sys\n"
        "from pathlib import Path\n\n"
        "RAIZ = Path(__file__).resolve().parent\n"
        "os.chdir(RAIZ)\n"
        "os.environ.setdefault(\"PUERTOBRAVO_IDIOMA\", \"es\")\n"
        "os.environ.setdefault(\"PYTHONUTF8\", \"1\")\n"
        "os.environ.setdefault(\"PYGAME_HIDE_SUPPORT_PROMPT\", \"1\")\n\n"
        "from puertobravo_main import main\n\n"
        "if __name__ == \"__main__\":\n"
        "    sys.exit(main())\n",
        encoding="utf-8",
        newline="\n",
    )


def preparar(raiz: Path, destino: Path, perfil: str = "completo") -> dict:
    """Crea el staging y devuelve un manifiesto solo con rutas relativas."""
    prefijos = _prefijos_perfil(perfil)
    raiz = raiz.resolve()
    destino = destino.resolve()
    build = (raiz / "build").resolve()
    if destino == build or build not in destino.parents:
        raise ValueError("El staging de Android debe estar en una subcarpeta de build/")
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    _copiar_codigo(raiz, destino)

    incluidos = []
    excluidos = []
    total = 0
    for relativa in _archivos_tracked(raiz):
        nombre = relativa.as_posix()
        if not es_dato_de_serie(nombre, perfil):
            if nombre.startswith(PREFIJOS_PRIVADOS):
                excluidos.append(nombre)
            continue
        origen = raiz / Path(*relativa.parts)
        _copiar(origen, destino / Path(*relativa.parts))
        incluidos.append(nombre)
        total += origen.stat().st_size
    for nombre in DIRECTORIOS_MUTABLES:
        (destino / nombre).mkdir(parents=True, exist_ok=True)

    manifiesto = {
        "perfil": perfil,
        "prefijos_datos": list(prefijos),
        "archivos_datos_de_serie": len(incluidos),
        "archivos_totales": sum(1 for p in destino.rglob("*") if p.is_file()),
        "bytes_datos_de_serie": total,
        "datos_de_serie": incluidos,
        "rutas_privadas_excluidas": excluidos,
        "dependencias_pendientes": DEPENDENCIAS_PENDIENTES,
        "advertencia": "Staging de compilación; no demuestra funcionamiento en Android.",
    }
    (destino / "ANDROID_STAGING.json").write_text(
        json.dumps(manifiesto, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifiesto


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--destino", type=Path)
    parser.add_argument("--perfil", choices=sorted(PERFILES_DATOS), default="completo")
    args = parser.parse_args(argv)
    raiz = args.raiz.resolve()
    destino = args.destino or raiz / "build" / "android_src"
    manifiesto = preparar(raiz, destino, args.perfil)
    print(json.dumps({
        "destino": str(destino),
        "perfil": args.perfil,
        "bytes_datos_de_serie": manifiesto["bytes_datos_de_serie"],
        "rutas_privadas_excluidas": len(manifiesto["rutas_privadas_excluidas"]),
        "dependencias_pendientes": len(DEPENDENCIAS_PENDIENTES),
    }, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
