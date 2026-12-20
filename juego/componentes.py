"""Componentes: lo que se actualiza aparte del juego, sin esperar a una versión nueva.

Idiomas, voces, documentación, packs de sonidos, mods y lo que venga después se publican como componentes sueltos, cada
uno con su número de versión. El juego los busca en la misma fuente que las actualizaciones (Opciones, Actualizaciones:
el servidor del juego, GitHub, las dos o una dirección personalizada) y los instala sin cerrarse.

Cómo funciona:
1. Se lee componentes/componentes.json, junto al version.json de cada fuente (en GitHub, componentes.json en la
   publicación fija «componentes»).
   Va FIRMADO con la misma clave que las versiones del juego: sin firma válida no se instala nada.
2. Cada componente dice su identificador (idioma-en, voces-en, docs-en, pack-retro, mod-valdeolmos...), su tipo, su
   versión, su ZIP con tamaño y SHA-256, y la versión mínima del juego que necesita.
3. Un componente solo puede escribir en las carpetas de su tipo: un idioma, en data/idiomas y en los documentos de ese
   idioma; un pack, en data/sonidos; un mod, en data/mods... Cualquier otra ruta en el ZIP hace que se rechace entero.
4. Lo instalado se apunta en data/componentes.json: qué versión de cada uno. Así se sabe qué hay nuevo. Cada idioma lleva
   además su identidad dentro de su carpeta, data/idiomas/<código>/componente.json ({"id", "version",
   "requiere_juego"}, y "de_serie" si viene con el juego), que escribe herramientas/publicar_componentes.py: así se sabe
   qué versión es un idioma copiado a mano, sin recibo. Ver instalada() y estado().
5. Nunca toca partidas, opciones, tu música ni tus grabaciones propias.
6. Cada componente lleva sus novedades: qué trae cada versión, de la más nueva a la más antigua, en cada idioma
   («novedades» del manifiesto). Se leen antes de instalar y en Opciones, Actualizaciones, Novedades de los componentes.
"""
import json
import os
import shutil
import sys
import shutil
import urllib.parse
import zipfile

from . import VERSION, actualizador as A, registro, rutas
from .i18n import es, tr

ARCHIVO = "componentes.json"
ARCHIVO_SERIE = "componentes_de_serie.json"     # los que trae el juego, con su versión: los escribe la compilación
CARPETA_WEB = "componentes"                       # en el servidor, junto a version.json: componentes/componentes.json y sus ZIP
URL_SERVIDOR = A.URL_SERVIDOR.rsplit("/", 1)[0] + f"/{CARPETA_WEB}/{ARCHIVO}"
TAG_GITHUB = "componentes"
URL_GITHUB = f"https://github.com/{A.REPOSITORIO_GITHUB}/releases/download/{TAG_GITHUB}/{ARCHIVO}"


def url_github(repositorio_configurado=""):
    return f"https://github.com/{A.repositorio(repositorio_configurado)}/releases/download/{TAG_GITHUB}/{ARCHIVO}"


def _diag(detalle):
    print(f"PUERTOBRAVO_COMPONENTES {detalle}", file=sys.stderr, flush=True)


def _destino(partes):
    """Ruta real de un archivo del componente: data/... cae en la data persistente
    de Android. No se resuelve el enlace final: sustituirlo no debe tocar la serie."""
    if partes and partes[0] == "data":
        return os.path.join(rutas.DATA, *partes[1:])
    return os.path.join(rutas.base(), *partes)
MAX_COMPONENTE = 2 * 1024 ** 3
MAX_MIEMBROS = 100000

