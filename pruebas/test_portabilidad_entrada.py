"""Contrato en PC de la entrada que una interfaz táctil deberá reutilizar."""
import pygame
import pytest

from juego import registro
from juego.app import App, EventoFalso
from juego.mando import ACCIONES, MENU, POR_DEFECTO


class PantallaFalsa:
    def __init__(self):
        self.teclas = []
        self.textos = []

    def tecla(self, ev):
        self.teclas.append((ev.key, getattr(ev, "mod", 0)))

    def texto_tecleado(self, texto):
        self.textos.append(texto)


class MandoFalso:
    def evento(self, ev):
        return False


@pytest.fixture
def app_minimo(monkeypatch):
    """App sin ventana ni sonido, pero con los métodos reales de despacho."""
    monkeypatch.setattr(registro, "activo", lambda: False)
    app = App.__new__(App)
    app.cfg = {"teclas": {}, "teclas_menus": True}
    app.pila = [PantallaFalsa()]
    app.partida = None
    app.teclas = set()
    app.mando = MandoFalso()
    app.activo = True
    app.con_foco = True
    return app


def test_pulsacion_suelta_texto_y_foco_son_eventos_distintos(app_minimo):
    app = app_minimo
    pantalla = app.pila[-1]
    app.atender([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP, mod=0, unicode="")])
    assert app.teclas == {pygame.K_UP}
    assert pantalla.teclas == [(pygame.K_UP, 0)]

    app.atender([pygame.event.Event(pygame.KEYUP, key=pygame.K_UP, mod=0)])
    assert not app.teclas
    assert len(pantalla.teclas) == 1                 # soltar no vuelve a ejecutar la acción

    app.atender([pygame.event.Event(pygame.TEXTINPUT, text="á")])
    assert pantalla.textos == ["á"]
    assert len(pantalla.teclas) == 1                 # el texto no se convierte en otra pulsación

    app.atender([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT, mod=0, unicode="")])
    app.atender([pygame.event.Event(pygame.WINDOWFOCUSLOST)])
    assert not app.teclas and not app.con_foco        # una tecla no se queda pisada al perder el foco
    app.atender([pygame.event.Event(pygame.WINDOWFOCUSGAINED)])
    assert app.con_foco


def test_la_reasignacion_se_aplica_una_sola_vez(app_minimo):
    app = app_minimo
    app.cfg["teclas"] = {str(pygame.K_w): str(pygame.K_q)}  # la función W pasa a la tecla física Q
    pantalla = app.pila[-1]

    app.atender([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q, mod=0, unicode="")])
    assert app.teclas == {pygame.K_w}
    assert pantalla.teclas == [(pygame.K_w, 0)]
    app.atender([pygame.event.Event(pygame.KEYUP, key=pygame.K_q, mod=0)])
    assert not app.teclas

    # El mando ya entrega la función: no pasa otra vez por el mapa del teclado.
    app.evento_tecla(EventoFalso(pygame.K_q))
    evento = EventoFalso(pygame.K_q)
    evento.mando = True
    app.evento_tecla(evento)
    assert pantalla.teclas[-1] == (pygame.K_q, 0)


def test_las_acciones_existentes_conservan_contexto_y_mantenimiento():
    assert ACCIONES["interactuar"][1:] == (pygame.K_RETURN, 0, False)
    assert ACCIONES["atacar"][1:] == (pygame.K_SPACE, 0, True)
    assert ACCIONES["acelerar"][1:] == (pygame.K_UP, 0, True)
    assert POR_DEFECTO["pie"]["rt"] == "atacar"
    assert POR_DEFECTO["coche"]["rt"] == "acelerar"
    assert POR_DEFECTO["pie"]["a"] == "interactuar"
    assert MENU["a"] == pygame.K_RETURN
    assert MENU["b"] == pygame.K_ESCAPE
    assert MENU["y"] == pygame.K_F1
    assert MENU["x"] == pygame.K_PERIOD
