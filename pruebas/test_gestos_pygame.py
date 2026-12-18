"""Eventos FINGER* reales de pygame hasta el recognizador; no usa un teléfono."""
import math
from types import SimpleNamespace

import pygame
import pytest

from juego import gestos_pygame
from juego.gestos_modelo import Gesto
from juego.gestos_pygame import EntradaGestosPygame, crear_entrada_android


class AppFalsa:
    def __init__(self):
        self.gestos = []
        self.al_recibir = None

    def atender_gesto(self, gesto):
        self.gestos.append(gesto)
        if self.al_recibir is not None:
            self.al_recibir(gesto)
        return True


def dedo(tipo, identidad=1, x=0.5, y=0.5, touch_id=4):
    return pygame.event.Event(
        tipo, touch_id=touch_id, finger_id=identidad, x=x, y=y, dx=0.0, dy=0.0,
    )


def adaptador(app=None):
    app = app or AppFalsa()
    entrada = EntradaGestosPygame(
        app, tamano=lambda: (1080, 2340), densidad=3.0,
    )
    return app, entrada


def test_toque_simple_se_entrega_al_vencer_la_ventana_de_doble_toque():
    app, entrada = adaptador()
    assert entrada.evento(dedo(pygame.FINGERDOWN), 0)
    assert entrada.evento(dedo(pygame.FINGERUP), 100)
    assert app.gestos == []
    entrada.avanzar(399)
    assert app.gestos == []
    entrada.avanzar(400)
    assert app.gestos == [Gesto("toque", 1)]


def test_doble_toque_no_emite_tambien_dos_toques_simples():
    app, entrada = adaptador()
    for tiempo in (0, 200):
        entrada.evento(dedo(pygame.FINGERDOWN), tiempo)
        entrada.evento(dedo(pygame.FINGERUP), tiempo + 100)
    assert app.gestos == [Gesto("doble_toque", 1)]
    entrada.avanzar(1000)
    assert app.gestos == [Gesto("doble_toque", 1)]


def test_dos_dedos_se_distinguen_por_touch_id_y_finger_id():
    app, entrada = adaptador()
    entrada.evento(dedo(pygame.FINGERDOWN, identidad=7, touch_id=4), 0)
    entrada.evento(dedo(pygame.FINGERDOWN, identidad=7, touch_id=9), 20)
    entrada.evento(dedo(pygame.FINGERUP, identidad=7, touch_id=4), 100)
    entrada.evento(dedo(pygame.FINGERUP, identidad=7, touch_id=9), 120)
    assert app.gestos == [Gesto("toque", 2)]


def test_deslizamiento_convierte_la_ventana_real_y_los_dp():
    app, entrada = adaptador()
    # 0,2 de 1080 px a densidad 3 son 72 dp: superan el umbral de 48 dp.
    entrada.evento(dedo(pygame.FINGERDOWN, x=0.2), 0)
    entrada.evento(dedo(pygame.FINGERMOTION, x=0.4), 50)
    entrada.evento(dedo(pygame.FINGERUP, x=0.4), 100)
    assert app.gestos == [Gesto("deslizamiento", 1, "derecha")]


def test_mantenimiento_se_reconoce_sin_nuevos_eventos_y_se_libera_al_soltar():
    app, entrada = adaptador()
    entrada.evento(dedo(pygame.FINGERDOWN), 0)
    entrada.avanzar(499)
    assert app.gestos == []
    entrada.avanzar(500)
    entrada.evento(dedo(pygame.FINGERUP), 600)
    assert app.gestos == [
        Gesto("mantenimiento", 1, fase="inicio"),
        Gesto("mantenimiento", 1, fase="fin"),
    ]


def test_arrastre_emite_inicio_movimiento_y_fin():
    app, entrada = adaptador()
    entrada.evento(dedo(pygame.FINGERDOWN, x=0.2), 0)
    entrada.evento(dedo(pygame.FINGERMOTION, x=0.4), 50)
    entrada.avanzar(230)
    entrada.evento(dedo(pygame.FINGERMOTION, x=0.5), 250)
    entrada.evento(dedo(pygame.FINGERUP, x=0.5), 300)
    assert [(g.tipo, g.fase) for g in app.gestos] == [
        ("arrastre", "inicio"), ("arrastre", "mover"), ("arrastre", "fin"),
    ]
    assert app.gestos[0].x == pytest.approx(0.75)
    assert app.gestos[1].x == 1.0


def test_cancelar_limpia_contactos_e_ignora_una_suelta_posterior():
    app, entrada = adaptador()
    entrada.evento(dedo(pygame.FINGERDOWN), 0)
    entrada.avanzar(500)
    entrada.cancelar(600)
    assert not entrada._activos
    entrada.evento(dedo(pygame.FINGERUP), 700)
    assert [g.tipo for g in app.gestos] == ["mantenimiento", "cancelar"]

    entrada.evento(dedo(pygame.FINGERDOWN, identidad=2), 800)
    entrada.evento(dedo(pygame.FINGERUP, identidad=2), 900)
    entrada.avanzar(1200)
    assert app.gestos[-1] == Gesto("toque", 1)


def test_movimiento_y_suelta_sin_contacto_no_cierran_la_entrada():
    app, entrada = adaptador()
    assert entrada.evento(dedo(pygame.FINGERMOTION), 0)
    assert entrada.evento(dedo(pygame.FINGERUP), 10)
    assert app.gestos == []