# Dónde puede escribir cada tipo de componente, relativo a la carpeta del juego.
TIPOS = {
    "idioma": ("data/idiomas/", "data/docs/"),
    "voces": ("data/voces/", "data/phonon/"),
    "documentacion": ("data/docs/",),
    "sonidos": ("data/sonidos/",),
    "mod": ("data/mods/", "data/idiomas/", "data/voces/"),      # el mod, su traducción a cada idioma y sus voces
    "musica": ("data/musica/",),
    "radio": ("data/radio/",),
}
# Lo que dice el menú de cada componente que el juego trae de serie, para que se sepa qué es en cualquier idioma. Se escribe
# en español y herramientas/publicar_componentes.py lo pone en el manifiesto en cada idioma que tiene catálogo («nombres» y
# «descripciones»): así lo entiende también un juego anterior, que lee el nombre y la descripción tal como llegan.
# {idioma} es el nombre del idioma en el de quien lee; la descripción de un pack o de un mod sale de sus datos.
DESCRIPCIONES = {
    "idioma": es("El juego entero en {idioma}: los menús, la historia, los lugares, los objetos, las teclas, el editor de mods y el panel "
                 "del servidor. Después de instalarlo, elígelo en Opciones, Idioma: se aplica al volver a abrir el juego."),
    "voces": es("Las voces grabadas de las escenas de la historia en {idioma}. Sin ellas, las escenas las dice tu lector de pantalla."),
    "documentacion": es("El manual y las demás guías en {idioma}, puestas al día sin esperar a una versión nueva del juego."),
    "sonidos": es("{descripcion} Se elige en Opciones, Sonido y música, Pack de sonidos, y se oye al momento."),
    "mod": es("{descripcion} Se carga solo al abrir el juego. Para quitarlo, desactívalo en Opciones, Mods, o en el editor de mods con Control M."),
}

# Lo que cuenta una versión nueva de un componente cuando quien lo publica no ha escrito sus novedades (issue 63). Como
# las descripciones, herramientas/publicar_componentes.py lo escribe en el manifiesto en cada idioma. {juego} es la
# versión del juego con la que sale.
NOVEDADES_TIPO = {
    "idioma": es("Textos nuevos y corregidos, al día con la versión {juego} del juego, y sus guías puestas al día."),
    "voces": es("Voces nuevas o corregidas, al día con la versión {juego} del juego."),
    "documentacion": es("El manual y las guías, puestos al día con la versión {juego} del juego."),
    "sonidos": es("Sonidos nuevos o cambiados, al día con la versión {juego} del juego."),
    "mod": es("Cambios en el mod, al día con la versión {juego} del juego."),
    "musica": es("Música nueva o cambiada."),
    "radio": es("Programas de radio nuevos o cambiados."),
}
NOVEDADES_PRIMERA = es("Primera versión publicada.")
MAX_NOVEDADES = 30          # cuántas versiones de cada componente lleva el manifiesto, de la más nueva a la más antigua

NOMBRE_TIPO = {"idioma": tr("Idiomas"), "voces": tr("Voces"), "documentacion": tr("Documentación"), "sonidos": tr("Packs de sonidos"), "mod": tr("Mods"),
               "musica": tr("Música de ambiente"), "radio": tr("Radio")}


class Componente:
    def __init__(self, d, url_manifiesto, fuente):
        self.id = str(d["id"])
        self.tipo = str(d["tipo"])
        from . import i18n                                          # el nombre y la descripción, en el idioma del juego si los trae
        cod = i18n.actual()
        self.nombre = str((d.get("nombres") or {}).get(cod) or d.get("nombre") or self.id)
        self.descripcion = str((d.get("descripciones") or {}).get(cod) or d.get("descripcion") or "")
        self.version = int(d["version"])
        self.archivo = str(d["file"])
        self.sha256 = str(d["sha256"]).lower()
        self.tamano = int(d["size"])
        self.requiere = str(d.get("requiere_juego") or "0")
        self.dependencias = [str(x) for x in (d.get("dependencias") or [])]
        self.borra = [str(x) for x in (d.get("borra") or [])]       # lo que una versión anterior traía y esta ya no
        self.novedades = []                                          # [(versión, juego, texto)], de la más nueva a la más antigua
        for n in (d.get("novedades") or [])[:MAX_NOVEDADES]:
            try:
                texto = str((n.get("textos") or {}).get(cod) or n.get("texto") or "").strip()
                if texto:
                    self.novedades.append((int(n["version"]), str(n.get("juego") or ""), texto))
            except (AttributeError, KeyError, TypeError, ValueError):
                continue
        self.novedades.sort(key=lambda x: -x[0])
        junto = urllib.parse.urljoin(url_manifiesto, urllib.parse.quote(self.archivo))
        principal = str(d.get("url") or "")
        espejo = str((d.get("espejos") or {}).get("github") or "")
        orden = [espejo or junto, principal] if fuente == "github" else [junto, principal, espejo] if fuente == "personalizada" else [principal or junto, espejo]
        self.urls = []
        for u in orden:
            if u and u not in self.urls:
                try:
                    A.comprobar_url(u)
                    self.urls.append(u)
                except A.ErrorActualizacion:
                    pass
        if self.tipo not in TIPOS or os.path.basename(self.archivo) != self.archivo or not self.archivo.lower().endswith(".zip"):
            raise A.ErrorFirma(tr("Un componente no es válido: {id}.").format(id=self.id))
        if len(self.sha256) != 64 or not 0 < self.tamano <= MAX_COMPONENTE or not self.urls:
            raise A.ErrorFirma(tr("Un componente no es válido: {id}.").format(id=self.id))

    @property
    def tipo_txt(self):
        return tr(NOMBRE_TIPO.get(self.tipo, self.tipo))

    def novedades_desde(self, version=0):
        """Lo que traen las versiones posteriores a ``version``, de la más nueva a la más antigua: [(versión, juego, texto)]."""
        return [n for n in self.novedades if n[0] > version]


