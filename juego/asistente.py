"""El asistente del primer arranque y tus opciones (versión 1.8.3).

- El asistente de configuración sale solo la primera vez que se abre el juego (nunca a quien ya jugaba: si ya hay
  opciones guardadas o partidas, se da por visto) y se vuelve a abrir desde Opciones, al principio. Son unos pocos pasos
  hablados: la voz, la prueba de auriculares (un sonido por la izquierda, la derecha, delante y detrás, con el motor de
  sonido que tengas, y el sonido mono o el motor envolvente si hace falta), el volumen general y un perfil de ayudas de
  accesibilidad.py («Todas las ayudas», «Equilibrado» o «Sin red»). Escape, en cualquier paso, sale del asistente.
- «Lo que has cambiado»: las opciones que no están como vienen de serie, con su valor de serie y el tuyo, para devolver una
  a la de serie. Las opciones se recorren sin abrirlas: menus_juego.opciones(app, construir=True).
- «Opciones nuevas de esta versión»: las que no había en la versión que jugabas antes (opciones_serie.py), cada una para
  cambiarla allí mismo; las que están en un menú propio (Actualizaciones, Mando...) abren ese menú.
- Exportar e importar tus opciones a un archivo JSON en data/mis_opciones, para pasarlas a otro equipo o compartirlas. No
  van ni tu idioma, ni tus servidores, ni tu nombre en la red, ni nada tuyo que no sea una preferencia.
"""
from .i18n import tr
import datetime
import json
import os

from . import accesibilidad, opciones_serie, rutas, opciones_voz_android
from .config import PRIVADAS      # lo que no es una preferencia: no sale en «Lo que has cambiado», ni se exporta ni se importa
from .menus import Menu, Opcion
from .plataforma import en_android
from . import registro

PASOS = 5
CARPETA = "mis_opciones"


# ====================================================================== el primer arranque
def jugaba_antes(app):
    """¿Ya había opciones guardadas o alguna partida? Entonces el asistente no molesta."""
    base = os.path.splitext(app.cfg.archivo)[0]
    if any(os.path.exists(base + e) for e in (".json", rutas.EXT_CONFIG)):
        return True
    try:
        from .menus_juego import mas_reciente
        return mas_reciente() is not None
    except Exception:
        return False


def debe_mostrarse(app):
    if getattr(app, "pruebas", False) or app.cfg["asistente_visto"]:
        return False
    if jugaba_antes(app):
        app.cfg["asistente_visto"] = True
        app.cfg.guardar()
        return False
    return True


def al_empezar(app):
    """Al abrir el menú principal por primera vez en esta sesión: el asistente, si toca, o el informe de un fallo."""
    if getattr(app, "_primer_menu_hecho", False):
        return
    app._primer_menu_hecho = True
    if debe_mostrarse(app):
        abrir(app, primera=True)
        return
    from . import informe_fallo
    informe_fallo.ofrecer_tras_fallo(app)


# ====================================================================== el asistente
class MenuPaso(Menu):
    """Un paso del asistente: Escape sale del asistente entero (se puede volver desde Opciones)."""

    def __init__(self, asistente, titulo, opciones, intro=None):
        self.asistente = asistente
        super().__init__(asistente.app, titulo, opciones, intro=intro)

    def _volver(self):
        self.asistente.salir()

    def tecla(self, ev):
        import pygame
        if ev.key == pygame.K_ESCAPE:
            self.app.son("menu_atras")
            self.asistente.salir()
            return
        super().tecla(ev)


class MenuAuriculares(MenuPaso):
    """La prueba de auriculares: suena un tono desde un lado, con el oyente quieto en el centro mirando al norte."""

    def __init__(self, asistente, titulo, opciones, intro=None):
        self.cola = []
        self.oyente = None
        super().__init__(asistente, titulo, opciones, intro=intro)

    def tocar(self, lado, decir=False):
        mez = self.app.mez
        if self.oyente is None:
            self.oyente = getattr(mez, "oyente", (0.0, 0.0, 0.0))
        mez.oyente = (0.0, 0.0, 0.0)
        d = accesibilidad.AJ("auriculares_metros")
        xy = {"izquierda": (-d, 0.0), "derecha": (d, 0.0), "delante": (0.0, d), "detras": (0.0, -d)}[lado]
        if decir:
            self.app.decir(NOMBRES_LADO[lado], True)
        self.app.mez.sonar("tono_auriculares", xy=xy, ref=d, maxd=max(30.0, d * 6), cat="interfaz", vol=0.9)

    def todos(self):
        pausa = accesibilidad.AJ("auriculares_pausa")
        self.cola = [[0.1 + pausa * k, lado] for k, lado in enumerate(("izquierda", "derecha", "delante", "detras"))]

    def actualizar(self, dt):
        for e in list(self.cola):
            e[0] -= dt
            if e[0] <= 0:
                self.cola.remove(e)
                self.tocar(e[1], decir=True)

    def cerrado(self):
        self.cola = []
        if self.oyente is not None:
            self.app.mez.oyente = self.oyente
            self.oyente = None
        super().cerrado()


