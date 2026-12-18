"""Traducción determinista de gestos ya reconocidos; no prueba un dispositivo Android."""
import math
from types import SimpleNamespace

import pygame
import pytest
from pygame._sdl2 import controller

from juego import registro
from juego.app import App
from juego.gestos_entrada import Gesto, TraductorGestos
from juego.gestos_protocolo import codificar_gesto, decodificar_gesto
from juego.gestos_pygame import EntradaGestosPygame
from juego.gestos_reconocer import Contacto, RecognizadorGestosSimulado
from juego.mando import Mando
import juego.mando as modulo_mando
from juego.menus import EntradaTexto


class PantallaFalsa:
    def __init__(self, app=None):
        self.app = app
        self.eventos = []
        self.textos = []
        self.cfg = {"movimiento": "brujula"}
        self.asistido = True

    def al_entrar(self):
        pass

    def tecla(self, ev):
        self.eventos.append({
            "key": ev.key,
            "mod": getattr(ev, "mod", 0),
            "mando": getattr(ev, "mando", False),
            "teclas": set(self.app.teclas),
        })

    def texto_tecleado(self, texto):
        self.textos.append(texto)

    def modo_asistido(self):
        return self.asistido


class TextoFalso(EntradaTexto):
    """Solo la identidad de EntradaTexto y la frontera de texto, sin sus dependencias."""

    def __init__(self, app):
        self.app = app
        self.eventos = []
        self.textos = []

    def tecla(self, ev):
        self.eventos.append((ev.key, getattr(ev, "mod", 0)))

    def texto_tecleado(self, texto):
        self.textos.append(texto)


@pytest.fixture
def app_gestos(monkeypatch):
    """App y Mando reales, sin ventana, sonido, archivos de configuración ni hardware."""
    monkeypatch.setattr(registro, "activo", lambda: False)
    monkeypatch.setattr(Mando, "_cargar_mapa", lambda self: None)

    def sin_controlador():
        raise OSError("sin controlador en la prueba")

    monkeypatch.setattr(controller, "init", sin_controlador)
    anterior = modulo_mando._ACTUAL[0]
    app = App.__new__(App)
    app.cfg = {"teclas": {}, "teclas_menus": True}
    app.pila = []
    app.partida = None
    app.teclas = set()
    app.activo = True
    app.con_foco = True
    app.pruebas = True
    pantalla = PantallaFalsa(app)
    app.pila.append(pantalla)
    app.mando = Mando(app)
    app.gestos = TraductorGestos(app)
    yield app
    app.gestos.cancelar()
    modulo_mando._ACTUAL[0] = anterior


def teclas(app):
    return [(e["key"], e["mod"]) for e in app.pila[-1].eventos]


def test_mapa_discreto_aprobado(app_gestos):
    app = app_gestos
    casos = [
        (Gesto("toque", 1), pygame.K_RETURN, 0),
        (Gesto("toque", 2), pygame.K_ESCAPE, 0),
        (Gesto("toque", 3), pygame.K_F1, 0),
        (Gesto("doble_toque", 1), pygame.K_PERIOD, 0),
        (Gesto("deslizamiento", 1, "arriba"), pygame.K_UP, 0),
        (Gesto("deslizamiento", 1, "abajo"), pygame.K_DOWN, 0),
        (Gesto("deslizamiento", 1, "izquierda"), pygame.K_LEFT, 0),
        (Gesto("deslizamiento", 1, "derecha"), pygame.K_RIGHT, 0),
        (Gesto("deslizamiento", 2, "arriba"), pygame.K_PAGEUP, 0),
        (Gesto("deslizamiento", 2, "abajo"), pygame.K_PAGEDOWN, 0),
        (Gesto("deslizamiento", 2, "izquierda"), pygame.K_TAB, pygame.KMOD_SHIFT),
        (Gesto("deslizamiento", 2, "derecha"), pygame.K_TAB, 0),
        (Gesto("deslizamiento", 3, "arriba"), pygame.K_PAGEUP, pygame.KMOD_CTRL),
        (Gesto("deslizamiento", 3, "abajo"), pygame.K_PAGEDOWN, pygame.KMOD_CTRL),
    ]
    for gesto, key, mod in casos:
        antes = len(app.pila[-1].eventos)
        assert app.atender_gesto(gesto)
        assert teclas(app)[-1] == (key, mod), gesto
        assert len(app.pila[-1].eventos) == antes + 1
        assert not app.teclas                         # la suelta no ejecuta otra acción


