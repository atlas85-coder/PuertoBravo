"""Opciones, Actualizaciones, Componentes: idiomas, voces, documentación, packs de sonidos y mods sueltos.

Se buscan en la misma fuente que las versiones del juego (componentes.py) y se instalan sin cerrar el juego. La lista
solo trae lo que hay que hacer: los componentes que no tienes y los que tienen una versión nueva; lo que ya trae el juego
o ya instalaste, al día, no sale. Si no hay nada, se dice y no se abre ninguna lista. Intro instala o actualiza el elegido,
e «Instalar todo» los pone todos de una vez. Al arrancar, si está activado, se mira si hay componentes nuevos y se avisa.
F1 sobre un componente dice qué es y qué traen sus versiones nuevas; Novedades de los componentes (aquí y en Opciones,
Actualizaciones) abre el historial de cada uno, versión a versión, lo tengas o no (issue 63).
Cada línea dice la versión que tienes (o que es desconocida), la que hay, el juego que pide y el motivo; lo que pide un
juego más nuevo no se ofrece, se dice que no es compatible (componentes.estado(), issue 167).
"""
from .i18n import es, tr

from . import componentes as C, registro
from .menus import Menu, Opcion
from .menus_actualizar import TEXTO_FUENTE, Tarea, _abrir, texto_progreso


def tamano_txt(n):
    """Lo que ocupa una descarga, dicho con su unidad: «48 megas», «3,5 megas», «120 kilobytes»."""
    if n < 1024 ** 2:
        k = max(1, round(n / 1024))
        return tr("1 kilobyte") if k == 1 else tr("{n} kilobytes").format(n=k)
    m = n / 1024 ** 2
    coma = "," if tr("coma decimal") == "coma decimal" else "."      # la coma decimal del idioma
    t = f"{m:.1f}".replace(".", coma).replace(coma + "0", "") if m < 10 else str(round(m))
    return tr("{n} megas").format(n=t)


def _linea(c, e):
    """La línea de un componente para instalar: la versión que tienes (o desconocida), la que hay, el juego que pide y el
    motivo (traducción nueva, actualización de compatibilidad, versión nueva o nuevo)."""
    datos = dict(tipo=c.tipo_txt, nombre=c.nombre, version=c.version, tuya=e.instalada, requiere=c.requiere, tamano=tamano_txt(c.tamano))
    if e.motivo == C.TRADUCCION:
        return tr("{tipo}: {nombre}, traducción nueva, versión {version}: tienes la {tuya}, pide el juego {requiere} o posterior, {tamano}").format(**datos)
    if e.motivo == C.COMPATIBILIDAD:
        return tr("{tipo}: {nombre}, actualización de compatibilidad a la versión {version}: tienes la {tuya}, pide el juego {requiere} o posterior, {tamano}").format(**datos)
    if e.motivo == C.SIN_VERSION:
        return tr("{tipo}: {nombre}, versión {version}: la que tienes es de versión desconocida, pide el juego {requiere} o posterior, {tamano}").format(**datos)
    if e.motivo == C.VERSION_NUEVA:
        return tr("{tipo}: {nombre}, actualización a la versión {version}: tienes la {tuya}, pide el juego {requiere} o posterior, {tamano}").format(**datos)
    return tr("{tipo}: {nombre}, nuevo, {tamano}").format(**datos)


def detalle_txt(c, e):
    """Para F1: la versión que tienes, la que hay, el juego que pide y por qué sale, en frases enteras."""
    datos = dict(version=c.version, tuya=e.instalada, requiere=c.requiere, antes=e.requiere_tuya)
    if e.motivo == C.TRADUCCION:
        return tr("Traducción nueva: tienes la versión {tuya} y hay la {version}, que pide el juego {requiere} o posterior.").format(**datos)
    if e.motivo == C.COMPATIBILIDAD:
        return tr("Actualización de compatibilidad: la versión {version} está hecha para el juego {requiere}, y la que tienes, la {tuya}, para el {antes}.").format(**datos)
    if e.motivo == C.SIN_VERSION:
        return tr("La copia que tienes no dice qué versión es: puede ser más antigua o más nueva. Hay la versión {version}, que pide el juego "
                  "{requiere} o posterior. Si la pusiste a mano y está al día, no hace falta instalarla; no se instala sola.").format(**datos)
    if e.motivo == C.VERSION_NUEVA:
        return tr("Tienes la versión {tuya} y hay la {version}, que pide el juego {requiere} o posterior.").format(**datos)
    if e.motivo == C.INCOMPATIBLE:
        return tr("La versión {version} no es compatible con esta versión del juego: pide el juego {requiere} o posterior. Actualiza antes el juego.").format(**datos)
    if e.motivo == C.MAS_NUEVA:
        return tr("Tu copia es más nueva: tienes la versión {tuya}, y la publicada es la {version}.").format(**datos)
    if e.motivo == C.AL_DIA:
        return tr("Lo tienes al día, en la versión {tuya}.").format(**datos)
    return tr("No lo tienes. Hay la versión {version}, que pide el juego {requiere} o posterior.").format(**datos)