NOMBRES_LADO = {"izquierda": tr("Izquierda"), "derecha": tr("Derecha"), "delante": tr("Delante"), "detras": tr("Detrás")}


class Asistente:
    def __init__(self, app, primera=False):
        self.app, self.cfg, self.primera = app, app.cfg, primera
        self.abiertos = []

    def _titulo(self, n, que):
        return tr("Asistente de configuración, paso {n} de {t}: {que}").format(n=n, t=PASOS, que=que)

    def _abrir(self, menu):
        self._cerrar_pasos()
        self.abiertos.append(menu)
        self.app.abrir(menu)

    def _cerrar_pasos(self):
        for m in self.abiertos:
            if m in self.app.pila:
                self.app.cerrar(m)
        self.abiertos = []

    def _seguir(self, siguiente):
        return Opcion(tr("Siguiente paso"), siguiente, ayuda=tr("Pasa al paso siguiente. Lo que has cambiado aquí ya está guardado."))

    def _salir_op(self):
        return Opcion(tr("Salir del asistente"), self.salir, ayuda=tr("Deja el asistente aquí. Lo que ya has cambiado se queda. Se vuelve a abrir desde Opciones, al principio."))

    def salir(self):
        self._cerrar_pasos()
        self.cfg.guardar()
        self.app.decir(tr("Asistente cerrado. Todo se cambia cuando quieras en Opciones, y el asistente está al principio de Opciones."), True)

    def empezar(self):
        self.cfg["asistente_visto"] = True                   # sale una sola vez: luego, desde Opciones
        self.cfg.guardar()
        self.paso_bienvenida()

    # ------------------------------------------------------------------ 1: bienvenida
    def paso_bienvenida(self):
        intro = (tr("Unos pocos pasos para dejar el juego a tu gusto: la voz, una prueba de auriculares, el volumen y cuántas ayudas quieres. "
                    "Todo se puede cambiar después en Opciones. Escape, en cualquier paso, sale del asistente.")
                 if self.primera else tr("Escape, en cualquier paso, sale del asistente."))
        ops = [Opcion(tr("Empezar"), self.paso_voz, ayuda=tr("Empieza por la voz.")),
               Opcion(tr("Saltar el asistente") if self.primera else tr("Salir del asistente"), self.salir,
                      ayuda=tr("No cambia nada. El asistente no vuelve a salir solo: lo tienes en Opciones, al principio."))]
        self._abrir(MenuPaso(self, self._titulo(1, tr("bienvenida")), ops, intro=intro))

    # ------------------------------------------------------------------ 2: la voz
    def paso_voz(self):
        cfg, app = self.cfg, self.app
        if en_android():
            self._paso_voz_android()
            return

        def sapi(d):
            cfg["voz_sapi"] = not cfg["voz_sapi"]
            app.voz.cambiar(cfg["voz_sapi"])

        def vel(d):
            cfg["voz_velocidad"] = max(-10, min(10, cfg["voz_velocidad"] + d))
            app.aplicar_volumenes()
            app.decir(str(cfg["voz_velocidad"]), True)

        def detalle(d):
            ops = ["poco", "normal", "mucho"]
            actual = cfg["detalle_voz"] if cfg["detalle_voz"] in ops else "normal"
            cfg["detalle_voz"] = ops[(ops.index(actual) + d) % len(ops)]
        nombres = {"poco": tr("poco, sin recordar las teclas"), "normal": tr("normal"), "mucho": tr("mucho, con la explicación de cada opción")}

        def ops():
            lista = [Opcion(lambda: tr("Usar la voz de Windows en lugar del lector de pantalla") + ": " + (tr("sí") if cfg["voz_sapi"] else tr("no")), ajuste=sapi,
                            ayuda=tr("Con no, habla tu lector de pantalla, y si no tienes ninguno abierto, la voz de Windows. Con sí, siempre la voz de Windows. Se cambia con las flechas izquierda y derecha.")),
                     Opcion(lambda: tr("Cuánto explica el juego al hablar") + ": " + nombres.get(cfg["detalle_voz"], nombres["normal"]), ajuste=detalle,
                            ayuda=tr("Con mucho, en los menús se lee además la explicación de cada opción. Con poco, se quitan las frases que solo recuerdan qué tecla pulsar."))]
            if cfg["voz_sapi"]:
                lista.insert(1, Opcion(lambda: tr("Velocidad de la voz de Windows") + ": " + str(cfg["voz_velocidad"]), ajuste=vel,
                                       ayuda=tr("De menos diez a diez, con las flechas izquierda y derecha.")))
            return lista + [self._seguir(self.paso_auriculares), self._salir_op()]
        self._abrir(MenuPaso(self, self._titulo(2, tr("la voz")), ops, intro=tr("Cambia cada opción con las flechas izquierda y derecha")))

    def _paso_voz_android(self):
        """Voz del teléfono en el asistente, sin ofrecer SAPI ni canales Windows."""
        cfg, app = self.cfg, self.app

        def vel(d):
            cfg["voz_velocidad"] = max(-10, min(10, cfg["voz_velocidad"] + d))
            app.aplicar_volumenes()
            app.decir(str(cfg["voz_velocidad"]), True)

        def detalle(d):
            ops = ["poco", "normal", "mucho"]
            actual = cfg["detalle_voz"] if cfg["detalle_voz"] in ops else "normal"
            cfg["detalle_voz"] = ops[(ops.index(actual) + d) % len(ops)]

        def ops():
            return opciones_voz_android.entradas_asistente(app, vel, detalle) + [
                self._seguir(self.paso_auriculares), self._salir_op(),
            ]

        self._abrir(MenuPaso(self, self._titulo(2, tr("la voz")), ops, intro=tr("Cambia cada opción con las flechas izquierda y derecha")))

    # ------------------------------------------------------------------ 3: los auriculares
    def paso_auriculares(self):
        cfg, app = self.cfg, self.app
        motor = {"clasico": tr("clásico"), "envolvente": tr("envolvente, binaural")}

        def tocar(lado):
            return lambda: m.tocar(lado)

        def mono(d=1):
            cfg["sonido_mono"] = not cfg["sonido_mono"]
            app.aplicar_volumenes()                           # con el motor clásico, al momento; el envolvente pasa al clásico al volver a abrir

        def cambiar_motor(d=1):
            cfg["motor_sonido"] = "envolvente" if cfg["motor_sonido"] == "clasico" else "clasico"
            cfg.guardar()

        def bien():
            app.son("menu_ok")
            self.paso_volumen()

        def al_reves():
            app.decir(tr("Si la izquierda suena a la derecha, tienes los auriculares al revés: la L va en el oído izquierdo y la R en el derecho. "
                         "Dales la vuelta y prueba otra vez. En el juego, lo de tu izquierda suena por la izquierda."), True)

        def un_oido():
            if not cfg["sonido_mono"]:
                mono()
            app.decir(tr("Puesto el sonido mono: los dos oídos oyen lo mismo. Se pierde de qué lado viene cada cosa, pero no te pierdes nada. "
                         "Si es que un auricular no suena, revisa el cable o la conexión. Se quita en Opciones, Sonido y música."), True)

        def delante_detras():
            if cfg["motor_sonido"] == "clasico":
                app.decir(tr("Con el motor clásico, lo de detrás suena algo más apagado que lo de delante, y cuesta distinguirlos con unos auriculares normales. "
                             "El motor envolvente, binaural, los separa mejor. Puedes ponerlo aquí mismo, en Motor de sonido: se aplica al volver a abrir el juego."), True)
            else:
                app.decir(tr("Con el motor envolvente, delante y detrás se distinguen por cómo cambia el timbre. Al principio cuesta: prueba los cuatro seguidos unas cuantas veces. "
                             "Jugando, la tecla K hace sonar un tono desde el norte para orientarte."), True)

        def motor_txt():
            ahora = getattr(app.mez, "envolvente", False)
            t = tr("Motor de sonido") + ": " + motor[cfg["motor_sonido"]]
            if (cfg["motor_sonido"] == "envolvente") != bool(ahora):
                t += tr(". Se aplica al volver a abrir el juego")
            return t

        def ops():
            return [
                Opcion(tr("Sonar por la izquierda"), tocar("izquierda"), callado=True, ayuda=tr("Un tono a tu izquierda.")),
                Opcion(tr("Sonar por la derecha"), tocar("derecha"), callado=True, ayuda=tr("Un tono a tu derecha.")),
                Opcion(tr("Sonar delante"), tocar("delante"), callado=True, ayuda=tr("Un tono delante de ti.")),
                Opcion(tr("Sonar detrás"), tocar("detras"), callado=True, ayuda=tr("Un tono detrás de ti: algo más apagado.")),
                Opcion(tr("Los cuatro seguidos"), lambda: m.todos(), callado=True, ayuda=tr("Izquierda, derecha, delante y detrás, diciendo cada uno.")),
                Opcion(tr("Lo oigo todo bien: siguiente paso"), bien, ayuda=tr("Pasa al volumen.")),
                Opcion(tr("La izquierda y la derecha salen al revés"), al_reves, ayuda=tr("Te dice cómo arreglarlo.")),
                Opcion(tr("Solo lo oigo por un oído"), un_oido, ayuda=tr("Pone el sonido mono, para no perderte nada.")),
                Opcion(tr("Delante y detrás suenan igual"), delante_detras, ayuda=tr("Te explica la diferencia y te ofrece el motor envolvente.")),
                Opcion(lambda: tr("Sonido mono, los dos oídos oyen lo mismo") + ": " + (tr("sí") if cfg["sonido_mono"] else tr("no")), ajuste=mono,
                       ayuda=tr("Con sí, todo suena igual por los dos lados. Solo si oyes por un oído o con un solo auricular.")),
                Opcion(motor_txt, ajuste=cambiar_motor,
                       ayuda=tr("Clásico: suena en cualquier equipo. Envolvente: binaural, delante y detrás se distinguen mejor con auriculares, y cada sitio tiene su eco. Se aplica al volver a abrir el juego.")),
                self._salir_op(),
            ]
        intro = tr("Ponte los auriculares. Con el motor de sonido {m}. Pulsa Intro en cada opción para oír de dónde viene el sonido.").format(
            m=motor["envolvente" if getattr(app.mez, "envolvente", False) else "clasico"])
        m = MenuAuriculares(self, self._titulo(3, tr("prueba de auriculares")), ops, intro=intro)
        self._abrir(m)

    # ------------------------------------------------------------------ 4: el volumen
    def paso_volumen(self):
        cfg, app = self.cfg, self.app

        def aj(clave, muestra):
            def f(d):
                cfg[clave] = round(max(0.0, min(1.0, cfg[clave] + 0.1 * d)), 1)
                app.aplicar_volumenes()
                app.mez.sonar(muestra, cat="interfaz")
            return f

        def ops():
            return [Opcion(lambda: tr("Volumen general: {n} por ciento").format(n=int(cfg["vol_maestro"] * 100)), ajuste=aj("vol_maestro", "menu_ok"),
                           ayuda=tr("El de todo el juego. Las flechas izquierda y derecha lo bajan y lo suben; suena una muestra.")),
                    Opcion(lambda: tr("Volumen de las señales de orientación: {n} por ciento").format(n=int(cfg["vol_senales"] * 100)), ajuste=aj("vol_senales", "baliza"),
                           ayuda=tr("La baliza del GPS, el radar, los tonos de puntería y los sonidos de los lugares.")),
                    self._seguir(self.paso_perfil), self._salir_op()]
        self._abrir(MenuPaso(self, self._titulo(4, tr("el volumen")), ops, intro=tr("Cambia cada volumen con las flechas izquierda y derecha")))

    # ------------------------------------------------------------------ 5: el perfil de ayudas
    def paso_perfil(self):
        ops = [Opcion(pf["nombre"], self._poner(pf), ayuda=str(pf.get("descripcion", ""))) for pf in accesibilidad.PERFILES]
        ops += [Opcion(tr("Dejar las ayudas como están"), self.fin, ayuda=tr("No toca ninguna opción de ayudas.")), self._salir_op()]
        self._abrir(MenuPaso(self, self._titulo(5, tr("las ayudas")), ops,
                             intro=tr("Elige cuántas ayudas quieres para empezar. F1 dice qué pone cada perfil. Luego todo se retoca a mano en Opciones")))

    def _poner(self, pf):
        def f():
            n = accesibilidad.aplicar_perfil(self.cfg, pf)
            self.app.aplicar_volumenes()
            self.cfg.guardar()
            self.fin(tr("Perfil {nombre} puesto: {n} opciones cambiadas.").format(nombre=pf["nombre"], n=n))
        return f

    def fin(self, antes=""):
        self._cerrar_pasos()
        self.cfg.guardar()
        self.app.son("guardado")
        self.app.decir((antes + " " if antes else "") + tr("Listo. Todo se retoca cuando quieras en Opciones, y el asistente se vuelve a abrir desde Opciones, al principio. "
                                                            "Jugando, Control F1 te deja aprender las teclas: cada una dice lo que hace sin hacerlo."), True)