def test_shift_esta_en_el_conjunto_durante_la_combinacion(app_gestos):
    app = app_gestos
    app.atender_gesto(Gesto("deslizamiento", 2, "izquierda"))
    evento = app.pila[-1].eventos[-1]
    assert evento["key"] == pygame.K_TAB
    assert evento["mod"] & pygame.KMOD_SHIFT
    assert pygame.K_LSHIFT in evento["teclas"]
    assert pygame.K_LSHIFT not in app.teclas           # es una pulsación discreta, no un modificador pegado


def test_mantenimiento_y_suelta_no_repiten_la_accion(app_gestos):
    app = app_gestos
    inicio = Gesto("mantenimiento", 1, fase="inicio")
    assert app.atender_gesto(inicio)
    assert app.atender_gesto(inicio)                   # un recognizer repetido no duplica KEYDOWN
    assert app.teclas == {pygame.K_SPACE}
    assert teclas(app) == [(pygame.K_SPACE, 0)]
    assert app.atender_gesto(Gesto("mantenimiento", 1, fase="fin"))
    assert not app.teclas
    assert teclas(app) == [(pygame.K_SPACE, 0)]


def test_dos_dedos_mantienen_shift_y_el_tercero_lo_conserva(app_gestos):
    app = app_gestos
    app.atender_gesto(Gesto("mantenimiento", 2, fase="inicio"))
    assert app.teclas == {pygame.K_LSHIFT}
    assert teclas(app) == [(pygame.K_LSHIFT, pygame.KMOD_SHIFT)]
    # Una combinación no aprobada no debe ejecutar su acción sin Shift.
    assert not app.atender_gesto(Gesto("doble_toque", 1))
    assert not app.atender_gesto(Gesto("deslizamiento", 1, "izquierda"))
    assert len(app.pila[-1].eventos) == 1

    app.atender_gesto(Gesto("toque", 1))
    evento = app.pila[-1].eventos[-1]
    assert (evento["key"], evento["mod"]) == (pygame.K_RETURN, pygame.KMOD_SHIFT)
    assert pygame.K_LSHIFT in evento["teclas"]
    assert app.teclas == {pygame.K_LSHIFT}

    app.atender_gesto(Gesto("deslizamiento", 1, "abajo"))
    assert teclas(app)[-1] == (pygame.K_PAGEDOWN, pygame.KMOD_SHIFT)
    app.atender_gesto(Gesto("mantenimiento", 2, fase="fin"))
    assert not app.teclas
    assert len(app.pila[-1].eventos) == 3               # soltar Shift no vuelve a pulsar nada


def test_tercero_explicito_no_confunde_el_toque_de_tres_dedos(app_gestos):
    app = app_gestos
    app.atender_gesto(Gesto("toque", 3))
    assert teclas(app)[-1] == (pygame.K_F1, 0)
    app.atender_gesto(Gesto("toque", 3, modificador="mayus"))
    assert teclas(app)[-1] == (pygame.K_RETURN, pygame.KMOD_SHIFT)
    app.atender_gesto(Gesto("deslizamiento", 3, "arriba", modificador="shift"))
    assert teclas(app)[-1] == (pygame.K_PAGEUP, pygame.KMOD_SHIFT)


def test_no_se_reaplica_la_reasignacion_fisica(app_gestos):
    app = app_gestos
    app.cfg["teclas"] = {str(pygame.K_UP): str(pygame.K_q)}  # función flecha arriba -> tecla física Q
    app.atender_gesto(Gesto("deslizamiento", 1, "arriba"))
    assert teclas(app) == [(pygame.K_UP, 0)]
    assert app.pila[-1].eventos[-1]["mando"]            # entrada funcional, como la del mando

    app.atender([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q, mod=0, unicode="")])
    assert teclas(app)[-1] == (pygame.K_UP, 0)          # la física sí pasa por el mapa una vez


