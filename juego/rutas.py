"""Rutas del juego. Todo lo que el juego necesita o genera vive en la carpeta data.

data/datos      mapas, lugares, misiones, armas y vehículos (JSON)
data/sonidos    los efectos de sonido, en subcarpetas:
                  por_defecto   los sonidos de serie, un archivo por sonido; si falta alguno, el juego lo vuelve a crear
                  <pack>        cada pack de sonidos alternativo en su carpeta (realista, alternativo...)
data/radio      la música de las emisoras; data/radio/mi_musica es tu propia emisora
data/musica     la música de ambiente, una carpeta por situación
data/config     opciones del juego y asignación de botones del mando
data/partidas   partidas guardadas
data/mods       ampliaciones hechas por los jugadores
data/docs       manuales
"""
import os
import shutil
import sys


def base():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# En Android, data de serie vive en la carpeta desempaquetada de p4a, que puede
# borrarse al actualizar. Lo mutable vive fuera, en una carpeta persistente, y
# lo de serie se enlaza dentro: el resto del juego sigue usando rutas.data().
MUTABLES_ANDROID = ("config", "partidas", "logs", "voces_generadas", "mis_opciones",
                    "informes_fallo", "actualizacion", "ia_local", "radio/mi_musica",
                    "voces/propias", "componentes.json", "componentes_de_serie.json",
                    "comunidad_descargada.json")


def _diag_datos(detalle):
    print(f"PUERTOBRAVO_DATOS {detalle}", file=sys.stderr, flush=True)


def carpeta_persistente_android():
    """Carpeta fuera de la desempaquetada (files/app): hermana suya o bajo files."""
    privada = os.environ.get("ANDROID_PRIVATE") or ""
    if not privada:
        return None
    privada = os.path.abspath(privada)
    if os.path.basename(privada) == "app":
        return os.path.join(os.path.dirname(privada), "puertobravo-datos", "data")
    return os.path.join(privada, "puertobravo-datos", "data")


def _tamano(ruta):
    total = 0
    for raiz, _dirs, archivos in os.walk(ruta):
        for nombre in archivos:
            try:
                total += os.path.getsize(os.path.join(raiz, nombre))
            except OSError:
                pass
    return total


def _migrar(serie, persistente):
    """Copia lo mutable de la data antigua; nunca pisa lo ya migrado."""
    import json
    candidatos = [os.path.join(serie, *m.split("/")) for m in MUTABLES_ANDROID]
    recibo = os.path.join(serie, "componentes.json")
    try:
        with open(recibo, encoding="utf-8") as f:
            for datos in (json.load(f).get("componentes") or {}).values():
                for rel in datos.get("archivos") or []:
                    rel = str(rel).replace("\\", "/")
                    if rel.startswith("data/") and ".." not in rel.split("/"):
                        candidatos.append(os.path.join(serie, *rel.split("/")[1:]))
    except (OSError, ValueError, AttributeError):
        pass
    copiados = 0
    for origen in candidatos:
        if not os.path.exists(origen) or os.path.islink(origen):
            continue
        destino = os.path.join(persistente, os.path.relpath(origen, serie))
        if os.path.exists(destino):
            continue
        necesario = _tamano(origen) if os.path.isdir(origen) else os.path.getsize(origen)
        if necesario > shutil.disk_usage(persistente).free:
            _diag_datos("sin_espacio_para_migrar")
            continue
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        if os.path.isdir(origen):
            shutil.copytree(origen, destino)
        else:
            shutil.copy2(origen, destino)
        copiados += 1
    return copiados


def _enlazar_serie(serie, persistente):
    """Enlaza cada archivo de serie que falte; datos/ va entero (nunca se escribe)."""
    if not os.path.isdir(serie):
        return 0
    enlaces = 0
    for raiz, dirs, archivos in os.walk(serie):
        rel = os.path.relpath(raiz, serie)
        destino_dir = persistente if rel == "." else os.path.join(persistente, rel)
        os.makedirs(destino_dir, exist_ok=True)
        if rel == "datos":
            dirs[:] = []
            continue
        for nombre in list(dirs):
            if rel == "." and nombre == "datos":
                destino = os.path.join(persistente, "datos")
                if not os.path.lexists(destino):
                    os.symlink(os.path.join(serie, "datos"), destino, target_is_directory=True)
                    enlaces += 1
                dirs.remove(nombre)
        for nombre in archivos:
            destino = os.path.join(destino_dir, nombre)
            if os.path.islink(destino) and not os.path.exists(destino):
                os.unlink(destino)          # enlace a un archivo de serie retirado
            if not os.path.lexists(destino):
                os.symlink(os.path.join(raiz, nombre), destino)
                enlaces += 1
    return enlaces