def version_txt(n):
    """Una versión del componente con sus novedades, para decirla: «Versión 5, con el juego 1.8.0: ...»."""
    v, juego, texto = n
    if juego:
        return tr("Versión {v}, con el juego {juego}: {texto}").format(v=v, juego=juego, texto=texto)
    return tr("Versión {v}: {texto}").format(v=v, texto=texto)


def novedades_txt(c, desde=0):
    """Las novedades de un componente desde la versión que tienes, en una frase. Vacío si no trae notas."""
    return " ".join(version_txt(n) for n in c.novedades_desde(desde))


def _leer(nombre, clave, comprobar=True):
    try:
        with open(rutas.data(nombre), encoding="utf-8") as f:
            d = json.load(f)
        archivos = d.get("archivos") if isinstance(d.get("archivos"), dict) else {}
        return {str(k): int(v) for k, v in (d.get(clave) or {}).items()
                if not comprobar or k not in archivos or _archivos_presentes(archivos[k])}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def _archivos_presentes(archivos):
    """Los recibos nuevos detectan una instalación incompleta sin tocar sus archivos (solo se mira si existen).
    Un mod desactivado lleva «.desactivado» al final (gestor_mods.py): cuenta como presente, para que no se reinstale
    y se vuelva a activar en contra de lo que elegiste."""
    if not isinstance(archivos, list) or not archivos:
        return False
    raiz = rutas.base()
    for rel in archivos:
        if not isinstance(rel, str):
            return False
        rel = rel.replace("\\", "/")
        partes = rel.split("/")
        if not rel.startswith("data/") or ":" in rel or ".." in partes:      # con esto basta: no hace falta realpath, que es lento con miles
            return False
        destino = _destino(partes)
        if not os.path.isfile(destino) and not os.path.isfile(_desactivado(destino)):
            return False
    return True


def _desactivado(destino):
    from .gestor_mods import DESACTIVADO
    return destino + DESACTIVADO


def instalados(solo_propios=False, comprobar=True):
    """La versión de cada componente que hay: la más alta entre lo que trae el juego de serie y lo instalado después."""
    propios = _leer(ARCHIVO, "instalados", comprobar=comprobar)
    if solo_propios:
        return propios
    r = _leer(ARCHIVO_SERIE, "de_serie", comprobar=comprobar)
    for k, v in propios.items():
        r[k] = max(v, r.get(k, 0))
    return r


MANIFIESTO = "componente.json"      # en data/idiomas/<código>: qué componente es esa carpeta y qué versión trae
PREFIJO_IDIOMA = "idioma-"

# De dónde sale la versión instalada de un componente (instalada()).
RECIBO, DE_LA_CARPETA, DESCONOCIDA, NO_ESTA = "recibo", "manifiesto", "desconocida", "no_esta"

# Qué pasa con un componente publicado frente al que tienes (estado()). Los de OFRECIBLES salen para instalar.
NUEVO, TRADUCCION, COMPATIBILIDAD, VERSION_NUEVA = "nuevo", "traduccion", "compatibilidad", "version"
SIN_VERSION, INCOMPATIBLE, AL_DIA, MAS_NUEVA = "desconocida", "incompatible", "al_dia", "mas_nueva"
OFRECIBLES = (NUEVO, TRADUCCION, COMPATIBILIDAD, VERSION_NUEVA, SIN_VERSION)