def buscar(app):
    """Busca los componentes publicados y abre la lista."""
    cfg = app.cfg

    def trabajo(tarea):
        return C.consultar(cfg["act_fuente"], cfg["act_url"], abrir=_abrir(app), claves=getattr(app, "act_claves", None), repositorio_configurado=cfg.get("act_repositorio", ""))

    def fin(publicados, error):
        registro.info("componentes", "Búsqueda de componentes", fuente=cfg["act_fuente"], hay=len(publicados or {}),
                      error=f"{type(error).__name__}: {error}" if error is not None else "ninguno")
        if error is not None:
            app.son("error")
            app.decir(str(error) if isinstance(error, C.A.ErrorActualizacion) else tr("No se pudo consultar la lista de componentes."), True)
            return
        if not lista(app, publicados or {}):
            app.son("guardado")
            texto = tr("Tienes todos los componentes al día: no hay nada que instalar ni que actualizar.")
            n = len(incompatibles(app, publicados or {}))
            if n:
                texto += " " + tr("Hay {n} con una versión nueva que no es compatible con esta versión del juego: actualiza antes el juego.").format(n=n)
            app.decir(texto, True)
    app.abrir(Tarea(app, tr("Buscando componentes en {v}").format(v=TEXTO_FUENTE[cfg["act_fuente"]]), trabajo, fin))


ORDEN = ("idioma", "voces", "documentacion", "sonidos", "mod", "musica", "radio")

# Qué trae cada categoría, para F1: así se sabe, por ejemplo, que los idiomas son otros idiomas y no más diálogos en español
QUE_TRAE = {
    "idioma": es("Los otros idiomas del juego, como el inglés, el portugués, el ruso, el vietnamita o el polaco, con sus guías. No son más diálogos: el español viene con el juego y se pone al día con cada versión, así que si juegas en español no te hace falta ninguno."),
    "voces": es("Las voces grabadas de las escenas de la historia en otros idiomas. Las del español vienen con el juego."),
    "documentacion": es("El manual y las demás guías, corregidos sin esperar a una versión nueva del juego."),
    "sonidos": es("Packs de sonidos: otra manera de sonar el juego, que se elige en Opciones, Sonido y música, Pack de sonidos."),
    "mod": es("Mods: ciudades, historias, misiones y cosas nuevas hechas con el editor de mods, que se activan y desactivan en Opciones, Mods."),
}


def que_trae(tipo):
    return tr(QUE_TRAE[tipo]) if tipo in QUE_TRAE else ""


def _orden(tipo):
    return ORDEN.index(tipo) if tipo in ORDEN else len(ORDEN)


def interesa(app, c):
    """¿Es de una categoría que quieres ver? Las que no (Categorías que te interesan) no salen ni te avisan."""
    return c.tipo not in (app.cfg["comp_sin_interes"] or [])


def pendientes(app, publicados, solo_seguros=False):
    """Lo que puedes instalar o actualizar de las categorías que te interesan. novedades() ya deja fuera los que piden un
    juego más nuevo y los que tienes iguales o más nuevos. Con ``solo_seguros``, tampoco los de versión desconocida (un
    idioma copiado a mano sin manifiesto): no se avisa de ellos al arrancar ni se instalan solos o con Instalar todo,
    porque tu copia puede ser más nueva."""
    r = [c for c, _ in C.novedades(publicados) if interesa(app, c)]
    if solo_seguros:
        e = C.estados({c.id: c for c in r})
        r = [c for c in r if e[c.id].motivo != C.SIN_VERSION]
    return r


def incompatibles(app, publicados):
    """Los de las categorías que te interesan con una versión nueva que pide un juego más nuevo que el tuyo."""
    e = C.estados(publicados)
    return [c for cid, c in publicados.items() if e[cid].motivo == C.INCOMPATIBLE and interesa(app, c)]