def preparar_datos_android(serie, persistente):
    """Deja la data persistente lista y devuelve su ruta. Idempotente."""
    os.makedirs(persistente, exist_ok=True)
    libre = shutil.disk_usage(persistente).free
    migrados = _migrar(serie, persistente) if os.path.abspath(serie) != os.path.abspath(persistente) else 0
    enlaces = _enlazar_serie(serie, persistente)
    _diag_datos(f"ruta={persistente} libre={libre} migrados={migrados} enlaces={enlaces}")
    return persistente


def _data_inicial():
    from . import plataforma
    serie = os.path.join(base(), "data")
    if not plataforma.en_android():
        return serie
    persistente = carpeta_persistente_android()
    if not persistente:
        _diag_datos("sin_ANDROID_PRIVATE se_usa_serie")
        return serie
    try:
        return preparar_datos_android(serie, persistente)
    except OSError as error:
        _diag_datos(f"error={type(error).__name__} se_usa_serie")
        return serie


DATA = _data_inicial()


def data(*partes):
    return os.path.join(DATA, *partes)


def carpeta_data(*partes):
    r = data(*partes)
    os.makedirs(r, exist_ok=True)
    return r


def carpeta_sonidos():
    """Carpeta de los sonidos por defecto. La primera vez ordena lo que hubiera con la organización antigua:
    los archivos sueltos de data/sonidos pasan a data/sonidos/por_defecto y los packs de data/packs a data/sonidos."""
    import shutil
    raiz = carpeta_data("sonidos")
    dest = os.path.join(raiz, POR_DEFECTO)
    os.makedirs(dest, exist_ok=True)
    try:
        for f in os.listdir(raiz):
            origen = os.path.join(raiz, f)
            if os.path.isfile(origen) and not os.path.islink(origen) and (f.lower().endswith(EXT_AUDIO) or f in ("_version.txt", "_niveles.json")):
                if os.path.exists(os.path.join(dest, f)):
                    os.remove(origen)
                else:
                    shutil.move(origen, os.path.join(dest, f))
        viejos = data("packs")
        if os.path.isdir(viejos):
            for f in os.listdir(viejos):
                if os.path.isdir(os.path.join(viejos, f)) and not os.path.exists(os.path.join(raiz, f)):
                    shutil.move(os.path.join(viejos, f), os.path.join(raiz, f))
            shutil.rmtree(viejos, ignore_errors=True)
    except OSError:
        pass
    return dest


EXT_AUDIO = (".wav", ".ogg", ".flac", ".mp3")
# Extensiones de los archivos protegidos (cifrados) del juego compilado. En el código fuente todo es .json legible.
EXT_DATOS = ".pbd"      # datos del juego: mapas, misiones, armas, vehículos
EXT_MOD = ".pbm"        # mods guardados con el editor
EXT_PARTIDA = ".pbs"    # partidas guardadas
EXT_CONFIG = ".pbc"     # opciones, botones del mando y clave del modo IA


def archivo_config(nombre):
    """Ruta de un archivo de configuración: nombre.pbc (protegido) en el juego compilado, nombre.json en el código fuente.
    Si solo existe el de la otra forma (una configuración de antes de compilar), se devuelve ese para leerlo."""
    from . import cifrado
    carpeta = carpeta_data("config")
    propia = os.path.join(carpeta, nombre + (EXT_CONFIG if cifrado.COMPILADO else ".json"))
    return propia
DATOS = data("datos")
MODS = data("mods")
SONIDOS_MODS = data("mods", "sonidos")         # los sonidos propios de los mods: se suman a los del juego, sin sustituir ninguno
PACKS = data("sonidos")                       # aquí dentro va una carpeta por pack
POR_DEFECTO = "por_defecto"
SONIDOS = data("sonidos", POR_DEFECTO)        # los sonidos de serie, que el juego regenera si faltan
RADIO = data("radio")
MI_MUSICA = data("radio", "mi_musica")
MUSICA = data("musica")
DOCS = data("docs")
CONFIG = data("config")