def test_cancelar_por_foco_libera_mantenimientos_y_palanca(app_gestos):
    app = app_gestos
    app.atender_gesto(Gesto("mantenimiento", 1, fase="inicio"))
    app.atender_gesto(Gesto("mantenimiento", 2, fase="inicio"))
    app.atender_gesto(Gesto("arrastre", 1, fase="inicio", x=0.8, y=0.8))
    app.mando.actualizar(0)
    assert app.mando._virtual_activo
    antes = len(app.pila[-1].eventos)

    app.atender([pygame.event.Event(pygame.WINDOWFOCUSLOST)])
    assert not app.teclas
    assert not app.con_foco
    assert not app.mando._virtual_activo
    assert app.mando._virtual_ejes == {"lx": 0.0, "ly": 0.0}
    assert len(app.pila[-1].eventos) == antes            # cancelar no genera otra acción
    app.atender([pygame.event.Event(pygame.WINDOWFOCUSGAINED)])
    assert app.con_foco


def test_cambiar_de_pantalla_tambien_cancela(app_gestos):
    app = app_gestos
    app.atender_gesto(Gesto("mantenimiento", 1, fase="inicio"))
    nueva = PantallaFalsa(app)
    app.abrir(nueva)
    assert pygame.K_SPACE not in app.teclas
    assert not app.gestos._espacio
    app.atender_gesto(Gesto("mantenimiento", 2, fase="inicio"))
    app.cerrar(nueva)
    assert pygame.K_LSHIFT not in app.teclas
    assert not app.gestos._mayus


def test_una_pantalla_abierta_durante_el_keydown_no_resucita_el_mantenimiento(app_gestos):
    app = app_gestos
    nueva = PantallaFalsa(app)
    anterior = app.pila[-1]

    def abrir_al_pulsar(ev):
        PantallaFalsa.tecla(anterior, ev)
        if ev.key == pygame.K_SPACE:
            app.abrir(nueva)

    anterior.tecla = abrir_al_pulsar
    app.atender_gesto(Gesto("mantenimiento", 1, fase="inicio"))
    assert app.pila[-1] is nueva
    assert not app.teclas
    assert not app.gestos._espacio
    assert not app.gestos._mantenidas


def test_textinput_y_entrada_de_texto_no_se_convierten_en_gestos(app_gestos):
    app = app_gestos
    texto = TextoFalso(app)
    app.pila.append(texto)
    app.atender_gesto(Gesto("mantenimiento", 1, fase="inicio"))  # se cancela, no escribe Space
    assert not app.teclas
    app.atender([pygame.event.Event(pygame.TEXTINPUT, text="á")])
    assert texto.textos == ["á"]
    assert texto.eventos == []
    assert not app.atender_gesto(Gesto("toque", 1))
    assert texto.eventos == []
    assert texto.textos == ["á"]


def test_arrastre_usa_la_repeticion_real_de_la_palanca_en_menus(app_gestos):
    app = app_gestos
    app.mando.contexto = lambda: "menu"
    app.atender_gesto(Gesto("arrastre", 1, fase="inicio", y=1.0))
    app.mando.actualizar(0)
    assert teclas(app) == [(pygame.K_UP, 0)]
    app.mando.actualizar(0.45)
    assert teclas(app) == [(pygame.K_UP, 0), (pygame.K_UP, 0)]
    app.atender_gesto(Gesto("arrastre", 1, fase="fin"))
    assert not app.teclas
    assert not app.mando._virtual_activo

    app.atender_gesto(Gesto("arrastre", 1, fase="inicio", y=1.0))
    app.mando.actualizar(0)
    assert len(app.pila[-1].eventos) == 3               # soltar reinicia la repetición


def test_arrastre_conserva_zona_muerta_y_fondo_a_pie(app_gestos):
    app = app_gestos
    app.mando.contexto = lambda: "pie"
    app.atender_gesto(Gesto("arrastre", 1, fase="inicio", y=0.2))
    app.mando.actualizar(0)
    assert not app.teclas                               # por debajo de ZONA = 0.35
    app.atender_gesto(Gesto("arrastre", 1, fase="mover", y=0.5))
    app.mando.actualizar(0)
    assert app.teclas == {pygame.K_UP}
    app.atender_gesto(Gesto("arrastre", 1, fase="mover", y=1.0))
    app.mando.actualizar(0)
    assert app.teclas == {pygame.K_UP, pygame.K_LSHIFT}  # fondo = 0.92: correr
    app.atender_gesto(Gesto("arrastre", 1, fase="mover", x=0.0, y=0.0))
    app.mando.actualizar(0)
    assert not app.teclas


