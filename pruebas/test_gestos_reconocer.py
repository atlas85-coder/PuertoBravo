"""Pruebas sintéticas del recognizer de referencia; no capturan un dispositivo."""
import math

import pytest

from juego.gestos_modelo import Gesto
from juego.gestos_reconocer import Contacto, RecognizadorGestosSimulado


def c(identidad, fase, x, y, tiempo):
    return Contacto(identidad, fase, x, y, tiempo)


def enviar(reconocedor, *contactos):
    salida = []
    for contacto in contactos:
        salida.extend(reconocedor.recibir(contacto))
    return salida


def resumen(eventos):
    return [(e.tipo, e.dedos, e.direccion, e.fase, e.modificador) for e in eventos]


def toque_simple(reconocedor, identidad=1, inicio=0.0, x=0.0, y=0.0):
    return enviar(reconocedor, c(identidad, "abajo", x, y, inicio),
                  c(identidad, "arriba", x, y, inicio + 100))


def test_toque_simple_espera_la_ventana_y_doble_toque_la_sustituye():
    r = RecognizadorGestosSimulado()
    assert toque_simple(r) == []
    assert r.avanzar(400) == [Gesto("toque", 1)]

    r = RecognizadorGestosSimulado()
    assert toque_simple(r, inicio=0) == []
    salida = enviar(r, c(1, "abajo", 0, 0, 200), c(1, "arriba", 0, 0, 250))
    assert salida == [Gesto("doble_toque", 1)]
    assert r.avanzar(1000) == []


@pytest.mark.parametrize("inicio_segundo,fin_segundo", [(350, 400), (400, 400)])
def test_doble_toque_en_el_limite_de_la_ventana(inicio_segundo, fin_segundo):
    r = RecognizadorGestosSimulado()
    toque_simple(r, inicio=0)
    salida = enviar(r, c(1, "abajo", 0, 0, inicio_segundo),
                    c(1, "arriba", 0, 0, fin_segundo))
    assert salida == [Gesto("doble_toque", 1)]
    assert r.avanzar(1000) == []


def test_doble_toque_fuera_de_tiempo_no_fusiona_los_toques():
    r = RecognizadorGestosSimulado()
    toque_simple(r, inicio=0)
    salida = enviar(r, c(1, "abajo", 0, 0, 350), c(1, "arriba", 0, 0, 401))
    assert salida == [Gesto("toque", 1)]
    assert r.avanzar(701) == [Gesto("toque", 1)]


def test_toques_de_dos_y_tres_dedos_no_usan_la_espera_del_doble():
    for dedos in (2, 3):
        r = RecognizadorGestosSimulado()
        contactos = []
        for i in range(dedos):
            contactos.append(c(i + 1, "abajo", i * 10, 0, 0))
        for i in range(dedos):
            contactos.append(c(i + 1, "arriba", i * 10, 0, 100))
        assert enviar(r, *contactos) == [Gesto("toque", dedos)]


def test_deslizamiento_respeta_el_limite_de_48_dp():
    r = RecognizadorGestosSimulado()
    salida = enviar(r, c(1, "abajo", 0, 0, 0), c(1, "mover", 47.9, 0, 50),
                    c(1, "arriba", 47.9, 0, 100))
    assert salida == []
    assert r.avanzar(400) == [Gesto("toque", 1)]

    r = RecognizadorGestosSimulado()
    salida = enviar(r, c(1, "abajo", 0, 0, 0), c(1, "mover", 48, 0, 50),
                    c(1, "arriba", 48, 0, 100))
    assert salida == [Gesto("deslizamiento", 1, "derecha")]


@pytest.mark.parametrize("dx,dy,direccion", [
    (0, -60, "arriba"), (0, 60, "abajo"), (-60, 0, "izquierda"), (60, 0, "derecha"),
])
def test_direcciones_de_deslizamiento(dx, dy, direccion):
    r = RecognizadorGestosSimulado()
    salida = enviar(r, c(1, "abajo", 0, 0, 0), c(1, "mover", dx, dy, 50),
                    c(1, "arriba", dx, dy, 100))
    assert salida == [Gesto("deslizamiento", 1, direccion)]