def abrir(app, primera=False):
    a = Asistente(app, primera)
    a.empezar()
    return a


# ====================================================================== los perfiles, desde Opciones
def menu_perfiles(app):
    cfg = app.cfg

    def poner(pf):
        def f():
            def si():
                n = accesibilidad.aplicar_perfil(cfg, pf)
                app.aplicar_volumenes()
                cfg.guardar()
                app.cerrar(c)
                app.cerrar(m)
                app.son("guardado")
                app.decir(tr("Perfil {nombre} puesto: {n} opciones cambiadas. Lo demás sigue como estaba, y todo se retoca a mano.").format(nombre=pf["nombre"], n=n), True)
            c = Menu(app, tr("¿Poner el perfil {nombre}?").format(nombre=pf["nombre"]),
                     [Opcion(tr("No, dejarlo como está"), lambda: app.cerrar(c)),
                      Opcion(tr("Sí, ponerlo"), si, ayuda=str(pf.get("descripcion", "")))])
            app.abrir(c)
        return f

    def ops():
        actual = accesibilidad.perfil_actual(cfg)
        return [Opcion(pf["nombre"] + (tr(", el que tienes ahora") if pf is actual else ""), poner(pf), ayuda=str(pf.get("descripcion", "")))
                for pf in accesibilidad.PERFILES]
    m = Menu(app, tr("Aplicar un perfil de ayudas"), ops, intro=tr("F1 dice qué pone cada uno. Intro lo pone, después de preguntarte"))
    app.abrir(m)


