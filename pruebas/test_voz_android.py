"""Pruebas host de la cola TTS Android; no simulan un teléfono."""
from types import SimpleNamespace

import pygame
import pytest

from juego.app import App
from juego.config import POR_DEFECTO
from juego.voz import Voz
from juego.voz_android import COLA_MAX, SalidaTTSAndroid


class MotorFalso:
    def __init__(self):
        self.eventos = []
        self.llamadas = []
        self.cerrados = 0
        self.lecturas = 0

    def emitir(self, evento):
        self.eventos.append(evento)

    def recoger_eventos(self):
        self.lecturas += 1
        eventos, self.eventos = self.eventos, []
        return eventos

    def hablar(self, identificador, texto, interrumpir):
        self.llamadas.append(("hablar", identificador, texto, interrumpir))

    def parar(self):
        self.llamadas.append(("parar",))

    def liberar_foco(self):
        self.llamadas.append(("liberar_foco",))

    def set_rate(self, valor):
        self.llamadas.append(("set_rate", valor))

    def set_pitch(self, valor):
        self.llamadas.append(("set_pitch", valor))

    def set_volume(self, valor):
        self.llamadas.append(("set_volume", valor))

    def set_permitir_fondo(self, permitir):
        self.llamadas.append(("set_permitir_fondo", permitir))

    def cerrar(self):
        self.cerrados += 1
        self.llamadas.append(("cerrar",))


def _salida(lista=True):
    motor = MotorFalso()
    salida = SalidaTTSAndroid(motor, "es")
    if lista:
        motor.emitir(("init", 0))
        salida.paso()
    return salida, motor


def _hablas(motor):
    return [llamada for llamada in motor.llamadas if llamada[0] == "hablar"]


def _motor_en_app(app):
    """Sustituye sólo la salida; conserva el App, la configuración y las teclas reales."""
    salida, motor = _salida()
    voz = app.voz
    voz.muda = False
    voz.android = True
    voz.sapi = True
    voz.salida = salida
    voz.cfg = app.cfg
    return motor


def test_init_asincrona_conserva_pendientes_y_avanza_solo_con_done():
    salida, motor = _salida(lista=False)
    assert salida.speak("uno")
    assert salida.speak("dos")
    assert _hablas(motor) == []
    assert salida.hablando() is None

    motor.emitir(("init", 0))
    salida.paso()
    assert _hablas(motor) == [("hablar", "pb-1", "uno", False)]
    assert salida.hablando() is True

    motor.emitir(("progreso", "start", "pb-1", 0))
    motor.emitir(("progreso", "done", "pb-1", 0))
    salida.paso()
    assert _hablas(motor)[-1] == ("hablar", "pb-2", "dos", False)
    assert ("liberar_foco",) not in motor.llamadas

    motor.emitir(("progreso", "done", "pb-2", 0))
    salida.paso()
    assert salida.hablando() is False
    assert motor.llamadas[-1] == ("liberar_foco",)


def test_interrupcion_invalida_done_error_y_stop_tardios():
    salida, motor = _salida()
    salida.speak("vieja")
    salida.speak("que espera")
    salida.speak("nueva", interrupt=True)
    assert [llamada[0] for llamada in motor.llamadas] == ["hablar", "hablar"]
    assert ("parar",) not in motor.llamadas      # QUEUE_FLUSH ya cancela lo anterior
    assert _hablas(motor)[-1] == ("hablar", "pb-3", "nueva", True)

    for tipo in ("done", "error", "stop"):
        motor.emitir(("progreso", tipo, "pb-1", -1))
    motor.emitir(("progreso", "done", "pb-2", 0))
    salida.paso()
    assert salida.lista
    assert len(_hablas(motor)) == 2
    assert salida._actual.identificador == "pb-3"

    motor.emitir(("progreso", "done", "pb-3", 0))
    salida.paso()
    assert salida.hablando() is False


def test_error_de_una_frase_no_bloquea_la_siguiente():
    salida, motor = _salida()
    salida.speak("uno")
    salida.speak("dos")
    motor.emitir(("progreso", "error", "pb-1", -1))
    salida.paso()
    assert salida.lista
    assert _hablas(motor)[-1] == ("hablar", "pb-2", "dos", False)


def test_initFallida_no_acepta_texto_ni_lo_deja_pendiente():
    salida, motor = _salida(lista=False)
    motor.emitir(("init", -1))
    salida.paso()
    assert not salida.lista
    assert not salida.speak("no debe sonar")
    assert salida.pendientes == 0
    assert salida.hablando() is False       # no deja un diálogo seguida esperando para siempre
    assert _hablas(motor) == []