def leer_manifiesto(ruta):
    """El manifiesto de un idioma, comprobado: {"id", "version", "requiere_juego", "de_serie"}, o None si no hay o no vale
    (sin id de idioma, con una versión que no es un entero o con una versión del juego mal escrita)."""
    try:
        with open(ruta, encoding="utf-8") as f:
            d = json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        registro.info("componentes", "Manifiesto de idioma que no se puede leer", ruta=ruta)
        return None
    if not isinstance(d, dict):
        return None
    cid, version, requiere = d.get("id"), d.get("version"), str(d.get("requiere_juego") or "")
    if (not isinstance(cid, str) or not cid.startswith(PREFIJO_IDIOMA) or isinstance(version, bool) or not isinstance(version, int)
            or version < 1 or not A.version_valida(requiere)):
        registro.info("componentes", "Manifiesto de idioma no válido", ruta=ruta)
        return None
    return {"id": cid, "version": version, "requiere_juego": requiere, "de_serie": d.get("de_serie") is True}


def manifiestos():
    """Los idiomas que dicen quiénes son: {id: manifiesto} de cada data/idiomas/<carpeta>/componente.json. Se casan por el
    id, no por el nombre de la carpeta; si dos carpetas dicen ser el mismo, vale la de versión más alta."""
    carpeta = rutas.data("idiomas")
    try:
        nombres = sorted(os.listdir(carpeta))
    except OSError:
        return {}
    r = {}
    for cod in nombres:
        m = leer_manifiesto(os.path.join(carpeta, cod, MANIFIESTO))
        if m and (m["id"] not in r or m["version"] > r[m["id"]]["version"]):
            r[m["id"]] = m
    return r


def _idioma_sin_manifiesto(cid):
    """¿Hay en data/idiomas/<código> un idioma sin manifiesto, en la carpeta donde instalaría este componente? Una copia a
    mano de antes, de la que no se sabe la versión."""
    cod = cid[len(PREFIJO_IDIOMA):] if cid.startswith(PREFIJO_IDIOMA) else ""
    if not cod or not cod.replace("-", "").replace("_", "").isalnum():
        return False
    carpeta = rutas.data("idiomas", cod)
    return os.path.isfile(os.path.join(carpeta, "textos.json")) and not os.path.exists(os.path.join(carpeta, MANIFIESTO))


def instalada(cid, hay=None, man=None):
    """La versión que tienes de un componente y de dónde sale: (versión, origen).
    1. El recibo (data/componentes.json, o lo que trae el juego de serie): (v, RECIBO). Si la carpeta del idioma dice una
       versión más alta, vale esa, (v, DE_LA_CARPETA): se copió encima después, y nunca se ofrece una versión menor.
    2. Sin recibo, el manifiesto de la carpeta del idioma: (v, DE_LA_CARPETA).
    3. Sin ninguno, pero con el idioma en su carpeta: (None, DESCONOCIDA), que no es lo mismo que anticuado.
    4. Si no lo tienes: (0, NO_ESTA)."""
    hay = instalados() if hay is None else hay
    man = manifiestos() if man is None else man
    v, m = hay.get(cid) or 0, man.get(cid)
    if v:
        return (m["version"], DE_LA_CARPETA) if m and m["version"] > v else (v, RECIBO)
    if m:
        return m["version"], DE_LA_CARPETA
    if _idioma_sin_manifiesto(cid):
        return None, DESCONOCIDA
    return 0, NO_ESTA


def compatible(c):
    """¿Sirve el componente publicado con esta versión del juego? Una versión mal escrita no sirve."""
    try:
        return A.clave_version(VERSION) >= A.clave_version(c.requiere)
    except ValueError:
        return False


class Estado:
    """Lo que pasa con un componente publicado frente al tuyo: la versión que tienes (None si no se sabe), de dónde sale,
    el motivo (NUEVO, TRADUCCION, COMPATIBILIDAD, VERSION_NUEVA, SIN_VERSION, INCOMPATIBLE, AL_DIA o MAS_NUEVA) y la
    versión del juego que pedía la tuya, si su carpeta lo dice."""

    def __init__(self, instalada, origen, motivo, requiere_tuya=""):
        self.instalada, self.origen, self.motivo, self.requiere_tuya = instalada, origen, motivo, requiere_tuya

    @property
    def ofrecible(self):
        return self.motivo in OFRECIBLES