# ====================================================================== lo que has cambiado
NOMBRES_SUELTOS = {
    "teclas": tr("Teclas cambiadas"), "vol_sonidos": tr("Volumen de cada sonido"), "piloto_estilo": tr("Cómo conduce el piloto del GPS"),
    "voces_idioma": tr("Idioma de las voces grabadas"), "pack_sonidos": tr("Pack de sonidos"), "adultos": tr("Contenido para mayores de 18 años"),
    "sucesos_apagados": tr("Sucesos callejeros que no salen"), "ia_activa": tr("Modo IA al hablar con la gente"), "ia_acciones": tr("Acciones del modo IA"), "ia_local_arranque": tr("El modelo local al abrir el juego"),
    "mando_vibracion": tr("Vibración del mando"), "mando_textos": tr("Decir los botones del mando"), "mando_nombres": tr("Nombres de los botones del mando"), "vibracion_fuerza": tr("Fuerza de la vibración del mando"),
    "teclas_menus": tr("Las teclas cambiadas valen también en los menús"), "act_auto": tr("Buscar una versión nueva al arrancar"),
    "comp_auto": tr("Buscar componentes nuevos al arrancar"), "act_fuente": tr("De dónde se actualiza"), "act_instalar_solo": tr("Instalar las versiones nuevas sin preguntar"), "act_musica_radio": tr("Al actualizar, la música y la radio"),
    "comp_instalar_solo": tr("Instalar los componentes nuevos sin preguntar"), "informe_tras_fallo": tr("Tras un cierre inesperado, ofrecer el informe del fallo"),
    "entrada_compatible": tr("Modo compatible del teclado y el mando"),
    "red_upnp": tr("Abrir el puerto del router al abrir tu partida"), "radio_pausa": tr("La canción de la radio se queda en pausa"),
    "motor_sonido": tr("Motor de sonido"), "sonido_marchas": tr("Cómo suena el motor al acelerar"), "sonido_holgado": tr("Búfer de sonido más grande"),
    "horarios": tr("Horarios"), "act_al_reabrir": tr("Al reabrirse tras actualizar, el juego"),
}
# Las de «Lo que juegas en línea, a tu medida» abren su propio menú: el recorrido de Opciones no las ve (issue 154).
from . import contenido as _contenido
NOMBRES_SUELTOS.update({"en_linea_" + c: tr("Lo que juegas en línea, a tu medida") + ": " + _contenido.nombre_cap(c) for c in _contenido.CAPACIDADES})
# Cómo se dicen los valores de esas opciones sueltas que no son sí o no.
VALORES = {"clasico": tr("clásico"), "envolvente": tr("envolvente"), "marchas": tr("con marchas"), "sin_golpe": tr("con marchas, sin golpe"),
           "continuo": tr("automático suave"), "apagado": tr("apagado"), "gente": tr("solo de la gente"), "todo": tr("la gente y los locales"),
           "servidor": tr("el servidor del juego"), "github": tr("GitHub"), "ambas": tr("los dos"), "personalizada": tr("una dirección tuya"),
           "normal": tr("normal"), "prisa": tr("con prisa"), "mucha_prisa": tr("con mucha prisa"), "temerario": tr("temerario"), "auto": tr("automático"), "si": tr("sí"),
           "nueva": tr("las de la versión nueva"), "mias": tr("las mías, sin tocarlas"), "avisar": tr("solo avisa, sin quitarte el foco"), "delante": tr("se pone delante")}