def lista(app, publicados, antes=None):
    """Los componentes que hay que instalar o actualizar, por categorías: idiomas, voces, documentación, sonidos y mods. Cada
    categoría abre los suyos, con un Instalar todo solo de esa categoría. None, sin abrir nada, si no hay ninguno.
    `antes`: una frase que se dice delante del título, al abrir (lo que se acaba de instalar)."""
    todos = [c for c, _ in C.novedades(publicados)]
    if not todos:
        return None

    def ops():
        nuevos = pendientes(app, publicados)
        seguros = pendientes(app, publicados, solo_seguros=True)
        lista_ = []
        if len(seguros) > 1:
            lista_.append(Opcion(tr("Instalar todo lo que te interesa: {n} componentes, {tamano}").format(n=len(seguros), tamano=tamano_txt(sum(c.tamano for c in seguros))),
                                 lambda: instalar(app, seguros, publicados),
                                 ayuda=tr("Descarga e instala, uno tras otro, todos los componentes de las categorías que te interesan.")))
        for tipo in sorted({c.tipo for c in nuevos}, key=_orden):
            suyos = [c for c in nuevos if c.tipo == tipo]
            lista_.append(Opcion(tr("{tipo}: {n} para instalar o actualizar, {tamano}").format(tipo=suyos[0].tipo_txt, n=len(suyos), tamano=tamano_txt(sum(c.tamano for c in suyos))),
                                 lambda t=tipo: categoria(app, publicados, t),
                                 ayuda=(que_trae(tipo) + " " + tr("Intro abre los componentes de esta categoría: puedes instalar solo esos, todos o uno a uno.")).strip()))
        malos = incompatibles(app, publicados)
        if malos:
            lista_.append(Opcion(tr("No compatibles con esta versión del juego: {n}").format(n=len(malos)), lambda: historial(app, publicados),
                                 ayuda=tr("Tienen una versión nueva que pide un juego más nuevo que el tuyo, así que no se ofrecen para instalar: "
                                          "actualiza antes el juego. Intro abre las novedades de los componentes, donde se dice qué versión pide cada uno.")))
        ocultos = len(todos) - len(nuevos)
        if ocultos:
            lista_.append(Opcion(tr("En las categorías que no te interesan hay {n} más").format(n=ocultos),
                                 ayuda=tr("No se muestran ni te avisan al arrancar. Cámbialo en Categorías que te interesan, aquí debajo.")))
        lista_.append(Opcion(tr("Componentes instalados: ver y borrar"), lambda: instalados_menu(app, publicados),
                             ayuda=tr("Los componentes que instalaste aparte, con su versión. Intro sobre uno lo borra y vuelve lo de serie, si había. Lo que viene con el juego no se borra.")))
        lista_.append(Opcion(tr("Novedades de los componentes"), lambda: historial(app, publicados),
                             ayuda=tr("Qué ha traído cada versión de cada componente, lo tengas o no: Intro abre uno y lees sus versiones, de la más nueva a la más antigua.")))
        lista_.append(Opcion(lambda: tr("Categorías que te interesan: ") + categorias_txt(app), lambda: elegir_categorias(app, al_cambiar=lambda: m.refrescar(False)),
                             ayuda=tr("Marca qué clase de componentes quieres ver: si no quieres mods, quítalos; si solo quieres idiomas, deja solo los idiomas. "
                                   "Lo que no te interesa no sale aquí ni te avisa al arrancar el juego.")))
        lista_.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista_
    n = len(pendientes(app, publicados))
    titulo = tr("Componentes para instalar o actualizar: {n}").format(n=n)
    m = Menu(app, titulo, ops, intro=tr("Por categorías. Intro abre una y ves solo sus componentes. F1 dice qué hace cada opción"))
    m.es_componentes = True
    m.antes = antes
    app.abrir(m)
    return m


