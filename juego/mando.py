"""Soporte de mando: Xbox, PlayStation (DualShock 4 y DualSense) y compatibles.

Se usa la API de mandos de SDL (pygame._sdl2.controller), que da la misma
disposición de botones a todos los mandos conocidos. El mando se traduce a las
mismas teclas que el teclado, así que todo lo que se puede hacer con el teclado
se puede hacer con el mando, y los dos se pueden usar a la vez.

La asignación de botones se guarda en data/config/mando.json y se puede cambiar
desde Opciones, Mando.
"""
from .i18n import tr
import json
import math
import os
import re

import pygame

from . import rutas
from . import i18n
from .menus import Dialogo, Menu, Opcion

BOTONES_SDL = {0: "a", 1: "b", 2: "x", 3: "y", 4: "back", 5: "guide", 6: "start", 7: "l3", 8: "r3", 9: "lb", 10: "rb",
               11: "arriba", 12: "abajo", 13: "izquierda", 14: "derecha", 15: "misc", 20: "touchpad"}
EJES_SDL = {0: "lx", 1: "ly", 2: "rx", 3: "ry", 4: "lt", 5: "rt"}
ORDEN_BOTONES = ["a", "b", "x", "y", "lb", "rb", "lt", "rt", "l3", "r3", "arriba", "abajo", "izquierda", "derecha", "back", "start", "touchpad", "misc"]

NOMBRES = {
    "xbox": {"a": "A", "b": "B", "x": "X", "y": "Y", "lb": "LB", "rb": "RB", "lt": tr("gatillo izquierdo"), "rt": tr("gatillo derecho"),
             "l3": tr("pulsar la palanca izquierda"), "r3": tr("pulsar la palanca derecha"), "arriba": tr("cruceta arriba"), "abajo": tr("cruceta abajo"),
             "izquierda": tr("cruceta izquierda"), "derecha": tr("cruceta derecha"), "back": tr("botón Vista"), "start": tr("botón Menú"),
             "touchpad": tr("panel táctil"), "misc": tr("botón Compartir"), "guide": tr("botón Xbox")},
    "ps": {"a": tr("Equis"), "b": tr("Círculo"), "x": tr("Cuadrado"), "y": tr("Triángulo"), "lb": "L1", "rb": "R1", "lt": "L2", "rt": "R2",
           "l3": tr("L3, pulsar la palanca izquierda"), "r3": tr("R3, pulsar la palanca derecha"), "arriba": tr("cruceta arriba"), "abajo": tr("cruceta abajo"),
           "izquierda": tr("cruceta izquierda"), "derecha": tr("cruceta derecha"), "back": tr("botón Crear o Share"), "start": tr("botón Options"),
           "touchpad": tr("panel táctil"), "misc": tr("botón del micrófono"), "guide": tr("botón PlayStation")},
    # Nintendo (1.8.4): las mismas letras que Xbox, en otro sitio. La acción va por la posición física: el de abajo es la B.
    "nintendo": {"a": "B", "b": "A", "x": "Y", "y": "X", "lb": "L", "rb": "R", "lt": "ZL", "rt": "ZR",
                 "l3": tr("pulsar la palanca izquierda"), "r3": tr("pulsar la palanca derecha"), "arriba": tr("cruceta arriba"), "abajo": tr("cruceta abajo"),
                 "izquierda": tr("cruceta izquierda"), "derecha": tr("cruceta derecha"), "back": tr("botón menos"), "start": tr("botón más"),
                 "touchpad": tr("panel táctil"), "misc": tr("botón de captura"), "guide": tr("botón Home")},
    # Por posición (1.8.4): vale para cualquier mando, sin las letras ni los símbolos de ninguno.
    "posicion": {"a": tr("botón de acción inferior"), "b": tr("botón de acción derecho"), "x": tr("botón de acción izquierdo"), "y": tr("botón de acción superior"),
                 "lb": tr("botón superior izquierdo"), "rb": tr("botón superior derecho"), "lt": tr("gatillo izquierdo"), "rt": tr("gatillo derecho"),
                 "l3": tr("pulsar la palanca izquierda"), "r3": tr("pulsar la palanca derecha"), "arriba": tr("cruceta arriba"), "abajo": tr("cruceta abajo"),
                 "izquierda": tr("cruceta izquierda"), "derecha": tr("cruceta derecha"), "back": tr("botón de vista o compartir"), "start": tr("botón de menú"),
                 "touchpad": tr("panel táctil"), "misc": tr("botón extra"), "guide": tr("botón central")},
}
# Cómo se llaman los botones (opción mando_nombres): auto es según el mando que se detecta.
NOMENCLATURAS = {"auto": tr("automático, según el mando"), "xbox": tr("Xbox: A, B, X e Y"), "ps": tr("PlayStation: Equis, Círculo, Cuadrado y Triángulo"),
                 "nintendo": tr("Nintendo: B abajo, A a la derecha, Y a la izquierda y X arriba"),
                 "posicion": tr("por posición: botón de acción inferior, derecho, izquierdo y superior")}
_ACTUAL = [None]                     # el mando del juego, para decir los botones en las listas de ayuda


def nomenclatura():
    """La nomenclatura elegida en Opciones (xbox, ps, nintendo o posicion), o None si es la automática."""
    md = _ACTUAL[0]
    try:
        n = md.app.cfg["mando_nombres"] if md is not None else "auto"
    except (KeyError, AttributeError):
        n = "auto"
    return None if n == "auto" or n not in NOMBRES else n


def boton_txt(b):
    """El nombre de un botón para las listas de ayuda: con una nomenclatura elegida, el suyo; en automático, el de Xbox
    y el de PlayStation («A o Equis»), porque la lista vale para los dos."""
    n = nomenclatura()
    if n is not None:
        return NOMBRES[n].get(b, b)
    x, p = NOMBRES["xbox"].get(b, b), NOMBRES["ps"].get(b, b)
    return x if x == p else tr("{x} o {p}").format(x=x, p=p)


def rellenar(texto):
    """Una línea de ayuda con huecos para los botones ({a}, {b}, {x}, {y}, {lb}, {rb}, {lt}, {rt} y {vista}, «el botón
    Vista, Crear o Share»), rellena con la nomenclatura de ahora. La primera letra, en mayúscula."""
    n = nomenclatura()
    d = {b: boton_txt(b) for b in ("a", "b", "x", "y", "lb", "rb", "lt", "rt")}
    d["vista"] = _frase_boton(n, "back") if n is not None else tr("el botón Vista, Crear o Share")
    try:
        t = texto.format(**d)
    except (KeyError, IndexError, ValueError):
        t = texto
    return t[:1].upper() + t[1:]

K = pygame
S = pygame.KMOD_SHIFT
# acción: (descripción, tecla, modificador, se mantiene pulsada)
ACCIONES = {
    "nada": (tr("sin asignar"), None, 0, False),
    "interactuar": (tr("interactuar: entrar, empezar misión, recoger, hablar"), K.K_RETURN, 0, False),
    "vehiculo": (tr("subir a un vehículo o bajarte"), K.K_f, 0, False),
    "atacar": (tr("atacar o disparar"), K.K_SPACE, 0, True),
    "fijar": (tr("fijar al enemigo más cercano"), K.K_q, 0, False),
    "recargar": (tr("recargar el arma"), K.K_r, 0, False),
    "agacharse": (tr("agacharte o levantarte"), K.K_x, 0, False),
    "arma_sig": (tr("arma siguiente"), K.K_COMMA, 0, False),
    "arma_ant": (tr("arma anterior"), K.K_COMMA, S, False),
    "armas": (tr("lista de armas"), K.K_i, 0, False),
    "botiquin": (tr("usar un botiquín"), K.K_z, 0, False),
    "donde": (tr("dónde estoy"), K.K_c, 0, False),
    "estado": (tr("estado: salud, dinero y arma"), K.K_v, 0, False),
    "radar_sig": (tr("radar: siguiente"), K.K_TAB, 0, False),
    "radar_ant": (tr("radar: anterior"), K.K_TAB, S, False),
    "baliza_radar": (tr("GPS hacia lo último que dijo el radar"), K.K_b, 0, False),
    "gps": (tr("repetir la indicación del GPS"), K.K_g, 0, False),
    "objetivo": (tr("objetivo de la misión"), K.K_o, 0, False),
    "describir": (tr("descripción del lugar"), K.K_n, 0, False),
    "rumbo": (tr("hacia dónde miro, con tono del norte"), K.K_k, 0, False),
    "hora": (tr("hora y tiempo"), K.K_t, 0, False),
    "movil": (tr("abrir el móvil"), K.K_m, 0, False),
    "portatil": (tr("abrir el ordenador portátil"), K.K_m, S, False),
    "lugares": (tr("lista de lugares"), K.K_l, 0, False),
    "mapa": (tr("explorador de mapa"), K.K_F9, 0, False),
    "pausa": (tr("menú de pausa"), K.K_ESCAPE, 0, False),
    "ayuda": (tr("ayuda de teclas y botones"), K.K_F1, 0, False),
    "atracar": (tr("atracar a un peatón con un arma, o con los puños, quitarle el arma a quien te ataca"), K.K_e, 0, False),
    "gritar": ("gritar", K.K_h, 0, False),
    "acelerar": ("acelerar", K.K_UP, 0, True),
    "frenar": (tr("frenar y marcha atrás"), K.K_DOWN, 0, True),
    "freno_mano": (tr("freno de mano"), K.K_SPACE, 0, True),
    "claxon": ("claxon", K.K_h, 0, False),
    "radio": (tr("emisora siguiente"), K.K_r, 0, False),
    "radio_off": (tr("apagar la radio"), K.K_r, S, False),
    "media_vuelta": (tr("media vuelta"), K.K_u, 0, False),
    "disparar_veh": (tr("disparar desde el vehículo"), K.K_LCTRL, 0, True),
    "trabajo": (tr("empezar o terminar un trabajo con el vehículo"), K.K_j, 0, False),
    "piloto": (tr("piloto del GPS"), K.K_y, 0, False),
    "piloto_estilo": (tr("cómo conduce el piloto del GPS: normal, con prisa, con mucha prisa o temerario"), K.K_y, S, False),
    "paseo": (tr("caminar solo siguiendo el GPS"), K.K_u, 0, False),
    "hablar": (tr("hablar con la persona de al lado"), K.K_j, 0, False),
    "especial": (tr("pescar en el mar, o sirena en vehículos de emergencias"), K.K_p, 0, False),
    "velocidad": (tr("decir la velocidad, y volando, la altura"), K.K_w, 0, False),
    "motor": (tr("arrancar o apagar el motor"), K.K_e, S, False),
    "estado_vehiculo": (tr("estado del vehículo: cómo está, sus mejoras, el combustible y las averías"), K.K_w, S, False),
    "cruce": (tr("siguiente cruce: qué calle viene y a cuántos metros"), K.K_n, S, False),
    "necesidades": (tr("hambre, sed, sueño e higiene"), K.K_v, S, False),
    "mi_vehiculo": (tr("dónde está mi vehículo, y marcarlo en el GPS"), K.K_l, S, False),
    "mirar_jugador": (tr("hablar y dar órdenes a quien va contigo, o cómo va vestido el jugador de al lado"), K.K_j, S, False),
    "quitar_gps": (tr("cancelar el GPS"), K.K_g, S, False),
    "estado_fijado": (tr("cómo va el enemigo fijado"), K.K_HOME, 0, False),
    "crucero": (tr("velocidad fija al volante: fijarla o soltarla"), K.K_END, 0, False),
    "walkman": (tr("reproductor con auriculares: encender y emisora siguiente"), K.K_r, S, False),
    "rendirse": (tr("rendirte ante la policía: levantar las manos"), K.K_h, S, False),
    "nitro": (tr("nitro: un empujón corto, si tu vehículo lo lleva"), K.K_s, 0, False),
    "paracaidas": (tr("paracaídas: saltar del aparato en vuelo o abrirlo en caída libre"), K.K_s, S, False),
    "ventanillas": (tr("subir o bajar las ventanillas del vehículo"), K.K_p, S, False),
    "menu_acciones": (tr("menú de acciones: todo lo que no tiene botón propio, como dar el alto, gritar, atracar, cubrirte, el tiempo lento, los canales de rol o tu perro"), None, 0, False),
}
# Las acciones por bloques (1.8.5, foro 976): al elegir qué hace un botón, primero el bloque y luego la acción, con su F1.
CATEGORIAS = (
    (tr("Moverse y vehículos"), tr("Subir y bajar, acelerar, frenar, el motor, el nitro, las ventanillas, la radio y el piloto del GPS."),
     ("vehiculo", "acelerar", "frenar", "freno_mano", "motor", "nitro", "ventanillas", "media_vuelta", "agacharse", "crucero", "claxon", "radio", "radio_off",
      "walkman", "piloto", "piloto_estilo", "paseo", "velocidad", "estado_vehiculo", "paracaidas", "trabajo", "especial")),
    (tr("Armas y combate"), tr("Atacar, fijar, recargar, cambiar de arma, curarte, desarmar, atracar, gritar y rendirte."),
     ("atacar", "fijar", "estado_fijado", "recargar", "arma_sig", "arma_ant", "armas", "botiquin", "atracar", "gritar", "disparar_veh", "rendirse")),
    (tr("Saber dónde estás y qué hay"), tr("Dónde estás, tu estado, el radar, la hora, el rumbo, el cruce y tus necesidades."),
     ("donde", "estado", "radar_sig", "radar_ant", "describir", "rumbo", "hora", "cruce", "necesidades")),
    (tr("Destinos y GPS"), tr("El GPS, el objetivo, la lista de lugares, el explorador de mapa y dónde está tu vehículo."),
     ("gps", "quitar_gps", "baliza_radar", "objetivo", "lugares", "mapa", "mi_vehiculo")),
    (tr("Gente, móvil y menús"), tr("Interactuar, hablar, el móvil, el portátil, la pausa, la ayuda y el menú de acciones."),
     ("interactuar", "hablar", "mirar_jugador", "movil", "portatil", "pausa", "ayuda", "menu_acciones", "nada")),
)


def por_categorias():
    """[(título, explicación, [acciones])], con un último bloque para las que no estén en ninguno."""
    vistas, r = set(), []
    for titulo, que, ids in CATEGORIAS:
        dentro = [a for a in ids if a in ACCIONES and a not in vistas]
        vistas.update(dentro)
        r.append((titulo, que, dentro))
    resto = [a for a in ACCIONES if a not in vistas]
    if resto:
        r.append((tr("Otras acciones"), tr("Las que no encajan en ningún otro bloque."), resto))
    return r


def ayuda_accion(a):
    """La explicación de una acción para F1: la de su tecla en la ayuda del juego si la hay, o la suya."""
    que, tecla, mod, _ = ACCIONES.get(a, ACCIONES["nada"])
    try:
        from . import ayuda, teclado
        if tecla is not None and not mod:
            for ctx in ("general", "pie", "coche"):
                for etiqueta, texto in ayuda.TECLAS[ctx]:
                    if teclado._codigo(etiqueta) == tecla:
                        return texto[:1].upper() + texto[1:] + "."
    except Exception:
        pass
    return que[:1].upper() + que[1:] + "."


# El botón que, mantenido, convierte a los demás en una segunda función: Vista en Xbox, Crear o Share en PlayStation.
# Pulsado y soltado solo, hace lo suyo (de serie, abrir el móvil).
COMBINAR = "back"