def _valor_txt(v):
    if isinstance(v, bool):
        return tr("sí") if v else tr("no")
    if isinstance(v, dict):
        return tr("{n} cambiados").format(n=len(v)) if v else tr("ninguno")
    if isinstance(v, list):
        return tr("{n} en la lista").format(n=len(v)) if v else tr("ninguno")
    if v == "":
        return tr("ninguno")
    return VALORES.get(v, str(v)) if isinstance(v, str) else str(v)


def recorrer(app):
    """Todas las opciones con clave de Opciones: [(sección, opción)], recorriendo las secciones sin abrirlas."""
    from . import menus_juego
    fuera = []

    def rec(ops, titulo):
        for o in ops:
            if getattr(o, "clave", None):
                fuera.append((titulo, o))
            hijas = getattr(o, "hijas", None)
            if hijas:
                rec(hijas, o.texto)
    try:
        rec(menus_juego.opciones(app, construir=True), tr("Opciones"))
    except Exception:
        registro.excepcion("opciones", "No se pudieron recorrer las opciones")
    return fuera


def cambiadas(app):
    """Las opciones que no están como vienen: [(clave, texto con tu valor, texto con el de serie, sección)]."""
    from .config import POR_DEFECTO
    cfg = app.cfg
    vistas, fuera = set(), []
    for titulo, o in recorrer(app):
        k = o.clave
        if k in vistas or k in PRIVADAS or k not in POR_DEFECTO:
            continue
        vistas.add(k)
        if cfg[k] == POR_DEFECTO[k]:
            continue
        mio = o.texto
        antes = cfg.v[k]
        try:
            cfg.v[k] = _copia(POR_DEFECTO[k])
            serie = o.texto
        except Exception:
            serie = _valor_txt(POR_DEFECTO[k])
        finally:
            cfg.v[k] = antes
        fuera.append((k, mio, serie, titulo))
    for k, nombre in NOMBRES_SUELTOS.items():                # las que no son una opción de lista: las teclas, el pack...
        if k in vistas or k not in POR_DEFECTO or cfg[k] == POR_DEFECTO[k]:
            continue
        vistas.add(k)
        fuera.append((k, nombre + ": " + _valor_txt(cfg[k]), nombre + ": " + _valor_txt(POR_DEFECTO[k]), tr("Opciones")))
    return fuera