def categoria(app, publicados, tipo):
    """Los componentes de una sola categoría: así se pueden poner al día solo los idiomas, solo los packs..."""
    suyos = sorted((c for c in pendientes(app, publicados) if c.tipo == tipo), key=lambda c: c.nombre)
    if not suyos:
        return
    e = C.estados({c.id: c for c in suyos})
    seguros = [c for c in suyos if e[c.id].motivo != C.SIN_VERSION]
    ops = []
    if len(seguros) > 1:
        ops.append(Opcion(tr("Instalar todo en {tipo}: {n} componentes, {tamano}").format(tipo=suyos[0].tipo_txt, n=len(seguros), tamano=tamano_txt(sum(c.tamano for c in seguros))),
                          lambda: instalar(app, seguros, publicados),
                          ayuda=tr("Descarga e instala, uno tras otro, todos los de esta categoría, y nada más.")))
    for c in suyos:
        ops.append(Opcion(_linea(c, e[c.id]), lambda c=c: instalar(app, [c], publicados), ayuda=ayuda_de(c, e[c.id].instalada or 0, e[c.id])))
    ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
    m = Menu(app, tr("{tipo} para instalar o actualizar: {n}").format(tipo=suyos[0].tipo_txt, n=len(suyos)), ops,
             intro=tr("Intro instala o actualiza el componente elegido. F1 dice qué trae"))
    m.es_componentes = True
    app.abrir(m)
    return m


def ayuda_de(c, tienes=0, e=None):
    """Lo que dice F1 sobre un componente para instalar: qué es, qué versión tienes, cuál hay, qué juego pide y por qué
    sale, y qué traen las versiones que aún no tienes."""
    partes = [c.descripcion or tr("Intro lo instala o lo actualiza.")]
    if e is not None:
        partes.append(detalle_txt(c, e))
    nuevas = C.novedades_txt(c, tienes)
    if nuevas:
        partes.append(tr("Novedades: {t}").format(t=nuevas))
    return " ".join(partes)


def _estado_txt(c, e):
    v = e.instalada
    if e.motivo == C.INCOMPATIBLE:
        if e.origen == C.NO_ESTA:
            return tr("no lo tienes, y no es compatible con esta versión del juego: pide el juego {requiere}").format(requiere=c.requiere)
        if v is None:
            return tr("tienes una copia de versión desconocida, y esta no es compatible con esta versión del juego: pide el juego {requiere}").format(requiere=c.requiere)
        return tr("tienes la versión {v}, y la nueva no es compatible con esta versión del juego: pide el juego {requiere}").format(v=v, requiere=c.requiere)
    if e.motivo == C.NUEVO:
        return tr("no lo tienes")
    if e.motivo == C.SIN_VERSION:
        return tr("tienes una copia de versión desconocida")
    if e.motivo == C.AL_DIA:
        return tr("lo tienes al día")
    if e.motivo == C.MAS_NUEVA:
        return tr("tu copia es más nueva: tienes la versión {v}").format(v=v)
    return tr("tienes la versión {v}").format(v=v)


def historial(app, publicados):
    """Todos los componentes publicados, los tengas o no, por categorías y por nombre. Intro abre las versiones de uno."""
    e = C.estados(publicados)
    todos = sorted(publicados.values(), key=lambda c: (_orden(c.tipo), c.nombre.lower()))
    if not todos:
        app.decir(tr("No hay componentes publicados."), True)
        return None
    ops = []
    for c in todos:
        ultima = C.version_txt(c.novedades[0]) if c.novedades else tr("Este componente no trae notas de sus versiones.")
        ops.append(Opcion(tr("{tipo}: {nombre}, versión {version}, {estado}").format(tipo=c.tipo_txt, nombre=c.nombre, version=c.version, estado=_estado_txt(c, e[c.id])),
                          lambda c=c: versiones(app, c), ayuda=" ".join((detalle_txt(c, e[c.id]), ultima, tr("Intro abre todas sus versiones.")))))
    ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
    m = Menu(app, tr("Novedades de los componentes: {n}").format(n=len(todos)), ops,
             intro=tr("Intro abre las versiones del componente elegido. F1 dice lo que trae la última"))
    app.abrir(m)
    return m


def versiones(app, c):
    """Las versiones de un componente, de la más nueva a la más antigua, cada una con lo que trajo."""
    if not c.novedades:
        app.decir(tr("{nombre} no trae notas de sus versiones.").format(nombre=c.nombre), True)
        return None
    ops = [Opcion(C.version_txt(n), lambda n=n: app.decir(C.version_txt(n), True), ayuda=tr("Lo que trajo esta versión del componente. Intro lo repite.")) for n in c.novedades]
    ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
    m = Menu(app, tr("{nombre}: novedades de cada versión").format(nombre=c.nombre), ops, intro=tr("De la más nueva a la más antigua"))
    app.abrir(m)
    return m