def estado(c, hay=None, man=None):
    """Compara el componente publicado con el tuyo, solo por su id y su versión entera. Se ofrece solo si la publicada es
    mayor que la tuya y sirve con este juego; con una igual o menor, nunca."""
    man = manifiestos() if man is None else man
    v, origen = instalada(c.id, hay, man)
    tuya = (man.get(c.id) or {}).get("requiere_juego", "")
    if origen in (RECIBO, DE_LA_CARPETA) and c.version <= v:
        return Estado(v, origen, AL_DIA if c.version == v else MAS_NUEVA, tuya)
    if not compatible(c):
        return Estado(v, origen, INCOMPATIBLE, tuya)
    if origen == NO_ESTA:
        return Estado(0, origen, NUEVO)
    if origen == DESCONOCIDA:
        return Estado(None, origen, SIN_VERSION)
    if c.tipo != "idioma":
        return Estado(v, origen, VERSION_NUEVA, tuya)
    try:
        mas_reciente = bool(tuya) and A.clave_version(c.requiere) > A.clave_version(tuya)
    except ValueError:
        mas_reciente = False
    return Estado(v, origen, COMPATIBILIDAD if mas_reciente else TRADUCCION, tuya)


def estados(publicados):
    """{id: Estado} de todos los publicados, leyendo una sola vez los recibos y los manifiestos."""
    hay, man = instalados(), manifiestos()
    return {cid: estado(c, hay, man) for cid, c in publicados.items()}


def _apuntar(cid, version, archivos=None):
    # Conserva también los recibos incompletos: otra instalación no debe borrar
    # la versión que permite reparar sin pisar los archivos que aún existen.
    d = {"instalados": instalados(solo_propios=True, comprobar=False)}
    try:
        with open(rutas.data(ARCHIVO), encoding="utf-8") as f:
            anterior = json.load(f)
        d["archivos"] = anterior.get("archivos", {}) if isinstance(anterior.get("archivos"), dict) else {}
    except (OSError, ValueError, AttributeError):
        d["archivos"] = {}
    if version is None:
        d["instalados"].pop(cid, None)
        d["archivos"].pop(cid, None)
    else:
        d["instalados"][cid] = int(version)
        if archivos is not None:
            d["archivos"][cid] = archivos
        else:
            d["archivos"].pop(cid, None)
    tmp = rutas.data(ARCHIVO + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, rutas.data(ARCHIVO))


def fuentes(fuente, url_personalizada="", repositorio_configurado=""):
    if fuente == "github":
        return [("github", url_github(repositorio_configurado))]
    if fuente == "ambas":
        return [("servidor", URL_SERVIDOR), ("github", url_github(repositorio_configurado))]
    if fuente == "personalizada":
        url = str(url_personalizada or "").strip()
        if not url:
            raise A.ErrorActualizacion(tr("Has elegido una dirección personalizada, pero no has escrito ninguna. Escríbela en Opciones, Actualizaciones."))
        A.comprobar_url(url)
        return [("personalizada", urllib.parse.urljoin(url, f"{CARPETA_WEB}/{ARCHIVO}"))]
    return [("servidor", URL_SERVIDOR)]


def consultar(fuente="servidor", url_personalizada="", abrir=None, claves=None, repositorio_configurado=""):
    """Los componentes publicados: {id: Componente}, el de versión más alta de cada uno entre las fuentes."""
    abrir = abrir or A.abrir_red
    todos, errores = {}, []
    for nombre, url in fuentes(fuente if fuente in A.FUENTES else "servidor", url_personalizada, repositorio_configurado):
        try:
            m = A._leer_manifiesto(url, A.NOMBRE_FUENTE[nombre], abrir)
            A.verificar_firma(m, claves)
            for d in m.get("componentes") or []:
                try:
                    c = Componente(d, url, nombre)
                except (KeyError, TypeError, ValueError, A.ErrorActualizacion):
                    continue
                if c.id not in todos or c.version > todos[c.id].version:
                    todos[c.id] = c
        except A.ErrorActualizacion as e:
            errores.append(e)
        except ValueError as e:
            errores.append(A.ErrorFirma(str(e)))
    if not todos and errores:
        raise errores[0]
    return todos