def test_stop_externo_cancela_pendientes_sin_reanudarlos():
    salida, motor = _salida()
    salida.speak("uno")
    salida.speak("dos")
    motor.emitir(("progreso", "stop", "pb-1", 1))
    salida.paso()
    assert salida.pendientes == 0
    assert len(_hablas(motor)) == 1
    assert ("parar",) not in motor.llamadas
    motor.emitir(("progreso", "done", "pb-2", 0))
    salida.paso()
    assert len(_hablas(motor)) == 1


def test_foco_ventana_y_audio_silencian_y_no_reanudan_lo_cancelado():
    salida, motor = _salida()
    salida.speak("uno")
    salida.speak("dos")
    salida.foco(False)
    assert salida.pendientes == 0
    assert not salida.speak("en segundo plano")
    motor.emitir(("progreso", "done", "pb-1", 0))
    salida.paso()
    salida.foco(True)
    assert len(_hablas(motor)) == 1

    salida.speak("tres")
    motor.emitir(("foco", -2))
    salida.paso()
    assert salida.pendientes == 0
    assert len(_hablas(motor)) == 2
    motor.emitir(("foco", 1))
    salida.paso()
    assert len(_hablas(motor)) == 2       # ganar foco no repite la frase cancelada
    salida.speak("cuatro")
    assert _hablas(motor)[-1][2] == "cuatro"


def test_permitir_fondo_conserva_la_cola_y_reactivar_callar_la_cancela():
    salida, motor = _salida()
    salida.configurar_fondo(True)
    salida.speak("uno")
    salida.foco(False)
    salida.speak("dos")
    assert ("parar",) not in motor.llamadas
    motor.emitir(("progreso", "done", "pb-1", 0))
    salida.paso()
    assert _hablas(motor)[-1][2] == "dos"       # la cola avanza aunque la ventana no tenga foco

    motor.emitir(("ciclo", "pausa"))
    salida.paso()
    assert ("parar",) not in motor.llamadas
    assert salida._actual.identificador == "pb-2"
    salida.configurar_fondo(False)
    assert salida.pendientes == 0
    assert salida._actual is None
    assert ("parar",) in motor.llamadas
    motor.emitir(("ciclo", "reanuda"))
    salida.paso()
    salida.foco(True)
    assert len(_hablas(motor)) == 2             # volver no reanuda lo cancelado


def test_voz_traslada_callar_sin_foco_a_la_salida_android():
    salida, motor = _salida()
    voz = Voz(muda=True, android=True)
    voz.muda = False
    voz.sapi = True
    voz.salida = salida
    voz.cfg = dict(POR_DEFECTO)
    voz.cfg["callar_sin_foco"] = False
    voz.decir("aviso en segundo plano")
    assert ("set_permitir_fondo", True) in motor.llamadas
    assert _hablas(motor)[-1][2] == "aviso en segundo plano"


def test_pausa_reanudacion_y_destruccion_tienen_ciclo_idempotente():
    salida, motor = _salida()
    salida.speak("uno")
    motor.emitir(("ciclo", "pausa"))
    salida.paso()
    assert not salida.speak("durante la pausa")
    motor.emitir(("ciclo", "reanuda"))
    salida.paso()
    assert len(_hablas(motor)) == 1
    salida.speak("dos")
    assert len(_hablas(motor)) == 2

    motor.emitir(("ciclo", "destruye"))
    salida.paso()
    salida.cerrar()
    assert motor.cerrados == 1
    assert motor.llamadas[-3:] == [("parar",), ("liberar_foco",), ("cerrar",)]
    assert salida.cerrada
    assert not salida.speak("después del cierre")
    lecturas = motor.lecturas
    salida.paso()
    assert motor.lecturas == lecturas


def test_cola_tiene_limite_y_los_ajustes_se_limitan():
    salida, motor = _salida(lista=False)
    for numero in range(COLA_MAX + 8):
        salida.speak(str(numero))
    assert salida.pendientes == COLA_MAX
    assert salida._pendientes[0].texto == "8"
    motor.emitir(("init", 0))
    salida.paso()
    assert _hablas(motor)[0][2] == "8"

    salida.set_rate(20)
    salida.set_pitch(0)
    salida.set_volume(-1)
    assert ("set_rate", 2.0) in motor.llamadas
    assert ("set_pitch", 0.5) in motor.llamadas
    assert ("set_volume", 0.0) in motor.llamadas