def buscar_novedades(app):
    """Opciones, Actualizaciones, Novedades de los componentes: busca los publicados y abre su historial."""
    cfg = app.cfg

    def trabajo(tarea):
        return C.consultar(cfg["act_fuente"], cfg["act_url"], abrir=_abrir(app), claves=getattr(app, "act_claves", None), repositorio_configurado=cfg.get("act_repositorio", ""))

    def fin(publicados, error):
        if error is not None:
            app.son("error")
            app.decir(str(error) if isinstance(error, C.A.ErrorActualizacion) else tr("No se pudo consultar la lista de componentes."), True)
            return
        historial(app, publicados or {})
    app.abrir(Tarea(app, tr("Buscando componentes en {v}").format(v=TEXTO_FUENTE[cfg["act_fuente"]]), trabajo, fin))


def categorias_txt(app):
    fuera = app.cfg["comp_sin_interes"] or []
    dentro = [C.NOMBRE_TIPO[t] for t in ORDEN[:5] if t not in fuera]
    if len(dentro) == 5:
        return tr("todas")
    return ", ".join(tr(x) for x in dentro) if dentro else tr("ninguna")


def elegir_categorias(app, al_cambiar=None):
    """Sí o no por cada categoría de componentes. Se guarda al momento."""
    def cambiar(tipo):
        def f():
            fuera = list(app.cfg["comp_sin_interes"] or [])
            if tipo in fuera:
                fuera.remove(tipo)
            else:
                fuera.append(tipo)
            app.cfg["comp_sin_interes"] = fuera
            app.cfg.guardar()
            m.refrescar(False)
            app.decir((tr("{tipo}: sí") if tipo not in fuera else tr("{tipo}: no")).format(tipo=tr(C.NOMBRE_TIPO[tipo])), True)
            if al_cambiar:
                al_cambiar()
        return f

    def ops():
        fuera = app.cfg["comp_sin_interes"] or []
        return [Opcion(lambda t=t: (tr("{tipo}: sí") if t not in fuera else tr("{tipo}: no")).format(tipo=tr(C.NOMBRE_TIPO[t])), cambiar(t),
                       ayuda=(que_trae(t) + " " + tr("Intro cambia entre sí y no. Con no, esta clase de componentes no sale en la lista ni te avisa al arrancar.")).strip())
                for t in ORDEN[:5]] + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
    m = Menu(app, tr("Categorías de componentes que te interesan"), ops, intro=tr("Intro cambia entre sí y no"))
    app.abrir(m)
    return m


def instalar(app, cuales, publicados=None):
    """Instala uno o varios componentes, uno tras otro, con su progreso. Al terminar dice qué ha quedado y si hay que reiniciar."""
    estado = {"hechos": [], "reiniciar": False}
    while publicados is not None and app.pila and getattr(app.pila[-1], "es_componentes", False):
        app.cerrar(app.pila[-1])          # la lista (y la categoría) se rehacen al terminar, con lo que quede: no se vuelve a leer la de antes

    def trabajo(tarea):
        for i, c in enumerate(cuales, 1):
            if tarea.cancelada:
                break

            def progreso(hecho, total, c=c, i=i):
                tarea.estado = (tr("{i} de {n}, {nombre}: ").format(i=i, n=len(cuales), nombre=c.nombre) if len(cuales) > 1 else "") + texto_progreso(hecho, total)
            frase = C.instalar(c, progreso=progreso, cancelado=lambda: tarea.cancelada, abrir=_abrir(app))
            registro.info("componentes", "Componente instalado", id=c.id, version=c.version)
            estado["hechos"].append(frase)
            estado["reiniciar"] = estado["reiniciar"] or C.reinicio_necesario(c)
            if c.tipo == "sonidos" and hasattr(app, "recargar_sonidos"):
                estado["sonidos"] = True
        return estado

    def fin(r, error):
        hechos = estado["hechos"]
        if estado.get("sonidos"):
            try:
                app.recargar_sonidos()
            except Exception:
                registro.excepcion("componentes", "No se pudieron recargar los sonidos tras instalar un pack")
        if error is not None:
            app.son("error")
            motivo = str(error) if isinstance(error, C.A.ErrorActualizacion) else tr("No se pudo instalar el componente.")
            app.decir(" ".join(hechos + [motivo]), True)
            return
        app.son("guardado")
        fin_txt = tr(" Se nota la próxima vez que abras el juego.") if estado["reiniciar"] else ""
        texto = " ".join(hechos) + fin_txt if hechos else tr("No se ha instalado nada.")
        if publicados is not None and lista(app, publicados, antes=texto) is not None:      # quedan más: la lista, con lo que queda
            return
        if publicados is not None:
            texto += " " + tr("Ya tienes todos los componentes al día.")
        app.decir(texto, True)
    from . import plataforma
    if plataforma.en_android():
        app.decir(tr("Descarga de {tamano}. Si estás con datos móviles, puede gastar tu tarifa; con Wi-Fi no.").format(
            tamano=tamano_txt(sum(c.tamano for c in cuales))))
    nombre = cuales[0].nombre if len(cuales) == 1 else tr("{n} componentes").format(n=len(cuales))
    app.abrir(Tarea(app, tr("Instalando {nombre}").format(nombre=nombre), trabajo, fin))