def test_arrastre_en_modo_giro_sigue_siendo_toques_al_cruzar_el_umbral(app_gestos):
    app = app_gestos
    app.pila[-1].cfg["movimiento"] = "giro"
    app.mando.contexto = lambda: "pie"
    app.atender_gesto(Gesto("arrastre", 1, fase="inicio", x=0.7))
    app.mando.actualizar(0)
    app.mando.actualizar(0)
    assert teclas(app) == [(pygame.K_RIGHT, 0)]          # no se repite mientras no vuelve al centro
    app.atender_gesto(Gesto("arrastre", 1, fase="mover", x=0.0))
    app.mando.actualizar(0)
    app.atender_gesto(Gesto("arrastre", 1, fase="mover", x=0.7))
    app.mando.actualizar(0)
    assert teclas(app) == [(pygame.K_RIGHT, 0), (pygame.K_RIGHT, 0)]


def test_arrastre_al_volante_reutiliza_conduccion_asistida_y_libre(app_gestos):
    app = app_gestos
    app.mando.contexto = lambda: "coche"
    app.pila[-1].asistido = True
    app.atender_gesto(Gesto("arrastre", 1, fase="inicio", x=0.7))
    app.mando.actualizar(0)
    assert teclas(app) == [(pygame.K_RIGHT, 0)]       # asistida: toque de intermitente/giro
    app.atender_gesto(Gesto("arrastre", 1, fase="fin"))

    app.pila[-1].asistido = False
    app.atender_gesto(Gesto("arrastre", 1, fase="inicio", x=0.7))
    app.mando.actualizar(0)
    assert app.teclas == {pygame.K_RIGHT}              # libre: dirección mantenida
    app.atender_gesto(Gesto("arrastre", 1, fase="fin"))
    assert not app.teclas


def test_arrastre_no_toca_los_ejes_del_mando_fisico(app_gestos):
    app = app_gestos
    app.mando.simulado = True
    app.mando.ejes["lx"] = 0.25
    app.mando.contexto = lambda: "pie"
    app.atender_gesto(Gesto("arrastre", 1, fase="inicio", x=0.8))
    app.mando.actualizar(0)
    assert app.mando.ejes["lx"] == 0.25
    assert app.mando._virtual_ejes["lx"] == 0.8
    app.gestos.cancelar()
    assert app.mando.ejes["lx"] == 0.25


def test_gestos_desconocidos_y_coordenadas_no_finitas_se_ignoran(app_gestos):
    app = app_gestos
    assert not app.atender_gesto(Gesto("deslizamiento", 3, "izquierda"))
    assert not app.atender_gesto(Gesto("arrastre", 2, fase="inicio"))
    assert not app.atender_gesto(Gesto("arrastre", 1, fase="inicio", x=math.nan))
    assert not app.atender_gesto(Gesto("arrastre", 1, fase="inicio", x=10 ** 1000))
    assert not app.mando._virtual_activo
    app.atender_gesto(Gesto("arrastre", 1, fase="inicio", x=0.8))
    assert not app.atender_gesto(Gesto("arrastre", 1, fase="mover", x=None))
    assert not app.mando._virtual_activo
    # Una cancelación siempre se consume, incluso con coordenadas inservibles.
    assert app.atender_gesto(Gesto("arrastre", 1, fase="cancelar", x=math.nan))
    assert not app.atender_gesto(object())


def test_reconocer_serializar_y_entregar_al_app_real(app_gestos):
    app = app_gestos

    def entregar(eventos):
        for gesto in eventos:
            trama = codificar_gesto(gesto)
            app.atender_gesto(decodificar_gesto(trama))

    r = RecognizadorGestosSimulado()
    eventos = []
    for contacto in (Contacto(1, "abajo", 0, 0, 0), Contacto(1, "mover", 60, 0, 50),
                     Contacto(1, "arriba", 60, 0, 100)):
        eventos.extend(r.recibir(contacto))
    entregar(eventos)
    assert teclas(app) == [(pygame.K_RIGHT, 0)]

    r = RecognizadorGestosSimulado()
    r.recibir(Contacto(1, "abajo", 0, 0, 0))
    entregar(r.avanzar(500))
    assert app.teclas == {pygame.K_SPACE}
    entregar(r.recibir(Contacto(1, "arriba", 0, 0, 600)))
    assert not app.teclas
    assert teclas(app)[-1] == (pygame.K_SPACE, 0)

    r = RecognizadorGestosSimulado()
    r.recibir(Contacto(1, "abajo", 0, 0, 0))
    entregar(r.avanzar(500))
    assert app.teclas == {pygame.K_SPACE}
    entregar(r.perder_foco(700))
    assert not app.teclas