def test_voz_android_usa_tts_para_decir_pero_mostrar_no_lo_convierta():
    salida, motor = _salida()
    voz = Voz(muda=True, android=True)
    voz.muda = False
    voz.sapi = True
    voz.salida = salida
    voz.cfg = dict(POR_DEFECTO)
    voz.decir("En 50 metros, gira a la derecha.", canal="gps")
    assert _hablas(motor)[-1][2] == "En 50 metros, gira a la derecha."
    assert voz.historial[-1] == "En 50 metros, gira a la derecha."
    assert voz.canales == {}

    antes = len(_hablas(motor))
    voz.mostrar("Texto de una voz grabada.")
    assert len(_hablas(motor)) == antes
    assert voz.historial[-1] == "Texto de una voz grabada."


def test_fallo_al_crear_el_motor_no_deja_una_escena_esperando(monkeypatch):
    from juego import voz_android

    def fallar():
        raise RuntimeError("motor ausente")

    monkeypatch.setattr(voz_android, "crear_salida", fallar)
    voz = Voz(android=True)
    assert voz.salida is None
    assert voz.hablando() is False
    voz.decir("queda en el historial")
    assert voz.historial[-1] == "queda en el historial"


def test_voz_android_convierte_los_ajustes_sin_cambiar_los_de_escritorio():
    salida, motor = _salida(lista=False)
    voz = Voz(muda=True, android=True)
    voz.muda = False
    voz.sapi = True
    voz.salida = salida
    voz.ajustar_sapi(10, -10, 50)
    assert ("set_rate", 2.0) in motor.llamadas
    assert ("set_pitch", 0.5) in motor.llamadas
    assert ("set_volume", 0.5) in motor.llamadas
    assert voz._ajustes == (10, -10, 50)


def test_menu_navegacion_valor_y_ayuda_usan_una_sola_interrupcion_hasta_el_motor(robot):
    from juego.menus import Menu, Opcion

    app = robot.app
    motor = _motor_en_app(app)
    valor = [0]

    def texto():
        return f"Velocidad de la voz: {valor[0]}"

    def ajustar(delta):
        valor[0] += delta

    menu = Menu(app, "Opciones", [Opcion(texto, ajuste=ajustar, ayuda="Ajusta la velocidad de lectura."), Opcion("Volver")])
    app.abrir(menu)
    robot.tecla(pygame.K_DOWN)
    robot.tecla(pygame.K_UP)
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_F1)

    habladas = _hablas(motor)
    assert len(habladas) == 5
    assert all(llamada[3] is True for llamada in habladas)
    assert "Opciones" in habladas[0][2] and "Velocidad de la voz: 0" in habladas[0][2]
    assert habladas[1][2] == "Volver"
    assert habladas[2][2] == "Velocidad de la voz: 0"
    assert habladas[3][2] == "Velocidad de la voz: 1"
    assert habladas[4][2] == "Ajusta la velocidad de lectura."
    assert ("parar",) not in motor.llamadas       # QUEUE_FLUSH ya cancela la frase anterior


def test_seccion_compartida_y_opcion_dependiente_llegan_al_motor(robot):
    from juego import opciones_dep as dep
    from juego.menus import Opcion

    app = robot.app
    motor = _motor_en_app(app)
    app.cfg["combustible"] = False

    def cambiar(_delta):
        app.cfg["combustible"] = not app.cfg["combustible"]

    madre = dep.marcar(Opcion(lambda: "Combustible: " + ("sí" if app.cfg["combustible"] else "no"),
                              ajuste=cambiar, ayuda="Activa el consumo."), "combustible", "Combustible")
    hija = dep.marcar(Opcion("Opción dependiente"), None, "Opción dependiente", depende="combustible")
    registro_opciones = dep.Registro(app.cfg)
    registro_opciones.seccion("Prueba", [madre, hija])
    registro_opciones.preparar([])
    menu = dep.MenuSeccion(app, "Prueba", [madre, hija], registro_opciones)

    app.abrir(menu)
    robot.tecla(pygame.K_RIGHT)                 # aparece la hija y MenuSeccion lo anuncia
    robot.tecla(pygame.K_DOWN)                  # se lee la opción compartida recién visible
    robot.tecla(pygame.K_F1)

    textos = [llamada[2] for llamada in _hablas(motor)]
    assert any("Aparece 1 opción más" in texto for texto in textos)
    assert any(texto.startswith("Opción dependiente") for texto in textos)
    assert "Depende de" in textos[-1]
    assert ("parar",) not in motor.llamadas