def _copia(v):
    return dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v


def a_la_de_serie(app, clave):
    """Devuelve una opción a como viene de serie y aplica lo que haga falta al momento."""
    from .config import POR_DEFECTO
    cfg = app.cfg
    cfg[clave] = _copia(POR_DEFECTO[clave])
    if clave == "voz_sapi":
        app.voz.cambiar(cfg["voz_sapi"])
    if clave in ("pack_sonidos", "vol_sonidos", "igualar_volumen"):
        try:
            app.recargar_sonidos()
        except Exception:
            pass
    if clave == "adultos":
        app.aplicar_adultos()
    app.aplicar_volumenes()
    cfg.guardar()


def menu_cambiadas(app):
    def uno(k, mio, serie, seccion):
        def hacer():
            def si():
                a_la_de_serie(app, k)
                app.cerrar(c)
                app.son("guardado")
                m.antes = tr("Vuelta a la de serie: {serie}.").format(serie=serie)
                m.refrescar(False)
            c = Menu(app, tr("¿Devolver a la de serie? {serie}").format(serie=serie),
                     [Opcion(tr("No, dejar la mía"), lambda: app.cerrar(c), ayuda=tr("Sigue como la tienes: {mio}.").format(mio=mio)),
                      Opcion(tr("Sí, la de serie"), si, ayuda=tr("Vuelve a como viene con el juego: {serie}.").format(serie=serie))])
            app.abrir(c)
        return Opcion(tr("{mio}. De serie: {serie}").format(mio=mio, serie=serie), hacer,
                      ayuda=tr("En {seccion}. Intro la devuelve a como viene de serie, después de preguntarte.").format(seccion=seccion))

    def ops():
        lista = cambiadas(app)
        if not lista:
            return [Opcion(tr("Todas tus opciones están como vienen de serie"), ayuda=tr("No has cambiado ninguna. Las cambiadas aparecen aquí."))]
        return [uno(*x) for x in lista]

    def titulo():
        n = len(cambiadas(app))
        return tr("Lo que has cambiado: {n} opciones").format(n=n) if n != 1 else tr("Lo que has cambiado: una opción")
    m = Menu(app, titulo, ops, intro=tr("Cada opción con tu valor y el de serie. Intro la devuelve a la de serie"))
    app.abrir(m)


# ====================================================================== las opciones nuevas de esta versión
def _todas(reg):
    """Las opciones de Opciones con su sección, sin leer su texto: el de la entrada de las nuevas se calcula con esta lista."""
    return [(o, None) for o in reg.raiz] + [(o, titulo) for titulo, ops in reg.secciones for o in ops]


def lista_nuevas(app, reg):
    """[(opción para el menú, clave)] de las opciones nuevas, en el orden del menú de Opciones: las de las secciones, con
    su control; las de un menú propio, con Intro para abrirlo."""
    cfg = app.cfg
    nuevas = set(opciones_serie.nuevas(cfg))
    fuera, vistas = [], set()
    for o, titulo in _todas(reg):
        k = getattr(o, "clave", None)
        if k in nuevas and k not in vistas:
            vistas.add(k)

            def txt(o=o, titulo=titulo):
                return o.texto + (tr(". En {s}").format(s=titulo) if titulo else tr(". En Opciones"))
            fuera.append((Opcion(txt, accion=o.accion, ajuste=o.ajuste, ayuda=lambda o=o: o.ayuda, callado=getattr(o, "callado", False)), k))
    for o, titulo in _todas(reg):
        for k in getattr(o, "contiene", ()):
            if k not in nuevas or k in vistas or k not in NOMBRES_SUELTOS:
                continue
            vistas.add(k)

            def txt(o=o, k=k):
                return tr("{nombre}: {valor}. En {menu}").format(nombre=NOMBRES_SUELTOS[k], valor=_valor_txt(cfg[k]), menu=opciones_serie.nombre(o))
            fuera.append((Opcion(txt, accion=o.accion,
                                 ayuda=lambda o=o, titulo=titulo: tr("Esta opción está en su propio menú, «{menu}»{donde}. Intro lo abre; allí la encuentras con la marca de nueva y la cambias con las flechas.").format(
                                     menu=opciones_serie.nombre(o), donde=tr(", en {s}").format(s=titulo) if titulo else "")), k))
    return fuera