def novedades(publicados):
    """Los que se pueden instalar o actualizar con este juego: [(Componente, versión instalada o 0)]. Deja fuera los que
    piden un juego más nuevo y los que ya tienes en la misma versión o en una más nueva (estado())."""
    e = estados(publicados)
    r = [(c, e[cid].instalada or 0) for cid, c in publicados.items() if e[cid].ofrecible]
    return sorted(r, key=lambda x: (x[0].tipo, x[0].nombre))


def _comprobar_zip(z, tipo):
    permitidas = TIPOS[tipo]
    miembros = z.infolist()
    if len(miembros) > MAX_MIEMBROS:
        raise A.ErrorFirma(tr("El componente es demasiado grande."))
    for m in miembros:
        nombre = m.filename.replace("\\", "/")
        partes = [p for p in nombre.split("/") if p]
        if nombre.startswith("/") or ":" in nombre or ".." in partes or (m.external_attr >> 16) & 0o170000 == 0o120000:
            raise A.ErrorFirma(tr("El componente contiene rutas no permitidas. No se instala."))
        if not m.is_dir() and not any(nombre.startswith(p) for p in permitidas):
            raise A.ErrorFirma(tr("El componente intenta escribir fuera de su sitio. No se instala."))
        if any(x in partes for x in A.INTOCABLES):
            raise A.ErrorFirma(tr("El componente intenta tocar tus datos personales. No se instala."))
    return miembros


def _poner_todo_o_nada(nuevos):
    """Pone los archivos ya escritos al lado (.nuevo) en su sitio, todos o ninguno (1.8.5, PR 109). Primero aparta los
    actuales (.anterior): si alguno está en uso, como una voz que está sonando, Windows no deja moverlo, se devuelve lo
    apartado y no cambia nada. Antes se sustituían uno a uno, y un archivo en uso a mitad dejaba mezcladas dos versiones.
    Si después falla al ponerlos, se restaura lo de antes."""
    apartados = []                                               # [(destino, anterior)]
    destino = None
    try:
        for _, destino in nuevos:
            if os.path.exists(destino):
                anterior = destino + ".anterior"
                if os.path.exists(anterior):
                    os.remove(anterior)
                os.replace(destino, anterior)
                apartados.append((destino, anterior))
    except OSError as e:
        for d, anterior in reversed(apartados):
            try:
                os.replace(anterior, d)
            except OSError:
                pass
        raise A.ErrorActualizacion(tr("Un archivo del componente está en uso, seguramente una voz que está sonando: {archivo}. No se ha cambiado nada. "
                                      "Espera un momento y vuelve a intentarlo, o reinicia el juego.").format(archivo=os.path.basename(destino or ""))) from e
    puestos = []
    try:
        for tmp, destino in nuevos:
            os.replace(tmp, destino)
            puestos.append(destino)
    except OSError:
        for d in puestos:                                        # se deshace: fuera lo nuevo, vuelve lo de antes
            try:
                os.remove(d)
            except OSError:
                pass
        for d, anterior in apartados:
            try:
                os.replace(anterior, d)
            except OSError:
                pass
        raise
    for _, anterior in apartados:
        try:
            os.remove(anterior)
        except OSError:
            pass