POR_DEFECTO = {
    "pie": {"a": "interactuar", "b": "agacharse", "x": "recargar", "y": "vehiculo", "lb": "arma_ant", "rb": "arma_sig",
            "lt": "fijar", "rt": "atacar", "l3": "gps", "r3": "botiquin", "arriba": "donde", "abajo": "estado",
            "izquierda": "radar_ant", "derecha": "radar_sig", "back": "movil", "start": "pausa", "touchpad": "mapa", "misc": "objetivo"},
    "coche": {"a": "interactuar", "b": "freno_mano", "x": "claxon", "y": "vehiculo", "lb": "fijar", "rb": "disparar_veh",
              "lt": "frenar", "rt": "acelerar", "l3": "media_vuelta", "r3": "trabajo", "arriba": "donde", "abajo": "estado",
              "izquierda": "radar_ant", "derecha": "radar_sig", "back": "movil", "start": "pausa", "touchpad": "mapa", "misc": "objetivo"},
    # segundas funciones: manteniendo el botón de combinar y pulsando otro
    "pie_combo": {"a": "paseo", "b": "hablar", "x": "baliza_radar", "y": "mi_vehiculo", "lb": "rumbo", "rb": "hora", "lt": "rendirse", "rt": "menu_acciones", "l3": "quitar_gps", "r3": "armas",
                  "arriba": "cruce", "abajo": "necesidades", "izquierda": "lugares", "derecha": "walkman", "start": "ayuda", "misc": "mirar_jugador",
                  "touchpad": "mirar_jugador"},
    "coche_combo": {"a": "piloto", "b": "velocidad", "x": "gps", "y": "objetivo", "lb": "baliza_radar", "rb": "rumbo", "lt": "rendirse", "rt": "menu_acciones", "l3": "quitar_gps", "r3": "hora",
                    "arriba": "cruce", "abajo": "necesidades", "izquierda": "radio_off", "derecha": "radio", "start": "ayuda", "misc": "lugares",
                    "touchpad": "lugares"},
}
MENU = {"a": K.K_RETURN, "b": K.K_ESCAPE, "start": K.K_ESCAPE, "y": K.K_F1, "x": K.K_PERIOD, "lb": K.K_PAGEUP, "rb": K.K_PAGEDOWN, "back": K.K_TAB,
        "arriba": K.K_UP, "abajo": K.K_DOWN, "izquierda": K.K_LEFT, "derecha": K.K_RIGHT}
PANTALLA = {"a": K.K_RETURN, "b": K.K_ESCAPE, "start": K.K_ESCAPE, "x": K.K_TAB, "y": K.K_n, "lb": K.K_HOME, "rb": K.K_d, "back": K.K_F1,
            "rt": K.K_SPACE, "arriba": K.K_UP, "abajo": K.K_DOWN, "izquierda": K.K_LEFT, "derecha": K.K_RIGHT,
            "l3": K.K_PAGEUP, "r3": K.K_PAGEDOWN}          # repasar los mensajes, también al recorrer un local por dentro (1.8.5)
# Pantallas con teclas propias (1.8.4): las de siempre y, en los botones que allí quedan libres, las suyas.
# Las faenas de la mina, el campo y el ferry (faenas.py): R descansa, H la bocina, A la megafonía, W cómo vas.
FAENA = dict(PANTALLA, lt=K.K_r, lb=K.K_h, rb=K.K_a, r3=K.K_w)
# Un partido desde la grada del estadio (menus_grada.py): la V toca la vuvuzela y la G abre el menú de la grada.
GRADA = dict(PANTALLA, lt=K.K_v, rb=K.K_g)
# Una casa, un local o una tienda por dentro (sistemas.py): el móvil, el estado, la hora, el cuerpo y el portátil.
INTERIOR = dict(PANTALLA, lt=K.K_m, lb=K.K_v, rb=K.K_t, l3=(K.K_v, S), r3=(K.K_m, S))
# La lista de lugares (menus_juego.py): F2, el horario del sitio elegido.
MENU_LUGARES = dict(MENU, rt=K.K_F2)
PALANCAS_AYUDA = {
    "pie": [tr("Palanca izquierda: caminar; empujada a fondo, correr"), tr("Palanca derecha: escáner direccional, dice qué hay hacia donde la muevas")],
    "coche": [tr("Palanca izquierda a los lados: intermitente en conducción asistida, o volante en conducción libre, en barcos y en helicópteros"),
              tr("Palanca derecha a los lados: cambiar de carril para adelantar. Pilotando un helicóptero o una avioneta, a la derecha sube y a la izquierda baja"), tr("Palanca derecha arriba: emisora siguiente"),
              tr("Palanca derecha abajo: pescar en el mar, o sirena en vehículos de emergencias"),
              tr("Palanca izquierda arriba, de un toque: el nitro, si tu vehículo lo lleva")],
    # Con huecos para los botones ({a}, {b}, {x}, {y}, {lb}, {rb}, {lt}, {rt} y {vista}): se rellenan con la nomenclatura
    # elegida en Opciones, Mando (rellenar). En automático dicen los dos nombres, «A o Equis», porque valen para los dos.
    "menu": [tr("En los menús: cruceta o palanca izquierda para moverte"), tr("{a} para elegir"), tr("{b} para volver"),
             tr("{y} para la ayuda de la opción"), tr("{x} para repetir"), tr("{lb} y {rb} para repasar los mensajes anteriores"),
             tr("En la lista de lugares, {vista} cambia el orden: alfabético, o de más cerca a más lejos; y el {rt}, el horario del sitio"),
             tr("En la pantalla de espera de un servidor: {a} repite cómo va, {b} deja de esperar, e {y} lo explica"),
             tr("En una travesía en vuelo: cruceta arriba y abajo, altitud; cruceta izquierda y derecha, rumbo; {x}, piloto automático; {a}, cómo va el vuelo; {y}, acelerar; "
             "{lb}, repetir a la torre; {rb}, o {b}, el menú de vuelo; y {vista}, la ayuda"),
             tr("En la cabina de un tren o de un tranvía: {rt} o cruceta arriba, más tracción; {lt} o cruceta abajo, menos tracción y freno; pulsar la palanca izquierda, freno de emergencia; "
             "{x}, la bocina; {y}, las puertas; {rb}, la megafonía; {lb}, el puesto de mando; {a}, cómo vas; cruceta izquierda, lo que viene; cruceta derecha, la velocidad; "
             "pulsar la palanca derecha, el horario; {b}, el menú de la cabina; y {vista}, la ayuda"),
             tr("Trabajando de mecánico: {a}, lo que toca; la cruceta, las cuatro pruebas (arriba, el motor; derecha, la calle; abajo, la diagnosis; izquierda, mirar, y ya montado, repasar el vano); "
             "{lb}, las herramientas; {lt}, las piezas; {rt}, el elevador; {rb}, decir la avería; pulsar la palanca izquierda, lo que dijo el cliente; "
             "pulsar la palanca derecha, devolver la herramienta a su sitio; el panel táctil o el botón extra, el banco; {x}, cómo vas; {y}, repetir; "
             "{b}, el menú del taller, con el banco, las horas extra y, en un servidor, los avisos y unirte a un compañero; y {vista}, la ayuda"),
             tr("En la mina, el campo y el ferry: {rt}, lo que con el teclado es Espacio (perforar, varear, cargar el saco, trincar, lanzar la estacha); {a}, Intro; la cruceta, las flechas; "
             "{lt}, descansar; {x}, cómo vas; {y}, repetir; en el puente del ferry, {lb} la bocina, {rb} la megafonía y pulsar la palanca derecha, la velocidad; {b}, el menú; y {vista}, las teclas"),
             tr("En los juegos del tiempo libre (bolos, dardos, billar, golf, tenis, caza, pruebas), el ajedrez, el karaoke, los rituales y las ceremonias: la cruceta o la palanca izquierda son las flechas, "
             "para apuntar o elegir; {a}, coger, fijar y lanzar; {rt}, lo que con el teclado es Espacio; {x}, el marcador; {y}, la situación; {rb}, la D (el reclamo de la caza, tus piezas en el ajedrez); "
             "{b}, dejarlo; y {vista}, las teclas, ya dichas con los botones"),
             tr("Dentro de tu casa o de un local: cruceta izquierda y derecha para moverte, {a} para usar el sitio; {lt}, el móvil; {lb}, cómo estás; {rb}, la hora; "
             "pulsar la palanca izquierda, hambre y sueño; pulsar la palanca derecha, el portátil; {b}, salir; y {vista}, la ayuda"),
             tr("Dibujando el plano de una casa: la cruceta, de casilla en casilla; {a}, el menú de la casilla; {rt}, repetir la última estancia; {lt}, vaciar la casilla; {lb} y {rb}, cambiar de planta; "
             "{x}, leer el plano; pulsar la palanca derecha, leer la fila; pulsar la palanca izquierda, volver a la esquina; {y}, la ayuda; y {b}, terminar"),
             tr("Recorriendo una tienda de comida por dentro: {x} dice lo que llevas en la cesta. En cada pasillo, {a}, o cruceta derecha, echa el producto a la cesta, y cruceta izquierda lo devuelve"),
             tr("Trabajando detrás del mostrador: {x} dice qué pide el cliente, qué llevas y las tareas pendientes. En cada sección, {a}, o cruceta derecha, coge un artículo, y cruceta izquierda lo devuelve"),
             tr("Para escribir un texto con el mando: cruceta arriba y abajo recorren las letras, cruceta derecha escribe la letra elegida y cruceta izquierda borra la última. "
             "{lb} pone un espacio. {rb} cambia entre minúsculas, mayúsculas, números y signos. {x} pasa por las frases o los nombres propuestos, si los hay. "
             "{y} lee lo escrito. {a} acepta y {b} cancela")],
}
# Lo que hacen las palancas, dicho como teclas: esas teclas ya tienen su forma de hacerse con el mando.
PALANCAS = {"pie": {K.K_UP, K.K_DOWN, K.K_LEFT, K.K_RIGHT, K.K_LSHIFT, K.K_w, K.K_a, K.K_s, K.K_d},
            "coche": {K.K_LEFT, K.K_RIGHT, K.K_a, K.K_d, K.K_p, K.K_r, K.K_s}}
