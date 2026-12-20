"""Opciones, Registro para informar de fallos: dónde está, qué contiene y cómo enviarlo."""
from .i18n import tr
import os

from . import registro
from .menus import Menu, Opcion
from . import opciones_serie as serie      # si cada opción es nueva, está cambiada o de serie

DONDE_ENVIAR = "https://github.com/hxebolax/PuertoBravo/issues"


def opciones(app):
    def carpeta():
        return registro.carpeta_sesion()

    def donde():
        c = carpeta()
        if not c:
            app.decir(tr("En esta sesión no hay registro: no se ha podido escribir en la carpeta data."), True)
            return
        app.decir(tr('El registro de esta sesión está en la carpeta data, logs, {basename}. Se guardan las cinco últimas sesiones, cada una en su carpeta con la fecha y la hora; las más antiguas se borran solas.').format(basename=(os.path.basename(c))), True)

    def abrir(ruta):
        def f():
            if not ruta() or not os.path.isdir(ruta()):
                app.son("error")
                app.decir(tr("Esa carpeta no existe todavía."), True)
                return
            try:
                os.startfile(ruta())
                app.decir(tr("Carpeta abierta en el Explorador de Windows."), True)
            except (OSError, AttributeError):
                app.son("error")
                app.decir(tr("No se pudo abrir la carpeta."), True)
        return f

    def marcar():
        registro.marca()
        app.son("guardado")
        app.decir(tr("Marca añadida al registro de la sesión."), True)

    def tras_fallo(d=1):
        app.cfg["informe_tras_fallo"] = not app.cfg["informe_tras_fallo"]
        app.cfg.guardar()

    def entrada(d=1):
        from . import entrada_compatible as EC
        v = app.cfg["entrada_compatible"] if app.cfg["entrada_compatible"] in EC.VALORES else "auto"
        app.cfg["entrada_compatible"] = EC.VALORES[(EC.VALORES.index(v) + d) % len(EC.VALORES)]
        if app.cfg["entrada_compatible"] != "auto":
            app.cfg["entrada_compatible_puesta"] = False        # al volver a automático, vuelve a mirar desde cero
        app.cfg.guardar()

    def entrada_txt():
        v = app.cfg["entrada_compatible"]
        if v == "si":
            t = tr("sí, siempre")
        elif v == "no":
            t = tr("no, nunca")
        elif app.cfg["entrada_compatible_puesta"]:
            t = tr("automático, ahora puesto")
        else:
            t = tr("automático, ahora sin poner")
        return tr("Modo compatible del teclado y el mando") + ": " + t

    from . import informe_fallo
    m = Menu(app, tr("Registro para informar de fallos"), [
        Opcion(tr("Preparar un informe de fallo"), lambda: informe_fallo.menu(app),
               ayuda=tr("Eliges la sesión en la que falló el juego y la comprime él solo en un ZIP, sin datos personales, en la carpeta data, informes_fallo. "
                        "Te dice el nombre, copia su ruta y abre en tu navegador la página para contar el fallo en GitHub y adjuntarlo. No envía nada por su cuenta.")),
        serie.marcar(app, Opcion(lambda: tr("Tras un cierre inesperado, ofrecer preparar el informe") + ": " + (tr("sí") if app.cfg["informe_tras_fallo"] else tr("no")), ajuste=tras_fallo,
               ayuda=tr("Con sí, que es lo de serie, si el juego se cierra por un error, al volver a abrirlo te pregunta una vez si preparas el informe de aquel fallo. "
                        "Con no, no pregunta: lo preparas cuando quieras desde aquí. Se cambia con las flechas izquierda y derecha.")), "informe_tras_fallo"),
        serie.marcar(app, Opcion(entrada_txt, ajuste=entrada,
               ayuda=tr("Para los equipos en los que el juego se cierra de golpe al leer el teclado o el mando. Con el modo compatible, el juego busca los mandos solo por las vías clásicas de Windows, "
                        "XInput y DirectInput, y no por las más nuevas, que en algún equipo chocan con el controlador de un aparato o con un antivirus. Los mandos de Xbox y de PlayStation siguen funcionando. "
                        "Con automático, que es lo de serie, se pone solo si la última vez el juego se cerró justo al leer el teclado o el mando, y se queda puesto. Con sí, siempre; con no, nunca. "
                        "Se cambia con las flechas izquierda y derecha y se nota al volver a abrir el juego.")), "entrada_compatible"),
        Opcion(tr("Dónde está el registro de esta sesión"), donde,
               ayuda=tr("Te dice en qué carpeta se está guardando el registro de esta sesión y cuántas sesiones se conservan.")),
        Opcion(tr("Abrir la carpeta de esta sesión"), abrir(carpeta), ayuda=tr("Abre en el Explorador de Windows la carpeta con el registro de esta sesión.")),
        Opcion(tr("Abrir la carpeta con todas las sesiones"), abrir(registro.carpeta_logs), ayuda=tr("Cada sesión tiene su carpeta, con la fecha y la hora en el nombre.")),
        Opcion(tr("Qué contiene y qué no"), lambda: app.decir(
            tr("Contiene la versión del juego y de Windows, el lector de pantalla, el sonido, los mods, tus opciones de juego, las pantallas que abres, "
            "las teclas que pulsas jugando, lo que el juego dice, el estado de la partida cada pocos segundos, y los errores. "
            "No contiene nada de lo que escribes en los cuadros de texto, ni mensajes del chat, ni contraseñas o claves, ni tu nombre o el de tus amigos, "
            "ni direcciones de internet, ni tu usuario de Windows, ni las rutas de tus carpetas, ni los nombres de tu música, ni tus partidas. "
            "Son archivos de texto: puedes leerlos antes de enviarlos."), True),
               ayuda=tr("Te lee lo que se apunta en el registro y lo que nunca se apunta, para que sepas qué envías.")),
        Opcion(tr("Cómo enviar un fallo"), lambda: app.decir(
            tr("Lo más fácil es Preparar un informe de fallo, en este mismo menú: comprime la sesión que elijas y abre la página de incidencias del proyecto en GitHub. "
            "A mano: entra en la carpeta data, logs, y busca la carpeta de la sesión en la que falló, que lleva la fecha y la hora en el nombre. "
            "Comprímela en un ZIP: en el Explorador, menú contextual, Enviar a, Carpeta comprimida. "
            "Envíala, contando qué estabas haciendo, a través de la página de incidencias del proyecto en GitHub, o por Mastodon, a arroba HXeBoLaX en comunidad punto nvda punto es."), True),
               ayuda=tr("Te lee cómo preparar el informe y dónde mandarlo.")),
        Opcion(tr("Poner una marca ahora"), marcar, ayuda=tr("Deja una señal en el registro para indicar que en este momento ha pasado algo raro. Jugando se hace con F12.")),
        Opcion(tr("Volver"), lambda: app.cerrar(m)),
    ])
    app.abrir(m)