def menu_nuevas(app, reg):
    """Opciones, Opciones nuevas de esta versión."""
    cfg = app.cfg

    def olvidar():
        def si():
            cfg["opciones_nuevas"] = []
            cfg.guardar()
            app.cerrar(c)
            app.son("guardado")
            app.cerrar(m)
            app.decir(tr("Hecho: ya no se marca ninguna opción como nueva hasta la próxima versión."), True)
        c = Menu(app, tr("¿Dejar de marcar estas opciones como nuevas?"),
                 [Opcion(tr("No, seguir marcándolas"), lambda: app.cerrar(c), ayuda=tr("No cambia nada.")),
                  Opcion(tr("Sí, dejar de marcarlas"), si, ayuda=tr("Esta lista se vacía y ninguna opción dice que es nueva hasta que instales otra versión. Las opciones no cambian."))])
        app.abrir(c)

    def ops():
        lista = [o for o, _ in lista_nuevas(app, reg)]
        if not lista:
            return [Opcion(tr("No hay opciones nuevas desde la versión que jugabas antes"),
                           ayuda=tr("Al instalar una versión con opciones nuevas, salen aquí hasta la versión siguiente."))]
        return lista + [Opcion(tr("Dejar de marcarlas como nuevas"), olvidar,
                               ayuda=tr("Vacía esta lista, después de preguntarte: ninguna opción dice ya que es nueva, hasta la próxima versión."))]
    m = Menu(app, lambda: titulo_nuevas(app, reg), ops, al_cerrar=cfg.guardar,
             intro=tr("Cada opción se cambia aquí mismo con las flechas izquierda y derecha, o con Intro, y F1 la explica. Al final de cada una se dice en qué sección está"))
    app.abrir(m)


def titulo_nuevas(app, reg=None):
    n = len(lista_nuevas(app, reg)) if reg is not None else len(opciones_serie.nuevas(app.cfg))
    if not n:
        return tr("Opciones nuevas de esta versión: ninguna")
    return tr("Opciones nuevas de esta versión: una") if n == 1 else tr("Opciones nuevas de esta versión: {n}").format(n=n)


# ====================================================================== exportar e importar
def carpeta():
    return rutas.data(CARPETA)


def exportables(cfg):
    from .config import POR_DEFECTO
    return {k: _copia(cfg[k]) for k in POR_DEFECTO if k not in PRIVADAS}


def exportar(app, nombre=None):
    """Guarda tus opciones en data/mis_opciones. Devuelve la ruta, o None si no se pudo."""
    from . import VERSION
    nombre = nombre or "opciones_" + datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".json"
    try:
        os.makedirs(carpeta(), exist_ok=True)
        ruta = os.path.join(carpeta(), nombre)
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump({"puerto_bravo_opciones": 1, "version": VERSION, "opciones": exportables(app.cfg)}, f, ensure_ascii=False, indent=2)
        return ruta
    except OSError:
        return None


def leer_archivo(ruta):
    """Las opciones de un archivo exportado, o None si no lo es."""
    try:
        with open(ruta, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict):
        return None
    ops = d.get("opciones") if "puerto_bravo_opciones" in d else d
    return ops if isinstance(ops, dict) else None


def importar(cfg, opciones):
    """Pone las opciones de un archivo: solo las que conoce, del tipo correcto y con un valor válido. Devuelve (puestas, descartadas)."""
    from .config import OPCIONES, POR_DEFECTO
    puestas = descartadas = 0
    for k, v in opciones.items():
        if k in PRIVADAS or k not in POR_DEFECTO:
            descartadas += 1
            continue
        serie = POR_DEFECTO[k]
        if isinstance(serie, bool):
            ok = isinstance(v, bool)
        elif isinstance(serie, float):
            ok = isinstance(v, (int, float)) and not isinstance(v, bool)
            v = float(v) if ok else v
        elif isinstance(serie, int):
            ok = isinstance(v, int) and not isinstance(v, bool)
        else:
            ok = isinstance(v, type(serie))
        if ok and k in OPCIONES and v not in OPCIONES[k]:
            ok = False
        if not ok:
            descartadas += 1
            continue
        if cfg[k] != v:
            cfg[k] = _copia(v)
            puestas += 1
    return puestas, descartadas


def archivos():
    try:
        return sorted((x for x in os.listdir(carpeta()) if x.lower().endswith(".json")), reverse=True)
    except OSError:
        return []