def test_buscador_de_opciones_usa_el_mismo_camino_de_voz(robot):
    from juego import opciones_dep as dep
    from juego.menus import EntradaTexto, Menu, Opcion

    app = robot.app
    motor = _motor_en_app(app)
    opcion = dep.marcar(Opcion("Velocidad de la voz: normal"), "voz_velocidad", "Velocidad de la voz")
    registro_opciones = dep.Registro(app.cfg)
    registro_opciones.seccion("Voz", [opcion])
    registro_opciones.preparar([])

    dep.menu_buscar(app, registro_opciones)
    assert isinstance(app.pila[-1], EntradaTexto)
    for letra in "voz":
        robot.tecla(getattr(pygame, "K_" + letra), unicode=letra)
    robot.tecla(pygame.K_RETURN)

    assert isinstance(app.pila[-1], Menu)
    assert app.pila[-1].titulo.startswith("Opciones con voz:")
    textos = [llamada[2] for llamada in _hablas(motor)]
    assert any("Opciones con voz:" in texto and "Velocidad de la voz: normal" in texto for texto in textos)
    assert ("parar",) not in motor.llamadas


def _por_clave(opciones):
    encontradas = {}
    for opcion in opciones:
        clave = getattr(opcion, "clave", None)
        if clave:
            encontradas[clave] = opcion
        encontradas.update(_por_clave(getattr(opcion, "hijas", None) or []))
    return encontradas


@pytest.mark.parametrize("android", [False, True])
def test_menu_de_voz_separa_android_de_escritorio(robot, monkeypatch, android):
    from juego import menus_opciones

    monkeypatch.setattr(menus_opciones, "en_android", lambda: android)
    secciones = menus_opciones.opciones(robot.app, abrir=False, construir=True)
    seccion_voz = next(s for s in secciones if s.texto == "Voz")
    opciones = seccion_voz.hijas
    claves = _por_clave(opciones)
    textos = [o.texto for o in opciones]
    if android:
        assert any("voz de Android" in texto for texto in textos)
        assert not any("voz de Windows" in texto for texto in textos)
        assert "voz_sapi" not in claves
        assert not any(clave.startswith("voz_canal_") for clave in claves)
    else:
        assert any("voz de Windows" in texto for texto in textos)
        assert not any("voz de Android" in texto for texto in textos)
        assert "voz_sapi" in claves
        assert any(clave.startswith("voz_canal_") for clave in claves)


def test_en_android_un_sapi_heredado_no_hace_hablar_todos_los_numeros(robot, monkeypatch):
    from juego import menus_opciones

    monkeypatch.setattr(menus_opciones, "en_android", lambda: True)
    robot.app.cfg["voz_sapi"] = True
    dichos = []
    monkeypatch.setattr(robot.app, "decir", lambda texto, *args, **kwargs: dichos.append(texto))
    monkeypatch.setattr(robot.app, "aplicar_volumenes", lambda: None)
    secciones = menus_opciones.opciones(robot.app, abrir=False, construir=True)
    opciones = _por_clave(secciones)
    opciones["pack_ext_lejos_m"].ajuste(1)
    assert dichos == []
    opciones["voz_velocidad"].ajuste(1)
    assert len(dichos) == 1
    assert "Velocidad de la voz de Android" in dichos[0]


def test_foco_y_cierre_no_tocan_una_salida_de_escritorio():
    llamadas = []
    voz = Voz(muda=True, android=False)
    voz.salida = SimpleNamespace(foco=lambda valor: llamadas.append(("foco", valor)),
                                 cerrar=lambda: llamadas.append(("cerrar",)))
    voz.foco(False)
    voz.cerrar()
    assert llamadas == []
    assert voz.salida is not None


def test_app_notifica_foco_a_la_salida_sin_exigirla_en_las_pruebas_viejas():
    app = App.__new__(App)
    app.mando = SimpleNamespace(evento=lambda _evento: False)
    app.entrada_gestos = None
    app.cfg = {"teclas": {}}
    app.teclas = set()
    app.con_foco = True
    app.pila = []
    app.partida = None
    app.activo = True
    focos = []
    app.voz = SimpleNamespace(foco=focos.append)
    app.atender([pygame.event.Event(pygame.WINDOWFOCUSLOST)])
    app.atender([pygame.event.Event(pygame.WINDOWFOCUSGAINED)])
    assert focos == [False, True]
    assert app.con_foco
