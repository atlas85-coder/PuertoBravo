"""Contrato de voz, historial y estado triestado con una salida falsa."""
from types import SimpleNamespace

from juego.voz import Voz


class SalidaFalsa:
    def __init__(self):
        self.dicho = []
        self.textos_braille = []
        self.cortes = 0
        self.ajustes = {}
        self.object = SimpleNamespace(Status=SimpleNamespace(RunningState=1))

    def speak(self, texto, interrupt=False):
        self.dicho.append((texto, interrupt))
        if interrupt:
            self.cortes += 1
        self.object.Status.RunningState = 2 if texto else 1

    def braille(self, texto):
        self.textos_braille.append(texto)

    def callar(self):
        self.cortes += 1
        self.object.Status.RunningState = 1

    def set_rate(self, valor):
        self.ajustes["velocidad"] = valor

    def set_pitch(self, valor):
        self.ajustes["tono"] = valor

    def set_volume(self, valor):
        self.ajustes["volumen"] = valor


def _voz(sapi=False):
    voz = Voz(muda=True)                   # no abre NVDA, JAWS ni SAPI
    voz.muda = False
    voz.sapi = sapi
    voz.salida = SalidaFalsa()
    return voz


def test_decir_conserva_texto_interrupcion_historial_braille_y_ducking():
    voz = _voz()
    avisos = []
    voz.al_hablar = avisos.append
    voz.decir("Hola, camión.", True)
    assert voz.salida.dicho == [("Hola, camión.", True)]
    assert voz.salida.textos_braille == ["Hola, camión."]
    assert list(voz.historial) == ["Hola, camión."]
    assert avisos == ["Hola, camión."]

    voz.decir("Solo al historial.", hablar=False)
    assert list(voz.historial) == ["Hola, camión.", "Solo al historial."]
    assert voz.salida.dicho == [("Hola, camión.", True)]
    assert voz.salida.textos_braille == ["Hola, camión."]
    assert avisos == ["Hola, camión.", "Solo al historial."]


def test_mostrar_va_al_historial_y_braille_pero_no_usa_tts():
    voz = _voz()
    voz.mostrar("Texto de una voz grabada.")
    assert voz.salida.dicho == []
    assert voz.salida.textos_braille == ["Texto de una voz grabada."]
    assert voz.salida.cortes == 1
    assert voz.ultimo() == "Texto de una voz grabada."


def test_hablando_distingue_verdadero_falso_y_desconocido():
    voz = Voz(muda=True)
    assert voz.hablando() is None
    voz.muda = False
    voz.salida = SalidaFalsa()
    voz.sapi = False
    assert voz.hablando() is None           # con lector no se sabe cuándo termina
    voz.sapi = True
    voz.salida.object.Status.RunningState = 2
    assert voz.hablando() is True
    voz.salida.object.Status.RunningState = 1
    assert voz.hablando() is False
    voz.salida.object.Status.RunningState = "roto"
    assert voz.hablando() is None
    voz.salida = None
    assert voz.hablando() is None


def test_los_ajustes_conservan_los_limites_y_no_tocan_al_lector():
    voz = _voz(sapi=True)
    voz.ajustar_sapi(25, -20, 140)
    assert voz.salida.ajustes == {"velocidad": 10, "tono": -10, "volumen": 100}
    voz.sapi = False
    voz.salida.ajustes.clear()
    voz.ajustar_sapi(1, 2, 3)
    assert voz.salida.ajustes == {}
    assert voz._ajustes == (1, 2, 3)


def test_repasar_no_duplica_el_historial_y_conserva_los_bordes():
    voz = _voz()
    voz.decir("Uno.")
    voz.decir("Dos.")
    original = list(voz.historial)
    voz.repasar(-1)
    assert voz.cursor == 0 and list(voz.historial) == original
    assert voz.salida.dicho[-1] == ("Uno.", True)
    voz.repasar(-1)
    assert voz.cursor == 0 and list(voz.historial) == original
    assert voz.salida.dicho[-1][0].endswith("Uno.")
    voz.repasar_extremo(True)
    assert voz.cursor == 1 and list(voz.historial) == original
    assert voz.salida.dicho[-1][0].endswith("Dos.")