def test_contacto_duplicado_reinicia_en_lugar_de_explotar():
    app, entrada = adaptador()
    entrada.evento(dedo(pygame.FINGERDOWN), 0)
    entrada.evento(dedo(pygame.FINGERDOWN), 50)
    entrada.evento(dedo(pygame.FINGERUP), 100)
    entrada.avanzar(400)
    assert [g.tipo for g in app.gestos] == ["cancelar", "toque"]


def test_coordenada_no_finita_cancela_y_permite_seguir_usando_la_entrada():
    app, entrada = adaptador()
    entrada.evento(dedo(pygame.FINGERDOWN), 0)
    entrada.evento(dedo(pygame.FINGERMOTION, x=math.nan), 50)
    assert [g.tipo for g in app.gestos] == ["cancelar"]
    entrada.evento(dedo(pygame.FINGERDOWN, identidad=2), 100)
    entrada.evento(dedo(pygame.FINGERUP, identidad=2), 200)
    entrada.avanzar(500)
    assert app.gestos[-1] == Gesto("toque", 1)


def test_abrir_pantalla_durante_una_entrega_descarta_las_fases_restantes():
    app, entrada = adaptador()

    def cancelar_al_abrir(gesto):
        if gesto.tipo == "toque":
            entrada.cancelar(700)

    app.al_recibir = cancelar_al_abrir
    entrada.evento(dedo(pygame.FINGERDOWN), 0)
    entrada.evento(dedo(pygame.FINGERUP), 100)
    entrada.evento(dedo(pygame.FINGERDOWN, identidad=2), 200)
    # A los 700 ms vencen a la vez el toque pendiente y el nuevo mantenimiento.
    entrada.avanzar(700)
    assert [g.tipo for g in app.gestos] == ["toque", "cancelar"]


def test_eventos_que_no_son_dedos_no_se_consumen():
    _app, entrada = adaptador()
    assert not entrada.evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))


@pytest.mark.parametrize("densidad", [0, -1, math.nan, math.inf, True, "3"])
def test_densidad_invalida_se_rechaza(densidad):
    with pytest.raises(ValueError):
        EntradaGestosPygame(AppFalsa(), densidad=densidad)


class FuncionSDL:
    def __init__(self, llamada):
        self.llamada = llamada
        self.llamadas = []

    def __call__(self, *args):
        self.llamadas.append(args)
        return self.llamada(*args)


def sdl_falso(ddpi=420.0, hdpi=400.0, vdpi=440.0, resultado_dpi=0, resultado_hint=1):
    def hint(nombre, valor):
        return resultado_hint

    def dpi(_indice, diagonal, horizontal, vertical):
        diagonal._obj.value = ddpi
        horizontal._obj.value = hdpi
        vertical._obj.value = vdpi
        return resultado_dpi

    return SimpleNamespace(
        SDL_SetHint=FuncionSDL(hint),
        SDL_GetDisplayDPI=FuncionSDL(dpi),
    )


def test_crear_entrada_android_configura_hint_y_densidad_logica(monkeypatch):
    sdl = sdl_falso()
    monkeypatch.setattr(gestos_pygame, "cargar_biblioteca", lambda _nombre: sdl)
    entrada = crear_entrada_android(AppFalsa())
    assert entrada.densidad == pytest.approx(2.625)
    assert entrada.origen_densidad == "SDL_densityDpi"
    assert sdl.SDL_SetHint.llamadas == [(b"SDL_TOUCH_MOUSE_EVENTS", b"0")]


def test_crear_entrada_android_usa_dpi_fisico_solo_como_reserva(monkeypatch):
    sdl = sdl_falso(ddpi=0.0)
    monkeypatch.setattr(gestos_pygame, "cargar_biblioteca", lambda _nombre: sdl)
    entrada = crear_entrada_android(AppFalsa())
    assert entrada.densidad == pytest.approx(2.625)
    assert entrada.origen_densidad == "SDL_dpi_fisico_reserva"


def test_crear_entrada_android_registra_y_sobrevive_a_un_dpi_no_disponible(monkeypatch, capsys):
    sdl = sdl_falso(resultado_dpi=-1)
    monkeypatch.setattr(gestos_pygame, "cargar_biblioteca", lambda _nombre: sdl)
    entrada = crear_entrada_android(AppFalsa())
    assert entrada.densidad == 1.0
    assert entrada.origen_densidad == "reserva_no_disponible"
    salida = capsys.readouterr().err
    assert "PUERTOBRAVO_TOUCH_AVISO" in salida
    assert "reserva" in salida


def test_crear_entrada_android_registra_y_sobrevive_a_sdl_no_disponible(monkeypatch, capsys):
    def no_disponible(_nombre):
        raise OSError("SDL no está")

    monkeypatch.setattr(gestos_pygame, "cargar_biblioteca", no_disponible)
    entrada = crear_entrada_android(AppFalsa())
    assert entrada.densidad == 1.0
    assert "SDL no está" in capsys.readouterr().err


def test_crear_entrada_android_tolera_oserror_dentro_de_las_llamadas_sdl(monkeypatch, capsys):
    sdl = sdl_falso()

    def falla(*_args):
        raise OSError("llamada SDL no disponible")

    sdl.SDL_SetHint = FuncionSDL(falla)
    sdl.SDL_GetDisplayDPI = FuncionSDL(falla)
    monkeypatch.setattr(gestos_pygame, "cargar_biblioteca", lambda _nombre: sdl)
    entrada = crear_entrada_android(AppFalsa())
    assert entrada.densidad == 1.0
    assert capsys.readouterr().err.count("llamada SDL no disponible") == 2