def instalar(c, progreso=None, cancelado=None, abrir=None):
    """Descarga, comprueba e instala un componente. Devuelve la frase para decir."""
    faltan = [d for d in c.dependencias if not instalados().get(d)]
    if faltan:
        raise A.ErrorActualizacion(tr("Antes hay que instalar: {nombres}.").format(nombres=", ".join(faltan)))
    libre = shutil.disk_usage(rutas.DATA).free
    _diag(f"instalar id={c.id} version={c.version} tamano={c.tamano} libre={libre}")
    if c.tamano * 2 > libre:
        raise A.ErrorActualizacion(tr("No hay espacio libre suficiente para descargar e instalar este componente."))
    reparar = instalados(comprobar=False).get(c.id) == c.version
    class _Info:
        archivo, sha256, tamano, urls = c.archivo, c.sha256, c.tamano, c.urls
    carpeta = os.path.join(A.carpeta_trabajo(), "componentes")
    ruta = A.descargar(_Info, carpeta, progreso=progreso, cancelado=cancelado, abrir=abrir)
    raiz = os.path.abspath(os.path.dirname(rutas.DATA))
    nuevos = []                                                  # [(archivo .nuevo, destino)]
    try:
        with zipfile.ZipFile(ruta) as z:
            miembros = _comprobar_zip(z, c.tipo)
            for m in miembros:
                partes = [p for p in m.filename.replace("\\", "/").split("/") if p]
                destino = os.path.abspath(_destino(partes))
                if not destino.startswith(os.path.abspath(rutas.DATA) + os.sep):
                    raise A.ErrorFirma(tr("El componente contiene rutas no permitidas. No se instala."))
                if m.is_dir():
                    os.makedirs(destino, exist_ok=True)
                    continue
                if os.path.isfile(_desactivado(destino)) and not os.path.isfile(destino):
                    destino = _desactivado(destino)         # un mod que desactivaste se actualiza, pero sigue desactivado
                if reparar and os.path.isfile(destino):
                    continue                    # misma versión: repón solo lo ausente, sin pisar ediciones locales
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                tmp = destino + ".nuevo"
                with z.open(m) as origen, open(tmp, "wb") as f:
                    shutil.copyfileobj(origen, f, 1024 * 1024)
                nuevos.append((tmp, destino))
        _poner_todo_o_nada(nuevos)
    except zipfile.BadZipFile:
        raise A.ErrorFirma(tr("El componente está dañado.")) from None
    except OSError as e:
        raise A.error_de_disco(e, tr("instalar el componente")) from e
    finally:
        for tmp, _ in nuevos:                                    # lo que no llegó a ponerse
            try:
                os.remove(tmp)
            except OSError:
                pass
        try:
            os.remove(ruta)
        except OSError:
            pass
    for b in (() if reparar else c.borra):                         # reparar no retira archivos locales existentes
        b = b.replace("\\", "/")
        if ".." in b or not any(b.startswith(p) for p in TIPOS[c.tipo]):
            continue
        r = os.path.abspath(_destino(b.split("/")))
        if r.startswith(os.path.abspath(rutas.DATA) + os.sep) and os.path.isfile(r) and not os.path.islink(r):
            try:
                os.remove(r)
            except OSError:
                pass
    _apuntar(c.id, c.version, [m.filename.replace("\\", "/") for m in miembros if not m.is_dir()])
    _diag(f"instalado id={c.id} version={c.version}")
    return tr("{nombre} instalado, versión {version}.").format(nombre=c.nombre, version=c.version)


def reinicio_necesario(c):
    """Un idioma o unas voces del idioma en uso se notan al reiniciar; lo demás, al momento o al volver a abrirlo."""
    return c.tipo in ("idioma", "voces")


def desinstalar(cid):
    """Borra un componente instalado por el jugador y restaura lo de serie enlazado.
    Lo de serie no se borra: sin recibo propio no hay nada que quitar."""
    propios = instalados(solo_propios=True, comprobar=False)
    if cid not in propios:
        raise A.ErrorActualizacion(tr("Ese componente no está instalado aparte: viene con el juego o no lo tienes."))
    try:
        with open(rutas.data(ARCHIVO), encoding="utf-8") as f:
            archivos = (json.load(f).get("archivos") or {}).get(cid) or []
    except (OSError, ValueError, AttributeError):
        archivos = []
    borrados = 0
    for rel in archivos:
        rel = str(rel).replace("\\", "/")
        partes = rel.split("/")
        if not rel.startswith("data/") or ".." in partes or any(x in partes for x in A.INTOCABLES):
            continue
        destino = _destino(partes)
        if os.path.isfile(destino) and not os.path.islink(destino):
            try:
                os.remove(destino)
                borrados += 1
            except OSError:
                pass
    _apuntar(cid, None)
    from . import plataforma
    if plataforma.en_android():
        serie = os.path.join(rutas.base(), "data")
        try:
            rutas.preparar_datos_android(serie, rutas.DATA)   # vuelve el enlace a lo de serie
        except OSError:
            pass
    _diag(f"desinstalado id={cid} archivos={borrados}")
    return tr("Componente borrado. Si venía algo de serie debajo, vuelve a usarse.")