def test_arrastre_llega_al_movimiento_de_una_partida_real(robot):
    """Integración PC de extremo a extremo; sigue sin ser una prueba táctil Android."""
    p = robot.nueva_partida()
    p.cfg["movimiento"] = "brujula"
    robot.frames(2)
    app = robot.app
    x0, y0 = p.j.x, p.j.y
    app.atender_gesto(Gesto("arrastre", 1, fase="inicio", x=0.6, y=0.0))
    robot.frames(30)
    assert math.hypot(p.j.x - x0, p.j.y - y0) > 0
    assert pygame.K_RIGHT in app.teclas

    app.atender_gesto(Gesto("arrastre", 1, fase="mover", x=1.0, y=0.0))
    robot.frames(2)
    assert pygame.K_LSHIFT in app.teclas
    app.atender_gesto(Gesto("arrastre", 1, fase="fin"))
    robot.frames(2)
    assert pygame.K_RIGHT not in app.teclas
    assert pygame.K_LSHIFT not in app.teclas


def _entrada_real(app_gestos, reloj):
    entrada = EntradaGestosPygame(
        app_gestos, reloj=lambda: reloj[0], tamano=lambda: (1080, 2340), densidad=3.0,
    )
    app_gestos.entrada_gestos = entrada
    return entrada


def _dedo_real(tipo, x=0.5, y=0.5, identidad=1):
    return pygame.event.Event(
        tipo, touch_id=4, finger_id=identidad, x=x, y=y, dx=0.0, dy=0.0,
    )


def test_app_atender_convierte_finger_en_la_tecla_del_deslizamiento(app_gestos):
    reloj = [0.0]
    _entrada_real(app_gestos, reloj)
    app_gestos.atender([_dedo_real(pygame.FINGERDOWN, x=0.2)])
    reloj[0] = 50.0
    app_gestos.atender([_dedo_real(pygame.FINGERMOTION, x=0.4)])
    reloj[0] = 100.0
    app_gestos.atender([_dedo_real(pygame.FINGERUP, x=0.4)])
    assert teclas(app_gestos) == [(pygame.K_RIGHT, 0)]


def test_app_paso_vence_el_mantenimiento_y_foco_cancela_el_contacto(app_gestos):
    reloj = [0.0]
    entrada = _entrada_real(app_gestos, reloj)
    app_gestos.voz = SimpleNamespace(paso=lambda: None)
    app_gestos.mez = SimpleNamespace(actualizar=lambda: None)
    app_gestos._recarga_pendiente = lambda _dt: None
    app_gestos._musica = lambda _dt: None
    app_gestos.pila[-1].actualizar = lambda _dt: None
    app_gestos.mando.actualizar = lambda _dt: None

    app_gestos.atender([_dedo_real(pygame.FINGERDOWN)])
    reloj[0] = 500.0
    app_gestos.paso(0.5)
    assert app_gestos.teclas == {pygame.K_SPACE}
    assert teclas(app_gestos) == [(pygame.K_SPACE, 0)]

    reloj[0] = 600.0
    app_gestos.atender([pygame.event.Event(pygame.WINDOWFOCUSLOST)])
    assert not app_gestos.teclas
    assert not entrada._activos
    antes = len(app_gestos.pila[-1].eventos)
    reloj[0] = 700.0
    app_gestos.atender([_dedo_real(pygame.FINGERUP)])
    assert len(app_gestos.pila[-1].eventos) == antes


def test_app_cancelar_gestos_limpia_tambien_el_reconocedor(app_gestos):
    reloj = [0.0]
    entrada = _entrada_real(app_gestos, reloj)
    app_gestos.atender([_dedo_real(pygame.FINGERDOWN)])
    assert entrada._activos
    app_gestos.abrir(PantallaFalsa(app_gestos))
    assert not entrada._activos
    reloj[0] = 100.0
    # La suelta pertenece a la pantalla anterior y no debe llegar como contacto nuevo.
    app_gestos.atender([_dedo_real(pygame.FINGERUP)])
    assert teclas(app_gestos) == []
