"""Esquema JSON de gestos; el transporte estricto se prueba además en test_puente."""
import math

import pytest

from juego import puente
from juego.gestos_entrada import Gesto as GestoDelTraductor
from juego.gestos_modelo import Gesto
from juego.gestos_protocolo import (
    a_mensaje,
    codificar_gesto,
    decodificar_gesto,
    desde_mensaje,
)


def test_el_modelo_compartido_conserva_la_importacion_anterior():
    assert GestoDelTraductor is Gesto


@pytest.mark.parametrize("gesto", [
    Gesto("toque", 1),
    Gesto("toque", 2),
    Gesto("toque", 3),
    Gesto("doble_toque", 1),
    Gesto("deslizamiento", 1, "arriba"),
    Gesto("deslizamiento", 2, "izquierda"),
    Gesto("deslizamiento", 3, "abajo"),
    Gesto("toque", 3, modificador="mayus"),
    Gesto("deslizamiento", 3, "arriba", modificador="shift"),
    Gesto("mantenimiento", 1, fase="inicio"),
    Gesto("mantenimiento", 1, fase="fin"),
    Gesto("mantenimiento", 2, fase="cancelar"),
    Gesto("arrastre", 1, fase="inicio", x=0.5, y=-0.25),
    Gesto("arrastre", 1, fase="mover", x=-1.0, y=1.0),
    Gesto("arrastre", 1, fase="fin"),
    Gesto("cancelar"),
])
def test_roundtrip_json_de_todos_los_gestos(gesto):
    trama = codificar_gesto(gesto)
    assert trama.endswith(b"\n") and not trama.endswith(b"\r\n")
    assert trama.count(b"\n") == 1
    assert decodificar_gesto(trama) == gesto
    mensaje = puente.decodificar(trama)
    assert mensaje["t"] == "gesto" and mensaje["v"] == 1
    assert mensaje["tipo"] == gesto.tipo


def test_los_valores_por_defecto_son_explicitos_al_codificar():
    mensaje = a_mensaje(Gesto("toque"))
    assert mensaje == {
        "t": "gesto", "v": 1, "tipo": "toque", "dedos": 1,
        "direccion": None, "fase": "pulso", "x": 0.0, "y": 0.0,
        "modificador": None,
    }
    assert desde_mensaje({"t": "gesto", "v": 1, "tipo": "toque"}) == Gesto("toque")


@pytest.mark.parametrize("mensaje", [
    {"t": "otro", "v": 1, "tipo": "toque"},
    {"t": "gesto", "tipo": "toque"},
    {"t": "gesto", "v": 2, "tipo": "toque"},
    {"t": "gesto", "v": True, "tipo": "toque"},
    {"t": "gesto", "v": 1},
    {"t": "gesto", "v": 1, "tipo": "toque", "extra": 1},
    {"t": "gesto", "v": 1, "tipo": "desconocido"},
    {"t": "gesto", "v": 1, "tipo": []},
    {"t": "gesto", "v": 1, "tipo": "toque", "dedos": 0},
    {"t": "gesto", "v": 1, "tipo": "toque", "dedos": 4},
    {"t": "gesto", "v": 1, "tipo": "toque", "dedos": True},
    {"t": "gesto", "v": 1, "tipo": "toque", "dedos": 1.0},
    {"t": "gesto", "v": 1, "tipo": "toque", "direccion": "arriba"},
    {"t": "gesto", "v": 1, "tipo": "deslizamiento", "direccion": None},
    {"t": "gesto", "v": 1, "tipo": "deslizamiento", "direccion": "diagonal"},
    {"t": "gesto", "v": 1, "tipo": "toque", "fase": "inicio"},
    {"t": "gesto", "v": 1, "tipo": "toque", "x": 1},
    {"t": "gesto", "v": 1, "tipo": "toque", "x": True},
    {"t": "gesto", "v": 1, "tipo": "toque", "x": "0"},
    {"t": "gesto", "v": 1, "tipo": "toque", "modificador": "ctrl"},
    {"t": "gesto", "v": 1, "tipo": "mantenimiento", "dedos": 3, "fase": "inicio"},
    {"t": "gesto", "v": 1, "tipo": "mantenimiento", "fase": "pulso"},
    {"t": "gesto", "v": 1, "tipo": "mantenimiento", "fase": "inicio", "modificador": "mayus"},
    {"t": "gesto", "v": 1, "tipo": "arrastre", "dedos": 2, "fase": "inicio"},
    {"t": "gesto", "v": 1, "tipo": "arrastre", "fase": "pulso"},
    {"t": "gesto", "v": 1, "tipo": "cancelar", "fase": "cancelar"},
    {"t": "gesto", "v": 1, "tipo": "cancelar", "x": 1},
])
def test_esquema_rechaza_mensajes_invalidos(mensaje):
    with pytest.raises(puente.ErrorProtocolo):
        desde_mensaje(mensaje)


@pytest.mark.parametrize("valor", [math.nan, math.inf, -math.inf])
def test_los_ejes_no_finitos_se_rechazan_tanto_al_codificar_como_al_decodificar(valor):
    with pytest.raises(puente.ErrorProtocolo):
        codificar_gesto(Gesto("arrastre", 1, fase="mover", x=valor))
    with pytest.raises(puente.ErrorProtocolo):
        desde_mensaje({"t": "gesto", "v": 1, "tipo": "arrastre", "fase": "mover", "x": valor})


def test_el_puente_sigue_rechazando_duplicados_y_json_no_finito():
    with pytest.raises(puente.ErrorProtocolo):
        decodificar_gesto(b'{"t":"gesto","t":"gesto","v":1,"tipo":"toque"}\n')
    with pytest.raises(puente.ErrorProtocolo):
        decodificar_gesto(b'{"t":"gesto","v":1,"tipo":"arrastre","fase":"mover","x":1e999}\n')


def test_codificar_tambien_valida_el_objeto_antes_de_serializar():
    with pytest.raises(puente.ErrorProtocolo):
        codificar_gesto(Gesto("toque", 0))
    with pytest.raises(puente.ErrorProtocolo):
        codificar_gesto(object())