def test_deslizamientos_de_dos_y_tres_dedos():
    for dedos, direccion in ((2, "abajo"), (2, "izquierda"), (3, "arriba"), (3, "abajo")):
        r = RecognizadorGestosSimulado()
        dx, dy = {"abajo": (0, 60), "izquierda": (-60, 0), "arriba": (0, -60)}[direccion]
        contactos = [c(i + 1, "abajo", i * 10, 0, 0) for i in range(dedos)]
        contactos += [c(i + 1, "mover", i * 10 + dx, dy, 50) for i in range(dedos)]
        contactos += [c(i + 1, "arriba", i * 10 + dx, dy, 100) for i in range(dedos)]
        assert enviar(r, *contactos) == [Gesto("deslizamiento", dedos, direccion)]


def test_mantenimiento_en_el_limite_de_500_ms_y_suelta():
    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0))
    assert r.avanzar(499) == []
    assert r.avanzar(500) == [Gesto("mantenimiento", 1, fase="inicio")]
    assert enviar(r, c(1, "arriba", 0, 0, 600)) == [Gesto("mantenimiento", 1, fase="fin")]
    assert r.avanzar(1000) == []


def test_el_mantenimiento_mide_la_quietud_desde_el_ultimo_movimiento():
    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0), c(1, "mover", 10, 0, 100))
    assert r.avanzar(500) == []
    assert r.avanzar(599) == []
    assert r.avanzar(600) == [Gesto("mantenimiento", 1, fase="inicio")]


def test_una_muestra_sin_cambio_de_coordenada_no_reinicia_la_quietud():
    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0), c(1, "mover", 0, 0, 100))
    assert r.avanzar(500) == [Gesto("mantenimiento", 1, fase="inicio")]


def test_movimiento_en_el_instante_del_temporizador_no_emite_espacio_espurio():
    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0))
    salida = enviar(r, c(1, "mover", 60, 0, 500))
    assert all(e.tipo != "mantenimiento" for e in salida)
    salida = enviar(r, c(1, "arriba", 60, 0, 550))
    assert salida == [Gesto("deslizamiento", 1, "derecha")]


def test_la_coordenada_de_la_suelta_tambien_se_procesa_antes_del_temporizador():
    r = RecognizadorGestosSimulado()
    salida = enviar(r, c(1, "abajo", 0, 0, 0), c(1, "arriba", 60, 0, 600))
    assert salida == [Gesto("deslizamiento", 1, "derecha")]
    assert r.avanzar(1000) == []


def test_el_segundo_dedo_en_el_limite_no_activa_primero_el_mantenimiento_de_uno():
    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0))
    salida = enviar(r, c(2, "abajo", 10, 0, 500))
    assert all(e.tipo != "mantenimiento" for e in salida)
    assert r.avanzar(1000) == [Gesto("mantenimiento", 2, fase="inicio")]


def test_el_tercer_dedo_si_ve_un_modificador_ya_reconocido_en_el_limite():
    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0), c(2, "abajo", 10, 0, 0))
    salida = enviar(r, c(3, "abajo", 20, 0, 500))
    assert salida == [Gesto("mantenimiento", 2, fase="inicio")]
    assert enviar(r, c(3, "arriba", 20, 0, 550)) == [Gesto("toque", 1, modificador="mayus")]


def test_mantenimiento_de_dos_dedos_y_liberacion_al_quitar_uno():
    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0), c(2, "abajo", 10, 0, 0))
    assert r.avanzar(500) == [Gesto("mantenimiento", 2, fase="inicio")]
    assert enviar(r, c(1, "arriba", 0, 0, 600)) == [Gesto("mantenimiento", 2, fase="fin")]
    assert enviar(r, c(2, "arriba", 10, 0, 601)) == []


def test_deslizar_rapido_no_se_convierte_en_arrastre():
    r = RecognizadorGestosSimulado()
    salida = enviar(r, c(1, "abajo", 0, 0, 0), c(1, "mover", 48, 0, 50),
                    c(1, "arriba", 48, 0, 100))
    assert resumen(salida) == [("deslizamiento", 1, "derecha", "pulso", None)]


def test_candidato_mantenido_se_convierte_en_palanca_normalizada():
    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0), c(1, "mover", 48, 0, 50))
    inicio = r.avanzar(230)
    assert len(inicio) == 1 and inicio[0].tipo == "arrastre" and inicio[0].fase == "inicio"
    assert inicio[0].x == pytest.approx(0.5) and inicio[0].y == 0
    mover = enviar(r, c(1, "mover", 96, -96, 300))
    assert len(mover) == 1 and mover[0].fase == "mover"
    assert mover[0].x == pytest.approx(1.0) and mover[0].y == pytest.approx(1.0)
    fin = enviar(r, c(1, "arriba", 96, -96, 400))
    assert len(fin) == 1 and fin[0].fase == "fin"