def mirar_al_arrancar(app):
    """En el hilo de la comprobación del arranque: apunta cuántos componentes nuevos hay, para avisar luego."""
    try:
        app.comp_publicados = C.consultar(app.cfg["act_fuente"], app.cfg["act_url"],
                                         abrir=_abrir(app), claves=getattr(app, "act_claves", None), repositorio_configurado=app.cfg.get("act_repositorio", ""))
        app.comp_aviso = len(pendientes(app, app.comp_publicados, solo_seguros=True))      # solo de las categorías que te interesan
        registro.info("componentes", "Comprobación al arrancar", nuevos=app.comp_aviso)
    except Exception as e:
        registro.info("componentes", "Comprobación de componentes al arrancar sin resultado", motivo=f"{type(e).__name__}: {e}")
        app.comp_aviso = 0


def paso(app):
    """El aviso de componentes nuevos (o su instalación sola), en el menú principal, cuando no hay otra cosa que decir.
    Nunca con una partida cargada: en ella cualquier menú pausa el mundo (una tienda, el móvil, una charla), la música y
    la radio pueden tener abiertos sus archivos, y lo instalado no se nota hasta volver a cargar. Espera al menú principal."""
    n = getattr(app, "comp_aviso", 0)
    if (not n or app.partida is not None or len(app.pila) != 1 or getattr(app, "act_aviso", None) is not None
            or getattr(app, "act_comprobando", False) or getattr(app, "enlace", None) is not None
            or any(isinstance(t, Tarea) for t in app.pila) or getattr(app, "tareas_fondo", [])):
        return
    app.comp_aviso = 0
    app.son("evento")
    publicados = getattr(app, "comp_publicados", None)
    cuales = pendientes(app, publicados, solo_seguros=True) if publicados else []
    if app.cfg["comp_instalar_solo"] and cuales:                 # se instalan solos, pero solo de las categorías que te interesan
        registro.info("componentes", "Instalación sola al arrancar", n=len(cuales))
        app.decir(tr("Hay componentes nuevos: {n}. Se instalan solos, como pediste en Opciones, Actualizaciones. Escape lo cancela.").format(n=len(cuales)))
        instalar(app, cuales)
        return
    app.decir(tr("Hay componentes nuevos: {n}. Puede ser un idioma, unas voces o un pack de sonidos. Están en Opciones, Actualizaciones, Componentes.").format(n=n))


def instalados_menu(app, publicados=None):
    """Lo instalado aparte, para borrarlo uno a uno. Sin conexión también sirve."""
    propios = C.instalados(solo_propios=True, comprobar=False)
    if not propios:
        app.decir(tr("No tienes ningún componente instalado aparte."), True)
        return
    def borrar(cid):
        try:
            app.decir(C.desinstalar(cid), True)
            app.son("guardado")
        except C.A.ErrorActualizacion as e:
            app.son("error")
            app.decir(str(e), True)
        app.cerrar(m)
    ops = []
    for cid in sorted(propios):
        c = (publicados or {}).get(cid)
        nombre = c.nombre if c else cid
        ops.append(Opcion(tr("{nombre}, versión {v}: borrar").format(nombre=nombre, v=propios[cid]),
                          lambda cid=cid: borrar(cid),
                          ayuda=tr("Intro borra este componente del teléfono y libera su espacio. El juego sigue funcionando con lo de serie.")))
    ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
    m = Menu(app, tr("Componentes instalados aparte: {n}").format(n=len(propios)), ops,
             intro=tr("Intro sobre uno lo borra. F1 dice qué hace cada opción"))
    app.abrir(m)