C = pygame.KMOD_CTRL
# El menú de acciones: lo que el mando no tiene en un botón. Se abre con el botón de combinar y el gatillo derecho.
# (frase, tecla, modificador, dónde vale: pie, coche o ambos, condición, explicación, se queda abierto)
MENU_ACCIONES = [
    (tr("Dar el alto a los sospechosos"), K.K_h, 0, "pie", "policia", tr("De servicio como policía, o a quien buscas por una recompensa: das el alto a quien tengas cerca. A quien se rinde se le esposa con el botón de interactuar, a su lado."), False),
    (tr("Gritar para espantar a los peatones"), K.K_h, 0, "pie", "sin_placa", tr("Un grito: los peatones de alrededor se apartan."), False),
    (tr("Hablar en personaje, para quien está cerca"), K.K_F10, S, "ambos", "servidor", tr("En un servidor con canales de rol: lo que dice tu personaje. Lo oye solo quien está cerca."), False),
    (tr("Describir lo que hace tu personaje"), K.K_F10, C, "ambos", "servidor", tr("En un servidor con canales de rol: cuentas una acción, y los que están cerca oyen tu nombre y lo que haces."), False),
    (tr("Escribir un mensaje a los demás jugadores"), K.K_F10, 0, "ambos", "online", tr("Jugando con amigos o en un servidor: un mensaje que se lee en voz alta a los demás."), False),
    (tr("Hablar y dar órdenes a quien va contigo a pie, o cómo va vestido el jugador de al lado"), K.K_j, S, "pie", None,
     tr("Con tu banda y tus guardaespaldas, órdenes: cubrirte, disparar, no disparar, esperar o venir contigo, o la policía; con quien te acompaña, la conversación de siempre. "
        "Jugando con amigos o en un servidor y sin nadie tuyo cerca, dice la ropa del jugador más cercano y su ficha si la ha escrito."), False),
    (tr("Sacar a otro jugador de su vehículo"), K.K_f, S, "pie", "servidor", tr("En un servidor: tiene que ir despacio y estar a tu lado."), False),
    (tr("Atracar al peatón que tienes al lado, o desarmar a quien te ataca"), K.K_e, 0, "pie", None,
     tr("Con un arma en la mano, atracas al peatón de al lado. Con los puños, intentas quitarle el arma a quien te ataca, si está cerca."), False),
    (tr("Ponerte a cubierto, o salir"), K.K_x, S, "pie", None, tr("Tras una pared o un vehículo parado. A cubierto te alcanzan mucho menos; si te mueves, sales."), False),
    (tr("Tiempo lento: ponerlo o quitarlo"), K.K_BACKSPACE, 0, "ambos", None, tr("Todo va más despacio mientras te quede concentración."), False),
    (tr("Fijar a cualquiera, no solo a los enemigos"), K.K_q, S, "ambos", None, tr("Recorre a todos los que hay cerca, también a quien no te ha atacado."), False),
    (tr("Guardar el arma, o volver a sacarla"), K.K_0, 0, "ambos", None, tr("Te quedas con los puños sin perderla, para que nadie te pregunte por ella al hablar. Otra vez, la vuelves a sacar."), False),
    (tr("Lista de armas"), K.K_i, 0, "ambos", None, tr("Abre la lista de tus armas para elegir una."), False),
    (tr("Información táctica: el semáforo y la policía"), K.K_t, S, "ambos", None, tr("El semáforo más cercano hacia donde vas, su color y cuánto le falta para cambiar; y si te buscan, la patrulla más cercana y cuánto te falta para perderla."), False),
    (tr("Mirar por la ventanilla del coche aparcado"), K.K_i, S, "pie", None, tr("El modelo, el color, cómo está, si tiene alarma o el seguro puesto y si se ve algo de valor dentro. Otra vez enseguida, rompes la ventanilla y coges lo que se ve."), False),
    (tr("Usar un botiquín"), K.K_z, 0, "ambos", None, None, False),
    (tr("Tus sustancias"), K.K_z, S, "ambos", "adultos", None, False),
    (tr("Tu perro: que busque por el olfato"), K.K_y, 0, "pie", "perro", tr("Busca el objeto más cercano y te lo marca en el GPS."), False),
    (tr("Tu perro: su menú"), K.K_y, S, "pie", "perro", tr("Cómo está, acariciarlo, darle de comer, mandarlo a casa o llamarlo."), False),
    (tr("Enderezar el vehículo hacia el punto cardinal más cercano"), K.K_e, 0, "coche", "libre", tr("Solo en conducción libre."), False),
    (tr("Cómo conduce el piloto del GPS: normal, con prisa, con mucha prisa o temerario"), K.K_y, S, "coche", None,
     tr("Cada pulsación pasa al estilo siguiente. Con prisa corre más y para en rojo; con mucha prisa va a toda velocidad y no para en los semáforos; temerario, además, no frena por el que va delante."), False),
    (tr("Arrancar o apagar el motor"), K.K_e, S, "coche", None, tr("Con el vehículo parado, lo apaga: no gasta combustible ni se oye, para esperar en silencio u oír la radio aparcado. Otra vez, lo arranca."), False),
    (tr("Paracaídas: saltar del aparato o abrirlo"), K.K_s, S, "ambos", "paracaidas",
     tr("Volando a buena altura en un helicóptero o una avioneta, saltas: hay que pulsarlo dos veces, porque el aparato se pierde. En caída libre, abre el paracaídas; también lo abre el botón de interactuar."), False),
    (tr("Manguera del camión de bomberos, gancho de la grúa o camilla de la ambulancia"), K.K_x, 0, "coche", None,
     tr("En un camión de bomberos abre o cierra la manguera; en una grúa engancha el coche parado de delante o de detrás, y otra vez lo suelta; en una ambulancia despliega y recoge la camilla."), False),
    (tr("Hablar y dar órdenes a quien va contigo en el vehículo"), K.K_j, S, "coche", None,
     tr("Con tu pareja o quien te acompaña, la conversación de siempre; con tu banda y tus guardaespaldas, órdenes: cubrirte, disparar por la ventanilla, no disparar, agacharse, bajarse a esperar o la policía."), False),
    (tr("Estado del vehículo"), K.K_w, S, "coche", None, tr("Cómo está el vehículo en el que vas: su estado, sus mejoras, el combustible y las averías."), False),
    (tr("Subir o bajar las ventanillas"), K.K_p, S, "coche", "ventanillas",
     tr("Cerradas, oyes menos la calle y, con los cristales tintados, cuesta más reconocerte. Bajadas, puedes hablar con quien está junto al coche."), False),
    (tr("Pescar en el mar, o sirena en vehículos de emergencias"), K.K_p, 0, "ambos", "mar_o_sirena", tr("Cuando oigas que pican, tira del sedal con el botón de atacar o el de interactuar."), False),
    (tr("Objetivo de la misión o del trabajo"), K.K_o, 0, "ambos", None, tr("Dice primero dónde está y hacia dónde va. Si el objetivo se mueve o corre el tiempo, dos pulsaciones seguidas leen la explicación entera."), False),
    (tr("Volver al objetivo de la misión: GPS y radar"), K.K_o, S, "ambos", None, tr("Deja cualquier desvío, marca en el GPS lo que pide la misión o el trabajo y, si está cerca, lo deja elegido en el radar."), False),
    (tr("Recuperar el último destino que quitaste del GPS"), K.K_g, C, "ambos", None, tr("El destino o el desvío que cancelaste por última vez vuelve al GPS, sin tener que buscarlo otra vez."), False),
    (tr("Lista de lugares, para marcar un destino"), K.K_l, 0, "ambos", None, None, False),
    (tr("Oír la última notificación del móvil"), K.K_m, C, "ambos", None, tr("Sin abrir el móvil: la última que te ha llegado, con su hora, y cuántas te quedan sin leer."), False),
    (tr("Abrir el ordenador portátil"), K.K_m, S, "ambos", None,
     tr("Si tienes uno: las mismas aplicaciones que el móvil, cada una en el aparato que elijas. Al volante, solo con el vehículo parado."), False),
    (tr("Explorador de mapa"), K.K_F9, 0, "ambos", None, tr("Recorre la localidad con un cursor, cruce a cruce, sin mover al personaje."), False),
    (tr("Descripción del lugar o del barrio en el que estás"), K.K_n, 0, "ambos", None, None, False),
    (tr("Dónde está tu vehículo, y marcarlo en el GPS"), K.K_l, S, "ambos", None, tr("El último que has usado. Si tienes más, están en el móvil, en Mis vehículos."), False),
    (tr("Dónde estoy, con las coordenadas"), K.K_c, S, "ambos", None, None, False),
    (tr("Cambiar el filtro del radar"), K.K_F6, 0, "ambos", None, tr("Todo, solo lugares, solo vehículos, solo personas o solo objetos."), False),
    (tr("Volver al filtro anterior del radar"), K.K_F6, S, "ambos", None, None, False),
    (tr("Lo que tienes a los cuatro lados"), K.K_k, S, "ambos", None, tr("Lo más importante delante, a la derecha, detrás y a la izquierda, con su distancia, y un toque desde cada lado."), False),
    (tr("Cómo va el enemigo fijado"), K.K_HOME, 0, "ambos", None, None, False),
    (tr("Velocidad fija: fijarla o soltarla"), K.K_END, 0, "coche", None, tr("En conducción asistida, deja el coche a la velocidad que llevas, sin mantener el acelerador."), False),
    (tr("Velocidad fija al límite de la ciudad"), K.K_END, S, "coche", None, None, False),
    (tr("Subir la velocidad fija"), K.K_UP, S, "coche", None, None, True),
    (tr("Bajar la velocidad fija"), K.K_DOWN, S, "coche", None, None, True),
    (tr("Repetir el último mensaje"), K.K_PERIOD, 0, "ambos", None, tr("Para repasar los anteriores, en este menú o en cualquier otro: LB y RB, o L1 y R1."), False),
    (tr("Ir al primer mensaje del historial"), K.K_PAGEUP, C, "ambos", None, tr("Desde ahí, LB y RB, o L1 y R1, dentro de cualquier menú, siguen por el historial."), False),
    (tr("Ir al último mensaje del historial"), K.K_PAGEDOWN, C, "ambos", None, None, False),
    (tr("Mensaje anterior de los jugadores y del servidor"), K.K_PAGEUP, S, "ambos", "online", tr("Solo el chat, los avisos del servidor y quién entra y sale, aparte del resto de mensajes. Con el teclado, Mayúsculas y el punto dicen el último."), True),
    (tr("Mensaje siguiente de los jugadores y del servidor"), K.K_PAGEDOWN, S, "ambos", "online", None, True),
    (tr("Cambiar entre conducción asistida y libre"), K.K_F2, 0, "ambos", None, None, False),
    (tr("Cambiar el movimiento a pie entre brújula y giros"), K.K_F3, 0, "ambos", None, None, False),
    (tr("Baliza sonora del GPS: ponerla o quitarla"), K.K_F4, 0, "ambos", None, None, False),
    (tr("Guardado rápido"), K.K_F5, 0, "ambos", None, tr("Fuera de las misiones."), False),
    (tr("Bajar la música"), K.K_F7, 0, "ambos", None, tr("Cada pulsación la baja un poco. El menú no se cierra."), True),
    (tr("Subir la música"), K.K_F8, 0, "ambos", None, tr("Cada pulsación la sube un poco. El menú no se cierra."), True),
    (tr("Callar un rato la música y el ambiente"), K.K_F7, C, "ambos", None, tr("Para oír bien una conversación. Opciones no cambia."), True),
    (tr("Devolver la música y el ambiente"), K.K_F8, C, "ambos", None, None, True),
    (tr("Pregúntale al juego"), K.K_F1, S, "ambos", None, tr("Escribes lo que quieres saber y el juego lo busca en la ayuda."), False),
    (tr("Poner una marca en el registro de la sesión"), K.K_F12, 0, "ambos", None, tr("Para cuando notes algo raro: quien revise el registro sabrá en qué momento fue."), False),
    # al final, para que la R, el punto y la coma sin Alt sigan encontrando antes lo suyo (aquí solo se mira Mayúsculas y Control)
    (tr("Volver a la emisora anterior"), K.K_r, pygame.KMOD_ALT, "ambos", "radio", tr("En la radio del vehículo o en el reproductor con auriculares puesto."), True),
    (tr("Mi música: canción siguiente"), K.K_PERIOD, pygame.KMOD_ALT, "ambos", "radio", tr("Cuando suena Mi música en la radio del vehículo o en los auriculares. El menú no se cierra."), True),
    (tr("Mi música: canción anterior"), K.K_COMMA, pygame.KMOD_ALT, "ambos", "radio", None, True),
]
# Lo que sale en la ayuda de teclas y no necesita botón, con el porqué. Lo vigila una prueba: una tecla nueva tiene que
# tener botón, combinación o sitio en el menú de acciones, o estar aquí con su razón.
SIN_BOTON = {
    "Números del 1 al 9": tr("las armas se eligen con arma siguiente y arma anterior, o en la lista de armas"),
    "Re Pág y Av Pág": tr("los mensajes anteriores se repasan con LB y RB, o L1 y R1, dentro de cualquier menú, también en el de acciones"),
    "Frenada automática": tr("no es una tecla: es una ayuda de la conducción asistida"),
    "Control F1": tr("el modo para aprender las teclas es del teclado; con mando, la ayuda de teclas y botones dice lo que hace cada botón"),
    "Helicóptero": tr("no es una tecla: explica cómo se pilota. La altura va en la palanca derecha, a los lados, y la travesía tiene sus propios botones"),
    "En el mar": tr("no es una tecla: explica cómo se llevan los barcos"),
    "Rampas": tr("no es una tecla: explica cómo se hacen los saltos con rampa, que se hacen acelerando"),
    "En caída libre": tr("no es una tecla: explica el paracaídas, que se abre con el botón de interactuar y se dirige con la palanca izquierda"),
}
# Teclas de la ayuda general que solo valen a pie, con el porqué: no hace falta que estén en el mando al volante.
SOLO_A_PIE = {"Mayúsculas F": tr("al volante esa tecla te baja del vehículo; sacar a otro jugador del suyo se hace a pie")}
# En las pantallas que se recorren, teclas que con el mando llegan como otra: la C de la cesta es X o Cuadrado, que allí es Tabulador.
ALIAS_PANTALLA = {K.K_c: K.K_TAB}


def _condicion(p, cual):
    """¿Tiene sentido ofrecer ahora esa acción del menú de acciones?"""
    j = p.j
    if cual == "policia":
        return bool(p.de_servicio()) or bool(getattr(p, "caza_obj", None))      # de servicio, o con quien buscas por una recompensa a la vista
    if cual == "sin_placa":
        return not p.de_servicio()
    if cual == "servidor":
        return bool(getattr(p, "en_servidor", False))
    if cual == "online":
        return bool(p.online_activo())
    if cual == "adultos":
        return bool(p.modo_adulto())
    if cual == "perro":
        return bool(j.perro)
    if cual == "libre":
        return not p.modo_asistido()
    if cual == "paracaidas":
        return bool(getattr(p, "caida", None)) or (bool(j.veh and j.veh.modelo.get("vuela")) and j.paracaidas > 0)
    if cual == "ventanillas":
        from . import ventanillas
        return ventanillas.tiene(p)
    if cual == "radio":
        return p.sis.radio_propia.suena()
    if cual == "mar_o_sirena":
        return p.mundo.tipo == "mar" or bool(j.veh and j.veh.modelo.get("sirena"))
    return True


def acciones_de(p):
    """Las entradas del menú de acciones que valen ahora mismo: según vayas a pie o en un vehículo, y según lo que haya."""
    ctx = "coche" if p.j.veh else "pie"
    out = []
    for e in MENU_ACCIONES:
        try:
            vale = e[3] in ("ambos", ctx) and _condicion(p, e[4])
        except Exception:
            vale = e[3] in ("ambos", ctx)
        if vale:
            out.append(e)
    return out


def menu_acciones(app):
    """El menú de acciones del mando: cada cosa que con el teclado es una tecla y en el mando no tiene botón."""
    p = app.pila[-1]

    def hacer(key, mod, queda):
        def f():
            if queda:                                            # el menú sigue abierto: la tecla va derecha a la partida
                p.tecla(_Ev(key, mod))
                return
            app.cerrar(menu)
            app.evento_tecla(_Ev(key, mod))
            app.teclas.discard(key)
        return f
    ops = [Opcion(frase, hacer(key, mod, queda), ayuda=ayuda) for frase, key, mod, _, _, ayuda, queda in acciones_de(p)]
    menu = Menu(app, tr("Acciones"), ops, intro=tr("Lo que no tiene botón propio en el mando"))
    app.abrir(menu)