def menu_exportar_importar(app):
    cfg = app.cfg

    def hacer_exportar():
        ruta = exportar(app)
        if not ruta:
            app.son("error")
            app.decir(tr("No se ha podido escribir el archivo en la carpeta data."), True)
            return
        app.son("guardado")
        app.decir(tr("Tus opciones están en la carpeta data, {c}, en el archivo {a}. Cópialo a otro equipo, en esa misma carpeta, y allí impórtalo. "
                     "No lleva tu idioma, ni tus servidores, ni tu nombre en la red.").format(c=CARPETA, a=os.path.basename(ruta)), True)

    def hacer_importar():
        lista = archivos()
        if not lista:
            app.son("error")
            app.decir(tr("No hay ningún archivo de opciones en la carpeta data, {c}. Copia ahí el que exportaste en otro equipo o el que te han pasado.").format(c=CARPETA), True)
            return

        def elegir(nombre):
            def f():
                ops = leer_archivo(os.path.join(carpeta(), nombre))
                if ops is None:
                    app.son("error")
                    app.decir(tr("Ese archivo no es de opciones del juego, o está dañado."), True)
                    return

                def si():
                    puestas, descartadas = importar(cfg, ops)
                    app.aplicar_volumenes()
                    try:
                        app.recargar_sonidos()
                    except Exception:
                        pass
                    app.voz.cambiar(cfg["voz_sapi"])
                    cfg.guardar()
                    app.cerrar(c)
                    app.cerrar(m)
                    app.son("guardado")
                    app.decir(tr("Opciones importadas: {p} cambiadas.").format(p=puestas)
                              + (" " + tr("{d} no se han puesto porque este juego no las conoce o venían mal.").format(d=descartadas) if descartadas else "")
                              + " " + tr("Algún cambio, como el motor de sonido, se nota al volver a abrir el juego."), True)
                c = Menu(app, tr("¿Poner las opciones de {a}?").format(a=nombre),
                         [Opcion(tr("No, dejar las mías"), lambda: app.cerrar(c)),
                          Opcion(tr("Sí, ponerlas"), si, ayuda=tr("Tus opciones pasan a ser las del archivo. Tu idioma, tus servidores y tu nombre en la red no se tocan. "
                                                                  "Antes, si quieres, exporta las tuyas para poder volver a ellas."))])
                app.abrir(c)
            return f
        m = Menu(app, tr("Importar opciones: elige el archivo"), [Opcion(n, elegir(n), ayuda=tr("Un archivo de la carpeta data, {c}.").format(c=CARPETA)) for n in lista])
        app.abrir(m)

    def abrir_carpeta():
        try:
            os.makedirs(carpeta(), exist_ok=True)
            os.startfile(carpeta())
            app.decir(tr("Carpeta abierta en el Explorador de Windows."), True)
        except (OSError, AttributeError):
            app.son("error")
            app.decir(tr("No se pudo abrir la carpeta."), True)

    app.abrir(Menu(app, tr("Exportar e importar tus opciones"), [
        Opcion(tr("Exportar tus opciones a un archivo"), hacer_exportar,
               ayuda=tr("Guarda todas tus opciones, con tus teclas y los volúmenes de cada sonido, en un archivo de la carpeta data, {c}. Sirve para pasarlas a otro equipo o compartirlas.").format(c=CARPETA)),
        Opcion(tr("Importar opciones de un archivo"), hacer_importar,
               ayuda=tr("Elige uno de los archivos de la carpeta data, {c}, y pone sus opciones, después de preguntarte.").format(c=CARPETA)),
        Opcion(tr("Abrir la carpeta de los archivos de opciones"), abrir_carpeta, ayuda=tr("La abre en el Explorador de Windows, para copiar o pegar archivos.")),
    ]))


# ====================================================================== las entradas de Opciones
def entradas_opciones(app, reg=None):
    """Las entradas de tus opciones al principio de Opciones; con el registro de Opciones, también las nuevas de esta versión."""
    nuevas = [Opcion(lambda: titulo_nuevas(app, reg), lambda: menu_nuevas(app, reg),
                     ayuda=tr("Las opciones que no había en la versión que jugabas antes, para encontrarlas sin recorrer todas las secciones. "
                              "Cada una se cambia allí mismo y dice en qué sección está; las que tienen su propio menú, como las del mando o las actualizaciones, lo abren con Intro. "
                              "Siguen aquí hasta la versión siguiente, o hasta que elijas dejar de marcarlas. En las secciones, cada una dice que es nueva al final, "
                              "según la opción «Decir en cada opción si es nueva o está cambiada»."))] if reg is not None else []
    return nuevas + [
        Opcion(tr("Asistente de configuración"), lambda: abrir(app),
               ayuda=tr("Los pasos del primer arranque: la voz, la prueba de auriculares por la izquierda, la derecha, delante y detrás, el volumen y un perfil de ayudas.")),
        Opcion(tr("Aplicar un perfil de ayudas"), lambda: menu_perfiles(app),
               ayuda=tr("Todas las ayudas, Equilibrado o Sin red: cada uno pone de golpe un conjunto de opciones de ayudas. Luego todo se retoca a mano.")),
        Opcion(tr("Lo que has cambiado"), lambda: menu_cambiadas(app),
               ayuda=tr("Solo las opciones que no están como vienen de serie, con tu valor y el de serie, para devolver una a la de serie. "
                        "Las que no salen aquí las tienes como vienen con el juego.")),
        Opcion(tr("Exportar e importar tus opciones"), lambda: menu_exportar_importar(app),
               ayuda=tr("Guardar tus opciones en un archivo para pasarlas a otro equipo o compartirlas, y poner las de un archivo.")),
    ]