def test_mantenimiento_que_después_arrastra_suelta_espacio_antes_de_mover():
    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0))
    assert r.avanzar(500)[0].tipo == "mantenimiento"
    salida = enviar(r, c(1, "mover", 60, 0, 550))
    assert resumen(salida) == [
        ("mantenimiento", 1, None, "cancelar", None),
        ("arrastre", 1, None, "inicio", None),
    ]
    assert enviar(r, c(1, "arriba", 60, 0, 600))[0].fase == "fin"


def test_tercer_dedo_con_dos_mantenidos_emite_combinacion_aprobada():
    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0), c(2, "abajo", 10, 0, 0))
    r.avanzar(500)
    salida = enviar(r, c(3, "abajo", 20, 0, 550), c(3, "arriba", 20, 0, 600))
    assert salida == [Gesto("toque", 1, modificador="mayus")]
    assert enviar(r, c(1, "arriba", 0, 0, 700)) == [Gesto("mantenimiento", 2, fase="fin")]
    assert enviar(r, c(2, "arriba", 10, 0, 701)) == []


def test_tercer_dedo_desliza_vertical_pero_no_inventa_horizontal():
    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0), c(2, "abajo", 10, 0, 0))
    r.avanzar(500)
    salida = enviar(r, c(3, "abajo", 20, 0, 550), c(3, "mover", 20, -60, 575),
                    c(3, "arriba", 20, -60, 600))
    assert salida == [Gesto("deslizamiento", 1, "arriba", modificador="mayus")]

    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0), c(2, "abajo", 10, 0, 0))
    r.avanzar(500)
    salida = enviar(r, c(3, "abajo", 20, 0, 550), c(3, "mover", 80, 0, 575),
                    c(3, "arriba", 80, 0, 600))
    assert salida == []


def test_tres_dedos_simultaneos_no_se_confunden_con_el_tercero_modificado():
    r = RecognizadorGestosSimulado()
    contactos = [c(i + 1, "abajo", i * 10, 0, 0) for i in range(3)]
    contactos += [c(i + 1, "arriba", i * 10, 0, 100) for i in range(3)]
    assert enviar(r, *contactos) == [Gesto("toque", 3)]


def test_cancelar_foco_y_contacto_reinicia_y_emite_cancelacion_global():
    for metodo in ("cancelar", "perder_foco"):
        r = RecognizadorGestosSimulado()
        enviar(r, c(1, "abajo", 0, 0, 0))
        r.avanzar(500)
        salida = getattr(r, metodo)(600)
        assert salida == [Gesto("cancelar")]
        assert r.avanzar(1000) == []
        toque_simple(r, inicio=1100)
        assert r.avanzar(1500) == [Gesto("toque", 1)]

    r = RecognizadorGestosSimulado()
    enviar(r, c(1, "abajo", 0, 0, 0))
    assert enviar(r, c(1, "cancelar", 0, 0, 100)) == [Gesto("cancelar")]


def test_cancelar_descarta_un_toque_pendiente_de_doble():
    r = RecognizadorGestosSimulado()
    toque_simple(r)
    assert r.cancelar(200) == [Gesto("cancelar")]
    assert r.avanzar(1000) == []


def test_entradas_invalidas_no_producen_eventos_no_finitos():
    r = RecognizadorGestosSimulado()
    with pytest.raises(ValueError):
        r.recibir(c(1, "abajo", math.nan, 0, 0))
    with pytest.raises(ValueError):
        r.recibir(c(1, "abajo", 0, 0, 10))
        r.recibir(c(1, "mover", 0, 0, 9))
    with pytest.raises(ValueError):
        r.recibir(c(1, "abajo", 0, 0, 0))
        r.recibir(c(1, "abajo", 0, 0, 1))
    with pytest.raises(ValueError):
        r.recibir(c(99, "arriba", 0, 0, 0))
    with pytest.raises(ValueError):
        r.recibir(Contacto(1, [], 0, 0, 0))


@pytest.mark.parametrize("kwargs", [
    {"umbral_dp": math.nan},
    {"umbral_dp": 10 ** 1000},
    {"mantenimiento_ms": "500"},
    {"radio_arrastre_dp": 0},
    {"arrastre_ms": -1},
])
def test_configuracion_invalida_se_rechaza(kwargs):
    with pytest.raises(ValueError):
        RecognizadorGestosSimulado(**kwargs)