class Mando:
    ZONA = 0.35

    def __init__(self, app):
        self.app = app
        self.ctrl = None
        self.modulo = None
        self.tipo = "xbox"
        self.nombre = ""
        self.simulado = False
        self.ejes = {"lx": 0.0, "ly": 0.0, "rx": 0.0, "ry": 0.0, "lt": 0.0, "rt": 0.0}
        self.pulsados = set()
        self.mis_teclas = set()
        self.flick = {}             # estado de los «toques» de palanca
        self._combinar_pendiente = False     # el botón de combinar está pulsado y aún no se sabe si es para una combinación
        self._combinar_usado = False
        self._de_combo = set()               # botones pulsados como segunda función: no cuentan como la primera hasta soltarlos
        self.t_rep = 0.0
        self.rep_tecla = None
        # Una fuente funcional externa (por ejemplo, un arrastre ya reconocido) puede
        # usar la palanca izquierda sin fingir que hay un mando físico conectado.
        self._virtual_activo = False
        self._virtual_ejes = {"lx": 0.0, "ly": 0.0}
        self._virtual_mis_teclas = set()
        self._virtual_flick = {}
        self._virtual_rep_tecla = None
        self._virtual_t_rep = 0.0
        self.mapa = {c: dict(m) for c, m in POR_DEFECTO.items()}
        self._cargar_mapa()
        _ACTUAL[0] = self
        try:
            from pygame._sdl2 import controller
            controller.init()
            self.modulo = controller
            for i in range(controller.get_count()):
                if controller.is_controller(i):
                    self.conectar(i, anunciar=False)
                    break
        except Exception:
            self.modulo = None

    # ------------------------------------------------------------ asignación
    def _archivo(self):
        propio = rutas.archivo_config("mando")
        if not os.path.exists(propio):                    # botones guardados con la otra forma
            base = os.path.splitext(propio)[0]
            for ext in (".json", rutas.EXT_CONFIG):
                if os.path.exists(base + ext) and not getattr(self, "_guardando", False):
                    return base + ext
        return propio

    def _cargar_mapa(self):
        try:
            from . import cifrado
            d = cifrado.leer_json(self._archivo())
            for c in self.mapa:
                for b, a in d.get(c, {}).items():
                    if b in ORDEN_BOTONES and a in ACCIONES:
                        self.mapa[c][b] = a
        except (OSError, ValueError):
            pass

    def guardar_mapa(self):
        if self.app.pruebas:
            return
        try:
            from . import cifrado
            cifrado.escribir_json(rutas.archivo_config("mando"), self.mapa, sangria=2)
        except OSError:
            pass

    def restablecer(self):
        self.mapa = {c: dict(m) for c, m in POR_DEFECTO.items()}
        self.guardar_mapa()

    def textos(self, texto):
        """Con un mando conectado, y si la opción está puesta, las teclas que nombra una frase se dicen como botones."""
        if not self.conectado or not self.app.cfg["mando_textos"]:
            return texto
        p = getattr(self.app, "partida", None)
        try:
            pant = self._tablas_textos()
            if pant is not None:                                 # en una pantalla aparte: sus botones (1.8.4)
                return textos_pantalla(texto, pant[0], self.nombres, pant[1])
            return textos_mando(texto, self.mapa, self.nombres, "coche" if p is not None and p.j.veh else "pie")
        except Exception:
            return texto

    def textos_fuera(self, texto):
        """Lo que se dice sin pasar por la partida (app.decir): en una pantalla aparte, o en un menú que lo pide, las teclas
        que nombra se dicen con los botones de allí. En lo demás, tal cual."""
        if not texto or not self.habla_botones():
            return texto
        try:
            pant = self._tablas_textos()
            return texto if pant is None else textos_pantalla(texto, pant[0], self.nombres, pant[1])
        except Exception:
            return texto

    def _respaldo_partida(self, key, mod, frase):
        p = getattr(self.app, "partida", None)
        ctx = "coche" if p is not None and p.j.veh else "pie"
        return _boton_de(self.mapa, key, mod, ctx, frase, self.nombres, con_menu=True)

    def _tablas_textos(self):
        """Las tablas de botones con que se dicen las teclas ahora: ([tablas por orden], respaldo), o None si lo que hay
        delante es la partida (eso lo hace textos_mando), un cuadro de texto, o un menú que no lo ha pedido."""
        from .partida import Partida
        pila = self.app.pila
        if not pila:
            return None
        cima = pila[-1]
        if getattr(cima, "teclas_crudas", False) or type(cima).__name__ in ("EntradaTexto", "Captura", "AprenderTeclas"):
            return None                                          # ahí se dicen letras sueltas: no son teclas
        i = len(pila) - 1
        while i >= 0 and isinstance(pila[i], (Menu, Dialogo)):
            i -= 1
        menu = cima if i < len(pila) - 1 else None
        debajo = pila[i] if i >= 0 else None
        propia = getattr(menu, "botones_mando", None) if menu is not None else None
        if debajo is None or isinstance(debajo, Partida):
            if menu is None or not getattr(menu, "textos_mando", False):
                return None
            return [propia or MENU], (self._respaldo_partida if debajo is not None else None)
        if getattr(debajo, "teclas_crudas", False) or type(debajo).__name__ in ("EntradaTexto", "Captura", "AprenderTeclas"):
            return None
        pantalla = getattr(debajo, "botones_mando", None) or PANTALLA
        return ([propia or MENU, pantalla] if menu is not None else [pantalla]), None

    def lineas_teclas(self, lineas, tablas=None, sin_boton=None):
        """Una lista de teclas de una pantalla [(tecla, qué hace)], leída: con mando y la opción puesta, cada tecla con el
        botón que la hace allí. Si una no tiene botón, sin_boton dice dónde está («en el menú del taller»)."""
        habla = self.habla_botones()
        if habla and tablas is None:
            pant = self._tablas_textos()
            tablas = pant[0][-1:] if pant is not None else [PANTALLA]       # los de la pantalla, aunque se lea desde su menú
        if isinstance(tablas, dict):
            tablas = [tablas]
        out = []
        for tecla, que in lineas:
            if habla:
                nueva = nombre_tecla_mando(tecla, tablas, self.nombres)
                if nueva == tecla and sin_boton and _tecla_suelta(tecla) is not None:
                    nueva = sin_boton(tecla) if callable(sin_boton) else sin_boton.format(tecla=tecla)
                tecla = nueva
            out.append(f"{tecla}: {que}")
        return ". ".join(out) + "."

    def nombre_boton(self, b):
        return NOMBRES[self.nombres].get(b, b)

    def habla_botones(self):
        """¿Hay que decir botones en vez de teclas? Con un mando conectado y la opción puesta."""
        return self.conectado and bool(self.app.cfg["mando_textos"])

    def boton_pantalla(self, key, tecla, tabla=None):
        """Cómo se dice, en una pantalla del juego, la tecla que hace algo: su nombre o, jugando con mando, el botón
        que hace lo mismo allí, con el nombre de ese mando («el botón X», «el botón Cuadrado»)."""
        if self.habla_botones():
            tabla = tabla or (getattr(self.app.pila[-1], "botones_mando", None) if self.app.pila else None) or PANTALLA
            b = boton_de_tabla(tabla, *(key if isinstance(key, tuple) else (key, 0)), tipo=self.tipo)
            if b is not None:
                return _frase_boton(self.nombres, b)
        return tecla

    @property
    def nombres(self):
        """Con qué nombres se dicen los botones: la nomenclatura elegida en Opciones, Mando, o la del mando detectado."""
        try:
            n = self.app.cfg["mando_nombres"]
        except (KeyError, AttributeError, TypeError):
            n = "auto"
        return n if n in NOMBRES else self.tipo if self.tipo in NOMBRES else "xbox"

    # --------------------------------------------------------------- conexión
    @property
    def conectado(self):
        return self.simulado or self.ctrl is not None

    def conectar(self, indice, anunciar=True):
        if self.modulo is None or self.ctrl is not None:
            return
        try:
            self.ctrl = self.modulo.Controller(indice)
            self.nombre = str(self.ctrl.name or "mando")
        except Exception:
            self.ctrl = None
            return
        n = self.nombre.lower()
        self.tipo = "ps" if any(x in n for x in ("ps3", "ps4", "ps5", "dualshock", "dualsense", "playstation", "sony", tr("wireless controller"))) else \
            "nintendo" if any(x in n for x in ("nintendo", "switch", "joy-con", "pro controller")) else "xbox"
        if anunciar:
            self.app.son("notificacion")
            b = next((b for b in ORDEN_BOTONES if self.mapa["pie_combo"].get(b) == "menu_acciones"), None)
            self.app.decir(tr('Mando conectado: {nombre}. En cualquier momento, la ayuda dice qué hace cada botón.').format(nombre=(self.nombre))
                           + (tr(' Lo que no tiene botón propio está en el menú de acciones: {_frase}.').format(_frase=(_frase(self.nombres, '+' + b))) if b else "")
                           + " " + self.nomenclatura_txt())

    def nomenclatura_txt(self):
        """Qué nombres se usan para los botones, y dónde se cambian."""
        try:
            elegida = self.app.cfg["mando_nombres"]
        except (KeyError, AttributeError, TypeError):
            elegida = "auto"
        if elegida in NOMENCLATURAS and elegida != "auto":
            nom = NOMENCLATURAS[elegida]
        else:
            nom = tr("como en {mando}, según el mando detectado").format(mando=NOMENCLATURAS.get(self.nombres, self.nombres))
        return tr("Nombres de los botones: {nom}. Se cambian en Opciones, Mando, Nombres de los botones del mando.").format(nom=nom)

    def desconectar(self, anunciar=True):
        if self.ctrl is None:
            return
        self.ctrl = None
        self._soltar_todo()
        if anunciar:
            self.app.son("menu_atras")
            self.app.decir(tr("Mando desconectado. Puedes seguir con el teclado."))

    def _soltar_todo(self):
        for k in self.mis_teclas:
            self.app.teclas.discard(k)
        self.mis_teclas.clear()
        self.pulsados.clear()
        for e in self.ejes:
            self.ejes[e] = 0.0
        self.flick.clear()

    # --------------------------------------------------------------- vibración
    def vibrar(self, grave, agudo, ms):
        if not self.app.cfg["mando_vibracion"] or self.ctrl is None:
            return
        try:
            f = max(0.2, min(1.0, float(self.app.cfg["vibracion_fuerza"])))
            self.ctrl.rumble(max(0.0, min(1.0, grave * f)), max(0.0, min(1.0, agudo * f)), int(ms))
        except Exception:
            pass

    # ---------------------------------------------------------------- contexto
    def contexto(self):
        from .partida import Partida
        if not self.app.pila:
            return "menu"
        cima = self.app.pila[-1]
        if isinstance(cima, Partida):
            return "coche" if cima.j.veh else "pie"
        if isinstance(cima, (Menu, Dialogo)):
            return "menu"
        return "pantalla"

    def tecla_funcional(self, key, mod=0, mantener=False):
        """Despacha una tecla ya funcional, sin reaplicar el mapa físico; `mantener` la deja en `app.teclas`."""
        self.app.evento_tecla(_Ev(key, mod))
        if not mantener:
            self.app.teclas.discard(key)

    def _tecla(self, key, mod=0):
        self.tecla_funcional(key, mod)

    # ------------------------------------------------------------------ eventos
    def evento(self, ev):
        """Procesa un evento de pygame. Devuelve True si era del mando."""
        t = ev.type
        if t == pygame.CONTROLLERDEVICEADDED:
            self.conectar(ev.device_index)
        elif t == pygame.CONTROLLERDEVICEREMOVED:
            self.desconectar()
        elif t == pygame.CONTROLLERBUTTONDOWN:
            self.boton(BOTONES_SDL.get(ev.button), True)
        elif t == pygame.CONTROLLERBUTTONUP:
            self.boton(BOTONES_SDL.get(ev.button), False)
        elif t == pygame.CONTROLLERAXISMOTION:
            self.eje(EJES_SDL.get(ev.axis), ev.value / 32767.0)
        else:
            return False
        return True

    def eje(self, nombre, valor):
        if nombre not in self.ejes:
            return
        valor = max(-1.0, min(1.0, valor))
        antes = self.ejes[nombre]
        self.ejes[nombre] = valor
        if nombre in ("lt", "rt"):              # los gatillos se tratan como botones
            if antes < 0.3 <= valor:
                self.boton(nombre, True)
            elif antes >= 0.15 > valor:
                self.boton(nombre, False)

    def boton(self, b, abajo):
        if b is None:
            return
        ctx = self.contexto()
        if not abajo:
            self.pulsados.discard(b)
            self._de_combo.discard(b)
            if b == COMBINAR and self._combinar_pendiente:
                # Soltado sin haber pulsado nada más: hace lo suyo. Si entre medias se usó para una combinación, nada.
                self._combinar_pendiente = False
                if ctx in ("pie", "coche") and not self._combinar_usado:
                    self._accion(self.mapa[ctx].get(b, "nada"), ctx)
            return
        self.pulsados.add(b)
        if ctx in ("pie", "coche"):
            if b == COMBINAR:
                self._combinar_pendiente, self._combinar_usado = True, False
                return
            if COMBINAR in self.pulsados and self._combinar_pendiente:
                self._combinar_usado = True
                self._de_combo.add(b)                            # mientras siga pulsado no cuenta como su función normal
                self._accion(self.mapa[ctx + "_combo"].get(b, "nada"), ctx)
                return
        if ctx == "menu":
            k = (getattr(self.app.pila[-1], "botones_mando", None) or MENU).get(b)     # un menú puede traer los suyos, como la lista de lugares
            if k:
                self._tecla(*_tm(k))
            return
        if ctx == "pantalla":
            k = (getattr(self.app.pila[-1], "botones_mando", None) or PANTALLA).get(b)          # una pantalla puede traer sus propios botones, como la cabina del tren
            if k:
                self._tecla(*_tm(k))                             # una tecla, o (tecla, modificador)
            return
        self._accion(self.mapa[ctx].get(b, "nada"), ctx)

    def _accion(self, accion, ctx):
        p = self.app.pila[-1]
        if accion == "menu_acciones":
            menu_acciones(self.app)
            return
        if ctx == "coche":
            if accion == "interactuar" and p.pesca:
                self._tecla(K.K_SPACE)              # con la caña echada, el botón de interactuar tira del sedal
                return
            if accion == "claxon" and p.j.veh and p.j.veh.modelo.get("sirena"):
                accion = "especial"
            if accion == "recargar" and hasattr(p, "recargar"):     # al volante la R es la radio: el botón recarga de verdad
                p.recargar()
                return
        _, key, mod, _ = ACCIONES[accion]
        if key is not None:
            self.app.evento_tecla(_Ev(key, mod))
            self.app.teclas.discard(key)

    # ------------------------------------------------------------- por fotograma
    def _toque(self, clave, valor, tecla_neg, tecla_pos, umbral=0.6, flick=None):
        """Convierte un movimiento de palanca en una sola pulsación (hasta que vuelve al centro)."""
        flick = self.flick if flick is None else flick
        est = flick.get(clave, 0)
        nuevo = -1 if valor <= -umbral else 1 if valor >= umbral else 0 if abs(valor) < 0.3 else est
        if nuevo != est:
            flick[clave] = nuevo
            if nuevo:
                self._tecla(tecla_neg if nuevo < 0 else tecla_pos)
            return nuevo
        return 0

    def palanca_virtual(self, x, y, activa=True):
        """Aporta la palanca izquierda de una entrada funcional externa; `y` positivo es arriba.

        No cambia `conectado` ni toca los ejes del mando físico. `actualizar()` aplica después
        exactamente la misma lógica contextual que a la palanca izquierda real.
        """
        x, y = float(x), float(y)
        if not math.isfinite(x) or not math.isfinite(y):
            raise ValueError("La palanca virtual exige coordenadas finitas")
        if not activa:
            self.soltar_palanca_virtual()
            return
        self._virtual_activo = True
        self._virtual_ejes["lx"] = max(-1.0, min(1.0, x))
        self._virtual_ejes["ly"] = max(-1.0, min(1.0, -y))

    def soltar_palanca_virtual(self):
        """Retira las teclas de la fuente virtual sin soltar las del mando físico."""
        for k in self._virtual_mis_teclas - self.mis_teclas:
            self.app.teclas.discard(k)
        self._virtual_mis_teclas.clear()
        self._virtual_flick.clear()
        self._virtual_rep_tecla = None
        self._virtual_t_rep = 0.0
        self._virtual_activo = False
        self._virtual_ejes["lx"] = self._virtual_ejes["ly"] = 0.0

    def actualizar(self, dt):
        if self.conectado:
            self.mis_teclas, self.flick, self.rep_tecla, self.t_rep = self._actualizar_fuente(
                dt, self.ejes, self.pulsados, self.mis_teclas, self.flick, self.rep_tecla, self.t_rep,
                self._virtual_mis_teclas, True)
        if self._virtual_activo:
            (self._virtual_mis_teclas, self._virtual_flick, self._virtual_rep_tecla,
             self._virtual_t_rep) = self._actualizar_fuente(
                dt, self._virtual_ejes, (), self._virtual_mis_teclas, self._virtual_flick,
                self._virtual_rep_tecla, self._virtual_t_rep, self.mis_teclas, False)

    def _actualizar_fuente(self, dt, ejes, pulsados, mis_teclas, flick, rep_tecla, t_rep, otras_teclas, completo):
        """Núcleo común de `actualizar`: una palanca real o virtual, con estado independiente."""
        app = self.app
        ctx = self.contexto()
        lx, ly = ejes["lx"], -ejes["ly"]                         # arriba positivo
        rx, ry = (ejes["rx"], -ejes["ry"]) if completo else (0.0, 0.0)
        quiero = set()
        if ctx in ("menu", "pantalla"):
            # palanca izquierda como cruceta, con repetición al mantenerla
            d = None
            if abs(ly) >= 0.6 and abs(ly) >= abs(lx):
                d = K.K_UP if ly > 0 else K.K_DOWN
            elif abs(lx) >= 0.6:
                d = K.K_RIGHT if lx > 0 else K.K_LEFT
            if d is None:
                rep_tecla = None
            elif d != rep_tecla:
                rep_tecla = d
                t_rep = 0.45
                self._tecla(d)
            else:
                t_rep -= dt
                if t_rep <= 0 and d in (K.K_UP, K.K_DOWN):
                    t_rep = 0.14
                    self._tecla(d)
        elif ctx == "pie":
            p = app.pila[-1]
            mag = math.hypot(lx, ly)
            if p.cfg["movimiento"] == "brujula":
                if mag >= self.ZONA:
                    ang = math.degrees(math.atan2(lx, ly)) % 360
                    sector = int((ang + 22.5) // 45) % 8
                    if sector in (7, 0, 1):
                        quiero.add(K.K_UP)
                    if sector in (1, 2, 3):
                        quiero.add(K.K_RIGHT)
                    if sector in (3, 4, 5):
                        quiero.add(K.K_DOWN)
                    if sector in (5, 6, 7):
                        quiero.add(K.K_LEFT)
            else:
                if ly >= self.ZONA:
                    quiero.add(K.K_UP)
                elif ly <= -self.ZONA:
                    quiero.add(K.K_DOWN)
                self._toque("giro", lx, K.K_LEFT, K.K_RIGHT, flick=flick)
            if mag >= 0.92:
                quiero.add(K.K_LSHIFT)
            if completo:
                # palanca derecha: escáner direccional
                if abs(ry) >= abs(rx):
                    self._toque("ry", ry, K.K_s, K.K_w, flick=flick)
                    self._toque("rx", 0.0, K.K_a, K.K_d, flick=flick)
                else:
                    self._toque("rx", rx, K.K_a, K.K_d, flick=flick)
                    self._toque("ry", 0.0, K.K_s, K.K_w, flick=flick)
        elif ctx == "coche":
            p = app.pila[-1]
            if p.modo_asistido():
                self._toque("lx", lx, K.K_LEFT, K.K_RIGHT, flick=flick)
            else:
                if lx <= -self.ZONA:
                    quiero.add(K.K_LEFT)
                elif lx >= self.ZONA:
                    quiero.add(K.K_RIGHT)
            if completo:
                if rx <= -0.5:
                    quiero.add(K.K_a)
                elif rx >= 0.5:
                    quiero.add(K.K_d)
                if abs(ry) > abs(rx):
                    self._toque("vry", ry, K.K_p, K.K_r, flick=flick)
            # palanca izquierda arriba, de un toque: el nitro (issue 58)
            est = flick.get("nitro", 0)
            nuevo = 1 if ly >= 0.8 and ly > abs(lx) else 0 if ly < 0.3 else est
            if nuevo != est:
                flick["nitro"] = nuevo
                if nuevo:
                    self._tecla(K.K_s)
        # botones que se mantienen (acelerar, frenar, disparar...)
        if completo and ctx in ("pie", "coche"):
            for b in pulsados:
                if b in self._de_combo or (b == COMBINAR and self._combinar_pendiente):
                    continue
                accion = self.mapa[ctx].get(b, "nada")
                _, key, mod, mantener = ACCIONES[accion]
                if mantener and key is not None:
                    quiero.add(key)
        for k in mis_teclas - quiero:
            if k not in otras_teclas:
                app.teclas.discard(k)
        for k in quiero:
            app.teclas.add(k)
        return quiero, flick, rep_tecla, t_rep

    # -------------------------------------------------------------------- ayuda
    def lineas_ayuda(self, contextos=("pie", "coche", "menu")):
        titulos = {"pie": tr("Mando, a pie"), "coche": tr("Mando, al volante"), "menu": tr("Mando")}
        out = []
        for c in contextos:
            if c in self.mapa:
                for b in ORDEN_BOTONES:
                    a = self.mapa[c].get(b, "nada")
                    if a != "nada":
                        out.append(f"{titulos[c]}. {self.nombre_boton(b).capitalize()}: {ACCIONES[a][0]}.")
            for linea in PALANCAS_AYUDA.get(c, []):
                out.append(f"{titulos[c]}. {rellenar(linea)}.")             # con la nomenclatura de ahora (1.8.4)
            if c + "_combo" in self.mapa:
                mod = self.nombre_boton(COMBINAR).capitalize()
                vistas = set()
                for b in ORDEN_BOTONES:
                    a = self.mapa[c + "_combo"].get(b, "nada")
                    if a != "nada" and b != COMBINAR and (a, b in ("touchpad", "misc")) not in vistas:
                        vistas.add((a, b in ("touchpad", "misc")))
                        out.append(tr('{v}. {mod}, mantenido, más {nombre_boton}: {v2}.').format(v=(titulos[c]), mod=(mod), nombre_boton=(self.nombre_boton(b)), v2=(ACCIONES[a][0])))
        return out


class _Ev:
    def __init__(self, key, mod=0):
        self.key = key
        self.mod = mod
        self.unicode = ""
        self.mando = True                # viene del mando: no pasa por el cambio de teclas del teclado, y en un cuadro de texto mueve la rueda de letras


# ------------------------------------------------------------- las teclas, dichas como botones
# Con un mando conectado, lo que el juego cuenta («pulsa Q para fijarlo») se dice con el botón que hace eso mismo.
_TECLAS_TXT = {"intro": K.K_RETURN, "espacio": K.K_SPACE, "tabulador": K.K_TAB, "escape": K.K_ESCAPE, "f1": K.K_F1, "f9": K.K_F9,
               "coma": K.K_COMMA, "control": K.K_LCTRL,
               "enter": K.K_RETURN, "space": K.K_SPACE, "tab": K.K_TAB, "comma": K.K_COMMA}         # sus nombres en inglés
# Cuando una tecla hace dos cosas, según vayas a pie o en un vehículo, la frase dice cuál de las dos es.
_PISTAS = {"freno_mano": r"freno\sde\smano|handbrake", "atacar": "dispar|atac|golpe|pega|shoot|fire|attack|hit|strike|punch",
           "recargar": "recarg|reload", "radio": "emisora|radio|station", "claxon": "claxon|pita|horn|honk",
           "gritar": "grit|shout|yell", "media_vuelta": r"media\svuelta|u-turn|turn\saround", "paseo": "camina|pasea|paseo|walk|stroll",
           "trabajo": "trabajo|turno|servicio|work|shift|duty", "hablar": "habl|hábl|charl|convers|talk|chat", "interactuar": ""}
_BOTON_SOLO = ("a", "b", "x", "y", "lb", "rb")


def _frase_boton(tipo, b):
    """«el botón A», «el gatillo derecho», «la cruceta arriba»: el botón, con su artículo."""
    n = NOMBRES[tipo].get(b, b)
    el, la = ("", "") if _sin_articulos() else (tr("el "), tr("la "))   # en polaco, ruso, chino o vietnamita no hay artículos
    if tipo == "posicion" and b not in ("arriba", "abajo", "izquierda", "derecha", "l3", "r3"):
        return el + n                                            # «el botón de acción inferior», «el gatillo izquierdo»
    if b in ("lt", "rt"):
        return (el + n) if tipo == "xbox" else tr("el botón {n}").format(n=n)
    if b in ("arriba", "abajo", "izquierda", "derecha"):
        return la + n
    if b in ("l3", "r3"):
        return tr("la palanca izquierda pulsada") if b == "l3" else tr("la palanca derecha pulsada")
    if b in ("back", "start", "misc", "guide"):
        return el + n
    if b == "touchpad":
        return tr("el panel táctil")
    return tr("el botón {n}").format(n=n)


def _sin_articulos():
    """Si el idioma dice los botones sin artículo («кнопка A», no «el botón A»): el polaco y los que lo dicen en su
    mando_teclas.json con "sin_articulos"."""
    if _pl():
        return True
    m = _motor_idioma()
    return bool(m is not None and m.d.get("sin_articulos"))


def _en_menu_acciones(mapa, key, mod, contexto):
    """Si esa tecla (con su modificador) está en el menú de acciones, «menu:entrada:botón que lo abre». None si no."""
    m = S | C | K.KMOD_ALT                                        # Alt R, Alt punto y Alt coma: la radio, solo en este menú
    i = next((n for n, e in enumerate(MENU_ACCIONES) if e[1] == key and (e[2] & m) == (mod & m) and e[3] in ("ambos", contexto)), None)
    if i is None:
        return None
    b = next((b for b in ORDEN_BOTONES if mapa.get(contexto, {}).get(b) == "menu_acciones"), None)
    if b is None:
        b = next(("+" + b for b in ORDEN_BOTONES if b != COMBINAR and mapa.get(contexto + "_combo", {}).get(b) == "menu_acciones"), None)
    return None if b is None else f"menu:{i}:{b}"


def _boton_de(mapa, key, mod, contexto, frase, tipo, con_menu=False):
    """El botón que hace lo mismo que esa tecla. None si ninguno, o si no se sabe cuál de sus dos usos es.
    Con con_menu, lo que solo está en el menú de acciones (Control G, Mayúsculas O) se dice con su entrada de ese menú."""
    acciones = [a for a, d in ACCIONES.items() if d[1] == key and (d[2] & (S | C)) == (mod & (S | C)) and a != "nada" and not mod & K.KMOD_ALT]
    if not acciones:
        return _en_menu_acciones(mapa, key, mod, contexto) if con_menu else None
    if len(acciones) > 1:
        f = frase.lower()
        pistas = _pistas()                                       # en polaco, con sus palabras; en los demás idiomas, como siempre
        con_pista = [a for a in acciones if pistas.get(a) and __import__("re").search(pistas[a], f)]
        if len(con_pista) == 1:
            acciones = con_pista
    orden = [contexto, "coche" if contexto == "pie" else "pie"] if len(acciones) == 1 else [contexto]
    for c in orden:
        for b in ORDEN_BOTONES:
            if mapa.get(c, {}).get(b) in acciones:
                return b
        if c == contexto:                                        # sin botón propio, su combinación: «+botón»
            for b in ORDEN_BOTONES:
                if b != COMBINAR and not (b == "touchpad" and tipo == "xbox") and mapa.get(c + "_combo", {}).get(b) in acciones:
                    return "+" + b
    return None


def _frase(tipo, b):
    """Un botón o una combinación («+botón»), dichos con su artículo. «menu:entrada:botón» es una entrada del menú de acciones."""
    if b.startswith("menu:"):
        _, i, abre = b.split(":", 2)
        return tr("«{op}», en el menú de acciones ({abre})").format(op=MENU_ACCIONES[int(i)][0], abre=_frase(tipo, abre))
    if b.startswith("+"):
        return tr('{_frase_boton} mantenido más {_frase_boton2}').format(_frase_boton=(_frase_boton(tipo, COMBINAR)), _frase_boton2=(_frase_boton(tipo, b[1:])))
    return _frase_boton(tipo, b)


def textos_mando(texto, mapa, tipo="xbox", contexto="pie"):
    """Cambia en una frase las teclas por los botones del mando que hacen lo mismo. Lo que no tiene botón se deja como está,
    porque el teclado sigue funcionando con el mando conectado."""
    import re
    if not texto or not isinstance(texto, str):
        return texto
    if not i18n.es_origen():
        return _textos_mando_en(texto, mapa, tipo, contexto)

    def una_frase(frase):
        def tecla_de(nombre):
            n = nombre.lower()
            if n in _TECLAS_TXT:
                return _TECLAS_TXT[n]
            if len(n) == 1 and n.isalpha():
                return getattr(K, "K_" + n, None)
            return None

        def cambia(m):
            verbo, mayus, nombre = m.group("verbo"), m.group("mayus"), m.group("tecla")
            key = tecla_de(nombre)
            if key is None:
                return m.group(0)
            b = _boton_de(mapa, key, (C if mayus.startswith("Control") else S) if mayus else 0, contexto, frase, tipo, con_menu=True)
            if b is None:
                return m.group(0)
            return f"{verbo} {_frase(tipo, b)}"

        # «pulsa Q», «con la X», «con la tecla J», «Pulsa Mayúsculas Y», «tecla M», «con Control G» (que no es Control y luego G)
        frase = re.sub(r"(?P<verbo>\b(?:[Pp]uls(?:a|ar|as|ando|es|ada)|[Cc]on|[Uu]sa|[Mm]antén(?: pulsad[ao])?|[Tt]oca))"
                       r" (?:(?:la|el) )?(?:tecla )?(?P<mayus>(?:Mayúsculas|Control)(?: más | ?\+ ?| )(?:la )?)?"
                       r"(?P<tecla>Intro|Espacio|Tabulador|Escape|Control|F1|F9|coma|[A-ZÑ])(?![\wáéíóúñ])", cambia, frase)

        def suelta(m):                                           # «pulsa Espacio para disparar y R para recargar»
            key = tecla_de(m.group("tecla"))
            b = _boton_de(mapa, key, 0, contexto, frase, tipo) if key is not None else None
            return m.group(0) if b is None else tr('{group} {_frase} para').format(group=(m.group(1)), _frase=(_frase(tipo, b)))
        frase = re.sub(r"(?<![\wáéíóúñ])(y|o|ni) (?:la )?(?P<tecla>Intro|Espacio|Tabulador|Escape|Control|[A-ZÑ]) para(?![\wáéíóúñ])", suelta, frase)

        def solo_tecla(m):                                       # «la tecla M abre el móvil»
            key = tecla_de(m.group("tecla"))
            b = _boton_de(mapa, key, 0, contexto, frase, tipo) if key is not None else None
            if b is None:
                return m.group(0)
            f = _frase(tipo, b)
            return f[0].upper() + f[1:] if m.group(0)[0].isupper() else f
        frase = re.sub(r"\b(?:[Ll]a|[Ee]l) tecla (?P<tecla>Intro|Espacio|Tabulador|Escape|Control|F1|F9|[A-ZÑ])(?![\wáéíóúñ])", solo_tecla, frase)

        def con_mod(m):                                          # «Control G lo recupera», «Mayúsculas O vuelve al objetivo»
            key = tecla_de(m.group("tecla"))
            b = _boton_de(mapa, key, C if m.group("mayus") == "Control" else S, contexto, frase, tipo, con_menu=True) if key is not None else None
            if b is None:
                return m.group(0)
            f = _frase(tipo, b)
            return f[0].upper() + f[1:] if m.start() == 0 else f
        frase = re.sub(r"(?<![\wáéíóúñ])(?P<mayus>Mayúsculas|Control)(?: más | ?\+ ?| )(?P<tecla>[A-ZÑ])(?![\wáéíóúñ])", con_mod, frase)
        # las flechas son la palanca izquierda; en un vehículo, arriba y abajo son los gatillos
        f = frase.lower()
        acel = next((b for b in ORDEN_BOTONES if mapa.get("coche", {}).get(b) == "acelerar"), None)
        fren = next((b for b in ORDEN_BOTONES if mapa.get("coche", {}).get(b) == "frenar"), None)
        if acel and re.search(r"aceler", f):
            frase = re.sub(r"\b(?:la )?flecha (?:de )?arriba\b", _frase_boton(tipo, acel), frase)
        if fren and re.search(tr(r"fren|marcha atrás"), f):
            frase = re.sub(r"\b(?:la )?flecha (?:de )?abajo\b", _frase_boton(tipo, fren), frase)
        frase = re.sub(r"\blas flechas izquierda y derecha\b", tr("la palanca izquierda a los lados"), frase)
        frase = re.sub(r"\b(?:la )?flecha (?:de )?arriba\b", tr("la palanca izquierda hacia delante"), frase)
        frase = re.sub(r"\b(?:la )?flecha (?:de )?abajo\b", tr("la palanca izquierda hacia atrás"), frase)
        frase = re.sub(r"\b[Ll]as flechas\b", lambda m: ("L" if m.group(0)[0] == "L" else "l") + tr("a palanca izquierda"), frase)
        frase = re.sub(r"\b([Cc])on flechas\b", tr(r"\1on la palanca izquierda"), frase)
        frase = re.sub(r"\b([Mm])antén Mayúsculas\b", lambda m: ("E" if m.group(1) == "M" else "e") + tr("mpuja a fondo la palanca izquierda"), frase)
        return frase

    return "".join(una_frase(t) for t in re.split(r"(?<=[.!?:;])(\s+)", texto))


def literal(t):
    """Un texto que va tal cual, sin traducir: las piezas inglesas con que se reconocen las teclas en inglés."""
    return t


# ------------------------------------------------- las teclas de una pantalla, dichas como botones (1.8.4)
# En las pantallas que se juegan aparte (el taller, las faenas, los minijuegos, las ceremonias...), cada botón manda la tecla
# que esa pantalla espera (su tabla botones_mando, o PANTALLA). Lo que la pantalla cuenta («pulsa la G», «tecla H», «Intro
# para cada paso», «N repite lo último») se dice con el botón que hace eso allí mismo.
_FLECHAS = {"arriba": K.K_UP, "abajo": K.K_DOWN, "izquierda": K.K_LEFT, "derecha": K.K_RIGHT}
_CRUCETA = {K.K_UP: "arriba", K.K_DOWN: "abajo", K.K_LEFT: "izquierda", K.K_RIGHT: "derecha"}


def _tm(v):
    """Lo que manda un botón en una tabla: una tecla, o (tecla, modificador)."""
    return (v[0], v[1]) if isinstance(v, tuple) else (v, 0)


def boton_de_tabla(tabla, key, mod=0, tipo="ps"):
    """El botón de una tabla de pantalla que manda esa tecla. Para las flechas, primero la cruceta; con un mando de Xbox,
    que no tiene panel táctil, el panel táctil el último. None si ninguno."""
    orden = ([_CRUCETA[key]] if key in _CRUCETA else []) + ORDEN_BOTONES
    if tipo in ("xbox", "nintendo"):
        orden = [b for b in orden if b != "touchpad"] + ["touchpad"]
    for b in orden:
        v = tabla.get(b)
        if v is not None and _tm(v) == (key, mod & (S | C)):
            return b
    return None


def _teclas_por_nombre():
    """Los nombres de las teclas, en el idioma del juego, con su tecla: para las listas de teclas de las pantallas."""
    d = {tr("Intro"): K.K_RETURN, tr("Tabulador"): K.K_TAB, tr("Escape"): K.K_ESCAPE, tr("Espacio"): K.K_SPACE, tr("Inicio"): K.K_HOME,
         tr("Fin"): K.K_END, tr("Retroceso"): K.K_BACKSPACE, tr("Suprimir"): K.K_DELETE, tr("Re Pág"): K.K_PAGEUP, tr("Av Pág"): K.K_PAGEDOWN,
         tr("Flecha arriba"): K.K_UP, tr("Flecha abajo"): K.K_DOWN, tr("Flecha izquierda"): K.K_LEFT, tr("Flecha derecha"): K.K_RIGHT}
    return {n.lower(): k for n, k in d.items()}


def _tecla_suelta(nombre):
    """Una tecla dicha por su nombre: «Intro», «la G», «F1», «4». None si no es una tecla."""
    n = nombre.strip()
    for art in (tr("la "), tr("el ")):
        if n.lower().startswith(art) and len(n) > len(art):
            n = n[len(art):]
            break
    low = n.lower()
    d = _teclas_por_nombre()
    if low in d:
        return d[low]
    if len(low) == 1 and (low.isalpha() and "a" <= low <= "z" or low.isdigit()):
        return getattr(K, "K_" + low, None)
    if low[:1] == "f" and low[1:].isdigit() and 1 <= int(low[1:]) <= 12:
        return K.K_F1 + int(low[1:]) - 1
    return None


def _busca(tablas, key, mod=0, tipo="ps"):
    for t in tablas:
        b = boton_de_tabla(t, key, mod, tipo)
        if b is None and mod == 0 and key in ALIAS_PANTALLA and not any(_tm(v)[0] == key for v in t.values()):
            b = boton_de_tabla(t, ALIAS_PANTALLA[key], 0, tipo)           # la C de la cesta es el Tabulador de la tienda
        if b is not None:
            return b
    return None


def _cruceta_entera(tablas, teclas):
    """¿Esas flechas son, todas, la cruceta en la primera tabla que las tiene?"""
    return all(_busca(tablas, k) == _CRUCETA[k] for k in teclas)


def nombre_tecla_mando(nombre, tablas, tipo="xbox"):
    """El nombre de una tecla de una lista de ayuda («Intro», «Flecha izquierda y flecha derecha», «Flechas», «4, ya
    montado»), dicho con los botones de esa pantalla. Lo que no tiene botón se deja como está."""
    import re
    if isinstance(tablas, dict):
        tablas = [tablas]
    n = nombre.strip()
    if n.lower() == tr("Flechas").lower() and _cruceta_entera(tablas, list(_CRUCETA)):
        return tr("La cruceta")
    if i18n.es_origen() or _motor_idioma() is not None:          # en español, y en los idiomas con sus datos, con todo lo que entienden las frases
        t = textos_pantalla(n, tablas, tipo, nombres=True)
        return t[:1].upper() + t[1:]
    partes = re.split(r"(\s*,\s*|\s+[^\W\d]{1,3}\s+)", n)
    out = []
    cambiado = False
    for i, parte in enumerate(partes):
        key = None if i % 2 else _tecla_suelta(parte)
        b = _busca(tablas, key, 0, tipo) if key is not None else None
        if b is None:
            out.append(parte)
        else:
            out.append(_frase_boton(tipo, b))
            cambiado = True
    r = "".join(out)
    return r[:1].upper() + r[1:] if cambiado else nombre


_NOMBRE_PANT = r"(?:Intro|Tabulador|Escape|Espacio|Inicio|Fin|Retroceso|Suprimir|Re Pág|Av Pág|F1[0-2]|F[1-9]|[A-ZÑ]|[0-9])"
_VERBO_PANT = r"(?:[Pp]uls(?:a|ar|as|ando|es|ada|ado|ándola|ándolo)|[Cc]on|[Uu]sa|[Uu]sando|[Mm]antén(?: pulsad[ao])?|[Tt]oca|[Dd]ale a)"
_DIR = r"(?:izquierda|derecha|arriba|abajo)"


def textos_pantalla(texto, tablas, tipo="xbox", respaldo=None, nombres=False):
    """Cambia en una frase las teclas por los botones que hacen lo mismo en esa pantalla (tablas: la de la pantalla, o
    varias por orden, como la de un menú abierto sobre ella). respaldo(tecla, mod, frase) da el botón de lo que no está en
    las tablas (la partida, debajo de un menú). Con nombres, el texto es el nombre de una tecla de una lista de ayuda."""
    import re
    if not texto or not isinstance(texto, str):
        return texto
    if isinstance(tablas, dict):
        tablas = [tablas]
    if not i18n.es_origen():                                     # los demás idiomas, con el motor de idiomas (1.8.4)
        m = _motor_idioma()
        return texto if m is None else m.pantalla(texto, tablas, tipo, respaldo, nombres)

    def una_frase(frase):
        def flechas(m):                                          # «las flechas izquierda y derecha», «Flechas», «con flechas»
            dirs = m.group("dirs") or ""
            teclas = [_FLECHAS[d] for d in re.findall(_DIR, dirs)] or list(_CRUCETA)
            if not _cruceta_entera(tablas, teclas):
                return m.group(0)
            cr = tr("la cruceta")
            if (m.group("art") or m.group("f"))[0].isupper():
                cr = cr[:1].upper() + cr[1:]
            return (m.group("con") or "") + cr + dirs
        frase = re.sub(r"(?P<con>\b[Cc]on )?(?P<art>\b[Ll]as )?\b(?P<f>[Ff])lechas(?P<dirs>(?: " + _DIR + r")(?:(?:, | y | e | o )" + _DIR + r")*)?\b", flechas, frase)

        def flecha(m):                                           # «la flecha arriba», «Flecha izquierda»
            b = _busca(tablas, _FLECHAS[m.group("d")], 0, tipo)
            if b is None:
                return m.group(0)
            f = _frase_boton(tipo, b)
            return f[:1].upper() + f[1:] if m.group(0)[0].isupper() else f
        frase = re.sub(r"(?:\b[Ll]a )?\b[Ff]lecha (?:de )?(?P<d>" + _DIR + r")\b", flecha, frase)

        def cambia(m):
            k, verbo, art, tec, mod_t = m.group("k"), m.group("verbo"), m.group("art"), m.group("tec"), m.group("mod")
            orig = m.group(0)
            con_algo = bool(verbo or art or tec or mod_t)
            key = _tecla_suelta(k)
            if key is None:
                return orig
            if len(k) == 1 and not nombres:
                if k.isdigit() and not (verbo or tec):
                    return orig                                  # «el 4 de mayo» no es una tecla; «con el 4», sí
                if not con_algo:                                 # una letra suelta: solo al empezar la frase o en una lista
                    antes = m.string[:m.start()]
                    vocal = k in "AEOUY" and not m.string[m.end():].startswith(",")      # «A la izquierda» no es una tecla; «A, la megafonía», sí
                    if vocal or not (antes.strip() == "" or re.search(r"(?:[.:;!?¿¡(]|,|\s[yoe])\s+$", antes)):
                        return orig
            if k in ("Inicio", "Fin") and not con_algo and not nombres and m.string[:m.start()].strip():      # «Inicio vuelve a la esquina», al empezar la frase
                return orig
            mod = 0
            if mod_t:
                mod = C if mod_t.startswith("Control") else S if mod_t.startswith("Mayúsculas") else pygame.KMOD_ALT
            b = _busca(tablas, key, mod, tipo)
            if b is None and respaldo is not None and (con_algo or nombres):
                b = respaldo(key, mod, frase)
            if b is None:
                return orig
            f = _frase(tipo, b)
            if verbo:
                if b in ("l3", "r3") and verbo.lower().startswith("puls"):        # «pulsa la palanca derecha, hundiéndola»
                    f = tr("la palanca izquierda, hundiéndola,") if b == "l3" else tr("la palanca derecha, hundiéndola,")
                return verbo + f
            return f[:1].upper() + f[1:] if not m.string[:m.start()].strip() else f      # en mayúscula solo al empezar la frase
        return re.sub(r"(?P<verbo>\b" + _VERBO_PANT + r" )?(?P<art>\b(?:[Ll]a|[Ee]l) )?(?P<tec>\b[Tt]ecla )?"
                      r"(?P<mod>\b(?:Mayúsculas|Control|Alt)(?: más| \+)? (?:la )?)?"
                      r"(?<![\w/+\-])(?P<k>" + _NOMBRE_PANT + r")(?![\wáéíóúüñÁÉÍÓÚÑ'’+/\-])", cambia, frase)

    return "".join(una_frase(t) for t in re.split(r"(?<=[.!?])(\s+)", texto))


def _textos_mando_en(texto, mapa, tipo="xbox", contexto="pie"):
    """Lo mismo que textos_mando, para las frases en inglés (y en cualquier idioma que diga las teclas como el inglés):
    «press Q», «with the X key», «Shift Y», «the up arrow»..."""
    import re
    TECLA = r"(?P<tecla>Enter|Space|Tab|Escape|Control|F1|F9|comma|[A-Z])"

    def tecla_de(nombre):
        n = nombre.lower()
        if n in _TECLAS_TXT:
            return _TECLAS_TXT[n]
        if len(n) == 1 and n.isalpha():
            return getattr(K, "K_" + n, None)
        return None

    def una_frase(frase):
        def cambia(m):
            key = tecla_de(m.group("tecla"))
            if key is None:
                return m.group(0)
            mayus = m.group("mayus") or ""
            b = _boton_de(mapa, key, (C if mayus.startswith(("Control", "Ctrl")) else S) if mayus else 0, contexto, frase, tipo, con_menu=True)
            return m.group(0) if b is None else f"{m.group('verbo')} {_frase(tipo, b)}"
        # «press Q», «with the X», «use the J key», «press Shift Y», «hold Control», «with Control G»
        frase = re.sub(r"(?P<verbo>\b(?:[Pp]ress(?:ing|es|ed)?|[Ww]ith|[Uu]se|[Hh]old(?:ing)?(?: down)?|[Tt]ap))"
                       r" (?:the )?(?P<mayus>(?:Shift|Control|Ctrl) (?:\+ |plus )?)?" + TECLA + r"(?: key)?(?![\w])", cambia, frase)

        def suelta(m):                                           # «press Space to shoot and R to reload»
            key = tecla_de(m.group("tecla"))
            b = _boton_de(mapa, key, 0, contexto, frase, tipo) if key is not None else None
            return m.group(0) if b is None else literal("{g} {f} to").format(g=m.group(1), f=_frase(tipo, b))
        frase = re.sub(r"(?<![\w])(and|or|nor) (?:the )?" + TECLA + r"(?: key)? to(?![\w])", suelta, frase)

        def solo_tecla(m):                                       # «the M key opens the phone»
            key = tecla_de(m.group("tecla"))
            b = _boton_de(mapa, key, 0, contexto, frase, tipo) if key is not None else None
            if b is None:
                return m.group(0)
            f = _frase(tipo, b)
            return f[0].upper() + f[1:] if m.group(0)[0].isupper() else f
        frase = re.sub(literal(r"\b[Tt]he ") + TECLA + literal(r" key\b"), solo_tecla, frase)
        f = frase.lower()
        acel = next((b for b in ORDEN_BOTONES if mapa.get("coche", {}).get(b) == "acelerar"), None)
        fren = next((b for b in ORDEN_BOTONES if mapa.get("coche", {}).get(b) == "frenar"), None)
        arriba = r"\b(?:the )?[Uu]p [Aa]rrow\b"
        abajo = r"\b(?:the )?[Dd]own [Aa]rrow\b"
        if acel and re.search(r"accelerat", f):
            frase = re.sub(arriba, _frase_boton(tipo, acel), frase)
        if fren and re.search(r"brak|revers", f):
            frase = re.sub(abajo, _frase_boton(tipo, fren), frase)
        frase = re.sub(r"\b(?:the )?[Ll]eft and [Rr]ight [Aa]rrows\b", tr("la palanca izquierda a los lados"), frase)
        frase = re.sub(arriba, tr("la palanca izquierda hacia delante"), frase)
        frase = re.sub(abajo, tr("la palanca izquierda hacia atrás"), frase)
        frase = re.sub(r"\b[Tt]he arrow(?: key)?s\b|\b[Tt]he arrows\b", lambda m: ("T" if m.group(0)[0] == "T" else "t") + literal("he left stick"), frase)
        frase = re.sub(r"\b([Hh])old Shift\b", lambda m: ("P" if m.group(1) == "H" else "p") + literal("ush the left stick all the way"), frase)
        return frase

    return "".join(una_frase(t) for t in re.split(r"(?<=[.!?:;])(\s+)", texto))


from .i18n import polaco as _pl  # noqa: E402  una sola copia para todo el juego (issue 121, B8e3)

# ---------------------------------------------------------------- łatka polskiej wersji (latki/pad_polski.py)
_TECLAS_TXT.update({"enter": K.K_RETURN, "spacja": K.K_SPACE, "spację": K.K_SPACE, "spacji": K.K_SPACE, "tab": K.K_TAB,
                    "ctrl": K.K_LCTRL, "przecinek": K.K_COMMA})
_PISTAS_PL = {"freno_mano": "hamulec ręczn|ręczn", "atacar": "strzel|atak|uderz|bij", "recargar": "przeład",
              "radio": "stacj|radio", "claxon": "klakson|trąb", "gritar": "krzyk|krzycz", "media_vuelta": "zawr",
              "paseo": "spacer|chodz|idź|przejdź", "trabajo": "prac|zmian|służb", "hablar": "rozm|mów|pogad|zagad|powiedz"}


def _pistas():
    """Las pistas para elegir el botón de una frase: las de siempre y, en otro idioma, también las suyas (las de su
    mando_teclas.json; sin ellas, en polaco, las de la PR)."""
    if i18n.es_origen():
        return _PISTAS
    m = _motor_idioma()
    propias = m.pistas if m is not None else _PISTAS_PL if _pl() else {}
    if not propias:
        return _PISTAS
    return {k: ((v + "|" + propias[k]) if v else propias[k]) if propias.get(k) else v for k, v in _PISTAS.items()}

_NARZEDNIK_PL = (("przycisk ", "przyciskiem "), ("lewy spust", "lewym spustem"), ("prawy spust", "prawym spustem"),
                 ("krzyżak ", "krzyżakiem "), ("panel dotykowy", "panelem dotykowym"), ("wciśnięcie ", "wciśnięciem "))


def _nazwa_pl(tipo, b):
    """Przycisk w mianowniku: „przycisk A”, „lewy spust”, „krzyżak w górę”."""
    if b.startswith("+"):
        return f"{NOMBRES[tipo].get(COMBINAR, COMBINAR)} + {NOMBRES[tipo].get(b[1:], b[1:])}"
    n = NOMBRES[tipo].get(b, b)
    if "," in n:                                              # „L3, wciśnięcie lewej gałki”
        n = n.split(",", 1)[0]
    return "przycisk " + n if " " not in n else n


def _biernik_pl(tipo, b):
    n = _nazwa_pl(tipo, b)
    return {"wciśnięcie lewej gałki": "lewą gałkę, wciskając ją", "wciśnięcie prawej gałki": "prawą gałkę, wciskając ją"}.get(n, n)


def _narzednik_pl(tipo, b):
    n = _nazwa_pl(tipo, b)
    for a, z in _NARZEDNIK_PL:
        if n.startswith(a):
            return z + n[len(a):]
    return n


def _textos_mando_pl(texto, mapa, tipo="xbox", contexto="pie"):
    import re
    if not texto or not isinstance(texto, str):
        return texto
    TECLA = r"(?P<tecla>Enter|Spacj[aęi]|Tab|Escape|Ctrl|F1|F9|przecinek|[A-ZŃ])(?![\wąćęłńóśźż+])"

    def una_frase(frase):
        def tecla_de(nombre):
            n = nombre.lower()
            if n in _TECLAS_TXT:
                return _TECLAS_TXT[n]
            if len(n) == 1 and "a" <= n <= "z":
                return getattr(K, "K_" + n, None)
            return None

        def boton(m, mayus=False):
            key = tecla_de(m.group("tecla"))
            if key is None:
                return None
            return _boton_de(mapa, key, S if mayus else 0, contexto, frase, tipo)

        def z_czasownikiem(m):                                   # „naciśnij Q”, „Naciśnij Shift+Y”
            b = boton(m, bool(m.group("mayus")))
            return m.group(0) if b is None else f"{m.group('verbo')} {_biernik_pl(tipo, b)}"
        frase = re.sub(r"(?P<verbo>\b[Nn]aciśnij|\b[Nn]aciśnięcie|\b[Nn]aciskasz|\b[Pp]rzytrzymaj) (?:klawisz )?(?P<mayus>Shift\+)?" + TECLA,
                       z_czasownikiem, frase)

        def narzednik(m):                                        # „klawiszem F”, „Klawiszem L”
            b = boton(m, bool(m.group("mayus")))
            if b is None:
                return m.group(0)
            t = _narzednik_pl(tipo, b)
            return t[0].upper() + t[1:] if m.group(0)[0].isupper() else t
        frase = re.sub(r"\b[Kk]lawiszem (?P<mayus>Shift\+)?" + TECLA, narzednik, frase)

        def mianownik(m):                                        # „klawisz O mówi”, „Klawisz P włącza syrenę”
            b = boton(m, bool(m.group("mayus")))
            if b is None:
                return m.group(0)
            t = _nazwa_pl(tipo, b)
            return t[0].upper() + t[1:] if m.group(0)[0].isupper() else t
        frase = re.sub(r"\b[Kk]lawisz (?P<mayus>Shift\+)?" + TECLA, mianownik, frase)

        def luzem(m):                                            # „i Spację, żeby uderzyć”, „strzelaj Ctrl”
            b = boton(m)
            return m.group(0) if b is None else f"{m.group(1)} {_biernik_pl(tipo, b)}"
        frase = re.sub(r"(?<![\wąćęłńóśźż])(i|albo|ani|strzelaj) " + TECLA + r"(?=,? żeby| i | albo |\.|,|$)", luzem, frase)

        f = frase.lower()
        acel = next((b for b in ORDEN_BOTONES if mapa.get("coche", {}).get(b) == "acelerar"), None)
        fren = next((b for b in ORDEN_BOTONES if mapa.get("coche", {}).get(b) == "frenar"), None)
        if acel and re.search(r"przyspiesz|gaz", f):
            frase = re.sub(r"\bstrzałk[aęi] w górę\b", _biernik_pl(tipo, acel), frase)
        if fren and re.search(r"hamuj|hamow|wsteczn", f):
            frase = re.sub(r"\bstrzałk[aęi] w dół\b", _biernik_pl(tipo, fren), frase)
        frase = re.sub(r"\b([Ss])trzałkami w lewo i w prawo\b", lambda m: ("L" if m.group(1) == "S" else "l") + "ewą gałką na boki", frase)
        frase = re.sub(r"\b([Ss])trzałki w lewo i w prawo\b", lambda m: ("L" if m.group(1) == "S" else "l") + "ewa gałka na boki", frase)
        frase = re.sub(r"\bstrzałkę w górę\b", "lewą gałkę do przodu", frase)
        frase = re.sub(r"\bstrzałkę w dół\b", "lewą gałkę do tyłu", frase)
        frase = re.sub(r"\bstrzałka w górę\b", "lewa gałka do przodu", frase)
        frase = re.sub(r"\bstrzałka w dół\b", "lewa gałka do tyłu", frase)
        frase = re.sub(r"\b([Ss])trzałkami\b", lambda m: ("L" if m.group(1) == "S" else "l") + "ewą gałką", frase)
        frase = re.sub(r"\b([Ss])trzałki\b", lambda m: ("L" if m.group(1) == "S" else "l") + "ewa gałka", frase)
        frase = re.sub(r"\b([Tt]rzymaj|[Pp]rzytrzymaj) Shift\b", lambda m: m.group(1) + " lewą gałkę wychyloną do końca", frase)
        return frase

    return "".join(una_frase(t) for t in re.split(r"(?<=[.!?:;])(\s+)", texto))


_textos_mando_es = textos_mando


def textos_mando(texto, mapa, tipo="xbox", contexto="pie"):
    """En español, el conversor de siempre; en los demás idiomas, el motor de idiomas con los datos de cada uno
    (data/idiomas/<código>/mando_teclas.json). Sin esos datos, como antes: el polaco con lo suyo y los demás como el inglés."""
    if not texto or not isinstance(texto, str):
        return texto
    if i18n.es_origen():
        return _textos_mando_es(texto, mapa, tipo, contexto)
    m = _motor_idioma()
    if m is None:
        return (_textos_mando_pl if _pl() else _textos_mando_en)(texto, mapa, tipo, contexto)
    return m.partida(texto, mapa, tipo, contexto)


# ------------------------------------------------------------------ el motor de idiomas (1.8.4)
# Lo que el juego dice nombrando teclas se dice con botones también en los demás idiomas. Cada idioma trae en
# data/idiomas/<código>/mando_teclas.json cómo nombra las teclas y cómo se dice un botón: los verbos de pulsar, la palabra
# «tecla» (antes o después, y en qué caso deja al nombre), los artículos, los nombres de las teclas como los dice su
# catálogo, los modificadores, las flechas, las formas del nombre de un botón en cada caso (acusativo tras «нажмите»,
# instrumental tras «klawiszem»...) y las pistas para distinguir los dos usos de una tecla. Aquí solo está la lógica, que
# sigue las mismas reglas que el español: lo que no tiene botón se queda como está, una letra suelta solo es una tecla
# al empezar la frase o en una lista, y el texto que no nombra teclas no cambia.
_CANON = {"RETURN": K.K_RETURN, "SPACE": K.K_SPACE, "TAB": K.K_TAB, "ESCAPE": K.K_ESCAPE, "LCTRL": K.K_LCTRL, "COMMA": K.K_COMMA,
          "HOME": K.K_HOME, "END": K.K_END, "BACKSPACE": K.K_BACKSPACE, "DELETE": K.K_DELETE, "PAGEUP": K.K_PAGEUP, "PAGEDOWN": K.K_PAGEDOWN}
_CANON_PARTIDA = ("RETURN", "SPACE", "TAB", "ESCAPE", "LCTRL", "COMMA")       # las que entiende el español en la partida (y F1, F9 y las letras)
_CANON_PANTALLA = ("RETURN", "SPACE", "TAB", "ESCAPE", "HOME", "END", "BACKSPACE", "DELETE", "PAGEUP", "PAGEDOWN")
_MODIF = {"S": S, "C": C, "A": pygame.KMOD_ALT}
_MOTORES = {}


def _motor_idioma():
    """El motor del idioma del juego, o None en español o si ese idioma no trae sus datos."""
    cod = i18n.actual()
    if cod not in _MOTORES:
        m = None
        if cod != i18n.ORIGEN:
            try:
                with open(os.path.join(i18n.carpeta(cod), "mando_teclas.json"), encoding="utf-8") as f:
                    m = _MotorTeclas(json.load(f))
            except (OSError, ValueError, AttributeError, TypeError, KeyError, re.error):
                m = None
        _MOTORES[cod] = m
    return _MOTORES[cod]


def _alt(trozos):
    """Una alternativa de expresiones, las más largas primero."""
    return "|".join(sorted((t for t in trozos if t), key=len, reverse=True))


def _literal_re(t):
    return re.escape(t).replace(r"\ ", r"\s+")


def _cap(t):
    return t[:1].upper() + t[1:]


class _MotorTeclas:
    """Las teclas de un idioma dichas como botones, con los datos de su mando_teclas.json."""

    def __init__(self, d):
        self.d = d
        B = d.get("limite", r"\w")                               # lo que es letra de palabra en el idioma
        self.B = B
        sep = d.get("sep", r"\s+")
        self.sep = sep
        nb = rf"(?<![{B}])"
        self.teclas, self.caso_tecla = {}, {}                    # nombre como se escribe -> nombre canónico (y su caso: «Пробелом»)
        for n, c in d.get("teclas", {}).items():
            if isinstance(c, list) and c:
                c, self.caso_tecla[n] = c[0], (c[1] if len(c) > 1 else None)
            if c in _CANON:
                self.teclas[n] = c
        self.no_sueltas = set(d.get("no_sueltas", []))          # nombres que solo son tecla con un verbo o con «tecla» («Cách»)
        self.teclas_low = {n.lower(): c for n, c in self.teclas.items()}
        self.mods = d.get("modificadores", {"Shift": "S", "Ctrl": "C", "Control": "C", "Alt": "A"})
        self.verbos = [(re.compile(v["re"] + r"\Z"), v.get("caso")) for v in d.get("verbos", [])]
        self.preps = [re.compile(v["re"] + r"\Z") for v in d.get("verbos", []) if v.get("prep")]      # «с», «по»: no hacen tecla de un número
        self.arts = d.get("articulos", {})
        self.kw = [(re.compile(v["re"] + r"\Z"), v.get("caso")) for v in d.get("tecla_antes", [])]
        letras = d.get("letras", "[A-Z]")
        union = d.get("union", r"\s*\+\s*|\s+")
        verbos = _alt(v["re"] for v in d.get("verbos", []))
        arts = _alt(_literal_re(a) for a in self.arts)
        kwa = _alt(v["re"] for v in d.get("tecla_antes", []))
        kwd = d.get("tecla_despues", "")
        mods = _alt(_literal_re(m) for m in self.mods)
        fin = rf"(?![{B}'’+/&\-])"

        def patron(canon, fs, digitos):
            nombres = _alt([_literal_re(n) for n, c in self.teclas.items() if c in canon] + [fs, letras] + (["[0-9]"] if digitos else []))
            p = (rf"(?P<verbo>{nb}(?:{verbos}){sep})?" if verbos else "") + (rf"(?P<art>{nb}(?:{arts}){sep})?" if arts else "") \
                + (rf"(?P<tec>{nb}(?:{kwa}){sep})?" if kwa else "")
            p += (rf"(?:(?P<mod>(?<![{B}+&])(?:{mods}))(?:{union})|(?<![{B}/+&\-]))" if mods else rf"(?<![{B}/+&\-])")
            p += rf"(?P<k>{nombres}){fin}" + (rf"(?P<tec2>\s*(?:{kwd})(?![{B}]))?" if kwd else "")
            return p, nombres
        self.re_partida, nom_partida = patron(_CANON_PARTIDA, "F1|F9", False)
        self.re_pantalla, _ = patron(_CANON_PANTALLA, "F1[0-2]|F[1-9]", True)
        self.re_partida, self.re_pantalla = re.compile(self.re_partida), re.compile(self.re_pantalla)
        conj = d.get("conjunciones", "")
        self.re_lista = None
        if conj and d.get("para"):                               # «and R to reload»: una tecla en una lista, para algo
            self.re_lista = re.compile(rf"(?P<conj>{nb}(?:{conj})){sep}" + (rf"(?P<art>(?:{arts}){sep})?" if arts else "")
                                       + (rf"(?P<tec>(?:{kwa}){sep})?" if kwa else "") + rf"(?P<k>{nom_partida}){fin}"
                                       + (rf"(?P<tec2>\s*(?:{kwd})(?![{B}]))?" if kwd else "") + rf"(?P<para>{d['para']})(?![{B}])")
        self.lista_antes = re.compile(r"(?:[.:;!?¿¡(（，、。：；,]" + (rf"|{nb}(?:{conj})" if conj else "") + r")\s*\Z")
        self.no_tecla = re.compile(d["no_tecla_si_sigue"]) if d.get("no_tecla_si_sigue") else None
        self.ambiguas = set(d.get("ambiguas", []))               # nombres que también son palabras: «End», «Home», «Enter»
        self.ambigua_verbo = re.compile(d["ambigua_verbo"]) if d.get("ambigua_verbo") else None
        self.ambigua_tras = re.compile(d["ambigua_tras"]) if d.get("ambigua_tras") else None
        self.ambigua_sigue = re.compile(d.get("ambigua_sigue", r"\s*(?:\Z|[,.;:)!])"))
        # las flechas
        self.dirs = d.get("direcciones", {})
        DIR = "(?i:" + _alt(_literal_re(x) for x in self.dirs) + ")"
        DIRS = DIR + "(?:(?:" + d.get("dirs_union", r", | and | or ") + ")" + DIR + ")*"
        self.re_dir = re.compile(DIR)
        self.flecha = [(re.compile(f["re"].replace("{DIRS}", DIRS).replace("{DIR}", "(?P<d>" + DIR + ")")), f.get("caso", "nom"), f.get("modo"))
                       for f in d.get("flecha", [])] if self.dirs else []
        self.flechas = [(re.compile(f["re"].replace("{DIRS}", "(?P<dirs>" + DIRS + ")").replace("{DIR}", DIR)), f.get("caso", "nom"), f.get("modo"))
                        for f in d.get("flechas", [])] if self.dirs else []
        self.shift = [(re.compile(x["re"]), x["texto"]) for x in d.get("mantener_shift", [])]
        self.pistas = d.get("pistas", {})
        self.casos_verbo = set(d.get("casos_como_verbo", []))     # «Enterem», «Пробелом»: el caso ya dice «con la tecla»

    def _dir(self, x):
        x = re.sub(r"\s+", " ", x)
        return self.dirs.get(x.lower(), self.dirs.get(x))

    # ---------------------------------------------------------- cómo se dice un botón
    def _forma(self, x, caso):
        if isinstance(x, dict):
            return x.get(caso) or x.get("nom") or next(iter(x.values()), "")
        return x

    def _declinar(self, t, caso):
        formas = self.d.get("formas", {})
        if caso in (None, "nom") or not formas:
            return t
        return " ".join(self._forma(formas[w], caso) if w in formas and isinstance(formas[w], dict) and caso in formas[w] else w for w in t.split(" "))

    def nombre(self, tipo, b, caso="nom", art=None):
        """El botón b dicho en ese caso, con su artículo si el idioma los tiene («the A button», «кнопку A»)."""
        d = self.d
        if b.startswith("menu:"):
            _, i, abre = b.split(":", 2)
            plantilla = d.get("menu") or tr("«{op}», en el menú de acciones ({abre})")
            return plantilla.format(op=MENU_ACCIONES[int(i)][0], abre=self.nombre(tipo, abre))
        if b.startswith("+"):
            plantilla = d.get("combo", "{c} + {b}")

            def pon(m):
                cual, c2 = m.group(1), m.group(2) or caso
                return self.nombre(tipo, COMBINAR, c2, art) if cual == "c" else self.nombre(tipo, b[1:], c2)
            return re.sub(r"\{([cb])(?::(\w+))?\}", pon, plantilla)
        esp = d.get("especiales", {})
        if b in esp:
            t = self._forma(esp[b], caso)
            ya_declinado = isinstance(esp[b], dict) and caso in esp[b]
        else:
            n = NOMBRES[tipo].get(b, b)
            for a, z in d.get("limpiar", []):
                n = re.sub(a, z, n)
            bot = d.get("boton", {})
            if tipo != "posicion" and (b in _BOTON_SOLO or (b in ("lt", "rt") and tipo != "xbox")) and not (bot.get("ya") and re.search(bot["ya"], n)):
                t = bot.get("plantilla", "{n}").format(n=n)
            else:
                t = n
            if d.get("minuscula") and re.match(d["minuscula"], t):
                t = t[:1].lower() + t[1:]
            ya_declinado = False
        if not ya_declinado:
            t = self._declinar(t, caso)
        if art is not None and art.strip() in self.arts:
            pre = self.arts[art.strip()]
        else:
            pre = self._forma(d.get("articulo", ""), caso)
        return pre + t

    # ---------------------------------------------------------- la partida
    def _caso(self, m):
        """El caso en que queda el nombre: el de la palabra «tecla» que lo acompaña, el de la forma del nombre de la tecla
        («Пробелом», «Enterem»), o el del verbo; si no, nominativo."""
        if m.group("tec") if "tec" in m.re.groupindex else None:
            t = m.group("tec").strip()
            for r, c in self.kw:
                if r.match(t) and c:
                    return c
        if self.caso_tecla.get(m.group("k")):
            return self.caso_tecla[m.group("k")]
        if "verbo" in m.re.groupindex and m.group("verbo"):
            t = m.group("verbo").strip()
            for r, c in self.verbos:
                if r.match(t) and c:
                    return c
        return "nom"

    def _tecla(self, k, con_digitos=True):
        if k in self.teclas:
            return _CANON[self.teclas[k]]
        if k.lower() in self.teclas_low and len(k) > 1:
            return _CANON[self.teclas_low[k.lower()]]
        if len(k) == 1 and "A" <= k.upper() <= "Z":
            return getattr(K, "K_" + k.lower(), None)
        if len(k) == 1 and k.isdigit() and con_digitos:
            return getattr(K, "K_" + k, None)
        if k[:1] == "F" and k[1:].isdigit() and 1 <= int(k[1:]) <= 12:
            return K.K_F1 + int(k[1:]) - 1
        return None

    def _mod(self, m):
        t = m.group("mod") if "mod" in m.re.groupindex else None
        if not t:
            return 0
        t = re.sub(r"\s+", " ", t)
        return _MODIF.get(self.mods.get(t, "S"), S)

    def _prep(self, verbo):
        return any(r.match(verbo.strip()) for r in self.preps)

    def _caso_verbo(self, verbo):
        t = verbo.strip()
        return next((c for r, c in self.verbos if r.match(t)), None)

    def _dudosa(self, m, verbo, tec, tec2, art, mod):
        """¿Parece una tecla pero no lo es? El atajo de un menú («Salir<tab>Ctrl+Q»), una letra que también es palabra sin
        nada que la haga tecla («A key click»), o un nombre que también es palabra y no va como tecla («Enter the lab»)."""
        antes, despues, k = m.string[:m.start()], m.string[m.end():], m.group("k")
        if antes.endswith("\t"):
            return True
        if k in self.no_sueltas and not (tec or tec2) and not (verbo and self._caso_verbo(verbo) == "acc" and not self._prep(verbo)) \
                and not (art and self.ambigua_verbo is not None and self.ambigua_verbo.match(despues)):
            return True                                          # «com espaço» no es la tecla; «a tecla espaço», «нажмите пробел», sí
        if len(k) == 1 and k in self.d.get("letras_palabra", "") and not (art or tec or mod):
            if not verbo and not (despues.startswith(",") and self.d.get("coma_vale", True)):
                return True                                      # «A key click», «E, se alguém...»
            if verbo and not (self.ambigua_sigue.match(despues) or self.ambigua_verbo is not None and self.ambigua_verbo.match(despues)):
                return True                                      # «Com O julgamento e a prisão»
        if k in self.ambiguas and not (verbo or art or tec or tec2 or mod):
            if self.ambigua_verbo is not None and self.ambigua_verbo.match(despues):
                return False                                     # «Enter opens», «Space doesn't choose»: un verbo detrás
            if not self.ambigua_sigue.match(despues):
                return True                                      # «Enter the lab», «Delete all notes»
            if antes.strip() and not self.lista_antes.search(antes) and not (self.ambigua_tras and self.ambigua_tras.search(antes)):
                return True                                      # «Welcome Home», «The Steamer Home»
        return False

    def _junta(self, verbo, f):
        """El verbo y el botón: en chino, «按 A 键», con espacio antes de un nombre en letras latinas."""
        if self.d.get("espacio_latino") and verbo:
            latino = f[:1].isascii() and f[:1].isalnum()
            return verbo.rstrip() + (" " if latino else "") + f
        return verbo + f

    def _g(self, m, g):
        return m.group(g) if g in m.re.groupindex else None

    def _frases(self, texto, partida):
        punt = "[.!?:;]" if partida else "[.!?]"
        cjk = "[。！？：；]" if partida else "[。！？]"
        trozos = re.split(rf"(?<={punt})([^\S\t]+)|(?<={cjk})()", texto)        # el tabulador no parte: «Salir<tab>Ctrl+Q» es un atajo
        return [t for t in trozos if t]

    def partida(self, texto, mapa, tipo="xbox", contexto="pie"):
        out = []
        for frase in self._frases(texto, True):
            out.append(self._partida_frase(frase, mapa, tipo, contexto) if frase.strip() else frase)
        return "".join(out)

    def _partida_frase(self, frase, mapa, tipo, contexto):
        original = frase

        def cambia(m):
            verbo, tec, tec2, art = self._g(m, "verbo"), self._g(m, "tec"), self._g(m, "tec2"), self._g(m, "art")
            mod = self._mod(m)
            implicito = bool(self.casos_verbo) and (self.caso_tecla.get(m.group("k")) in self.casos_verbo or self._caso(m) in self.casos_verbo)
            if not (verbo or tec or tec2 or mod or implicito):
                return m.group(0)                                # en la partida, una tecla suelta no se toca (como en español)
            key = self._tecla(m.group("k"), False)
            if key is None:
                return m.group(0)
            if mod and not verbo and len(m.group("k")) != 1:
                return m.group(0)
            if self._dudosa(m, verbo, tec, tec2, art, mod):
                return m.group(0)
            b = _boton_de(mapa, key, mod, contexto, original, tipo, con_menu=bool(verbo or implicito or (mod and not tec)))
            if b is None:
                return m.group(0)
            f = self.nombre(tipo, b, self._caso(m), art)
            if verbo:
                return self._junta(verbo, f)
            return _cap(f) if m.group(0)[:1].isupper() and not m.string[:m.start()].strip(" \t\"'«„“(") else f   # mayúscula solo al empezar
        frase = self.re_partida.sub(cambia, frase)
        if self.re_lista is not None:
            def lista(m):
                key = self._tecla(m.group("k"), False)
                b = _boton_de(mapa, key, 0, contexto, original, tipo) if key is not None else None
                if b is None:
                    return m.group(0)
                return m.group("conj") + " " + self.nombre(tipo, b, self.d.get("caso_lista", "nom"), self._g(m, "art")) + m.group("para")
            frase = self.re_lista.sub(lista, frase)
        # las flechas son la palanca izquierda; en un vehículo, arriba y abajo son los gatillos
        d = self.d
        low = frase.lower()
        acel = next((b for b in ORDEN_BOTONES if mapa.get("coche", {}).get(b) == "acelerar"), None)
        fren = next((b for b in ORDEN_BOTONES if mapa.get("coche", {}).get(b) == "frenar"), None)
        acel = acel if acel and d.get("acelerar") and re.search(d["acelerar"], low) else None
        fren = fren if fren and d.get("frenar") and re.search(d["frenar"], low) else None

        def plural(caso):
            def f(m):
                dirs = m.group("dirs") if "dirs" in m.re.groupindex else None
                quien = {self._dir(x) for x in self.re_dir.findall(dirs or "")}
                if quien == {"izquierda", "derecha"}:
                    t = self._forma(d.get("palanca_lados", ""), caso)
                elif dirs:
                    t = self._forma(d.get("palanca", ""), caso) + " " + dirs[:1].lower() + dirs[1:]
                else:
                    t = self._forma(d.get("palanca", ""), caso)
                if not t.strip():
                    return m.group(0)
                return (m.group("pre") if "pre" in m.re.groupindex and m.group("pre") else "") + (_cap(t) if m.group(0)[:1].isupper() and not ("pre" in m.re.groupindex and m.group("pre")) else t)
            return f

        def singular(caso):
            def f(m):
                dr = self._dir(m.group("d"))
                if dr == "arriba":
                    t = self.nombre(tipo, acel, caso) if acel else self._forma(d.get("palanca_delante", ""), caso)
                elif dr == "abajo":
                    t = self.nombre(tipo, fren, caso) if fren else self._forma(d.get("palanca_atras", ""), caso)
                else:
                    return m.group(0)
                if not t:
                    return m.group(0)
                pre = m.group("pre") if "pre" in m.re.groupindex and m.group("pre") else ""
                return pre + (_cap(t) if m.group(0)[:1].isupper() and not pre else t)
            return f
        def minuscula(f):                                        # en la partida, como en español: «Flechas arriba y abajo eligen», al empezar, no
            return (lambda m: m.group(0) if m.group(0)[:1].isupper() else f(m)) if d.get("flechas_partida_minuscula") else f
        for r, caso, modo in self.flechas:
            if modo != "pantalla":
                frase = r.sub(plural(caso) if caso in self.casos_verbo else minuscula(plural(caso)), frase)
        for r, caso, modo in self.flecha:
            if modo != "pantalla":
                frase = r.sub(singular(caso) if caso in self.casos_verbo else minuscula(singular(caso)), frase)
        for r, t in self.shift:
            frase = r.sub(lambda m: _cap(t) if m.group(0)[:1].isupper() else t, frase)
        return frase

    # ---------------------------------------------------------- las pantallas aparte
    def pantalla(self, texto, tablas, tipo="xbox", respaldo=None, nombres=False):
        out = []
        for frase in self._frases(texto, False):
            out.append(self._pantalla_frase(frase, tablas, tipo, respaldo, nombres) if frase.strip() else frase)
        return "".join(out)

    def _pantalla_frase(self, frase, tablas, tipo, respaldo, nombres):
        d = self.d

        def plural(caso):
            def f(m):
                dirs = m.group("dirs") if "dirs" in m.re.groupindex else None
                teclas = [_FLECHAS[self._dir(x)] for x in self.re_dir.findall(dirs or "") if self._dir(x) in _FLECHAS] or list(_CRUCETA)
                if not _cruceta_entera(tablas, teclas):
                    return m.group(0)
                c = self._forma(d.get("cruceta", ""), caso)
                if not c:
                    return m.group(0)
                t = d.get("cruceta_dirs", "{c} {dirs}").format(c=c, dirs=dirs[:1].lower() + dirs[1:]) if dirs else c
                pre = m.group("pre") if "pre" in m.re.groupindex and m.group("pre") else ""
                return pre + (_cap(t) if m.group(0)[:1].isupper() and not pre else t)
            return f

        def singular(caso):
            def f(m):
                dr = self._dir(m.group("d"))
                b = _busca(tablas, _FLECHAS[dr], 0, tipo) if dr in _FLECHAS else None
                if b is None:
                    return m.group(0)
                t = self.nombre(tipo, b, caso)
                pre = m.group("pre") if "pre" in m.re.groupindex and m.group("pre") else ""
                return pre + (_cap(t) if m.group(0)[:1].isupper() and not pre else t)
            return f
        for r, caso, modo in self.flechas:
            if modo != "partida":
                frase = r.sub(plural(caso), frase)
        for r, caso, modo in self.flecha:
            if modo != "partida":
                frase = r.sub(singular(caso), frase)

        def cambia(m):
            verbo, tec, tec2, art = self._g(m, "verbo"), self._g(m, "tec"), self._g(m, "tec2"), self._g(m, "art")
            k = m.group("k")
            mod = self._mod(m)
            orig = m.group(0)
            con_algo = bool(verbo or art or tec or tec2 or mod)
            key = self._tecla(k)
            if key is None:
                return orig
            antes = m.string[:m.start()]
            despues = m.string[m.end():]
            if len(k) == 1 and not nombres:
                if k.isdigit() and not (tec or tec2 or verbo and not any(r.match(verbo.strip()) for r in self.preps)):
                    return orig                                  # «el 4 de mayo» no es una tecla; «con el 4», sí
                if not con_algo:                                 # una letra suelta: solo al empezar la frase o en una lista
                    palabra = k in d.get("letras_palabra", "") and not despues.startswith(",")
                    if palabra or not d.get("letras_sueltas", True) or not (antes.strip() == "" or self.lista_antes.search(antes)):
                        return orig
            canon = self.teclas.get(k) or self.teclas_low.get(k.lower())
            if canon in ("HOME", "END") and not con_algo and not nombres and antes.strip():
                return orig
            if not con_algo and not nombres and self.no_tecla is not None and len(k) > 1 and self.no_tecla.match(despues):
                return orig                                      # «End the shift» no es la tecla Fin
            if self._dudosa(m, verbo, tec, tec2, art, mod):
                return orig
            b = _busca(tablas, key, mod, tipo)
            if b is None and respaldo is not None and (con_algo or nombres):
                b = respaldo(key, mod, frase)
            if b is None:
                return orig
            f = self.nombre(tipo, b, self._caso(m), art)
            if verbo:
                return self._junta(verbo, f)
            return _cap(f) if not antes.strip() else f           # en mayúscula solo al empezar la frase
        return self.re_pantalla.sub(cambia, frase)
