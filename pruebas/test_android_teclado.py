"""Teclado nativo Android: puente, cola y receta (host, sin teléfono)."""
import os

import pytest

from juego import rutas
from juego.teclado_android import DialogoTextoAndroid

pytestmark = pytest.mark.unit


class _ClaseFalsa:
    llamadas = []

    @classmethod
    def mostrar(cls, actividad, titulo, etiqueta, inicial, tipo, maximo, receptor):
        cls.llamadas.append((titulo, inicial, tipo, maximo))
        receptor.onResultado(True, "José áéí")


def _dependencias():
    return {"activity": object(), "PythonJavaClass": object,
            "java_method": lambda firma: (lambda f: f),
            "autoclass": lambda nombre: _ClaseFalsa}


def test_dialogo_devuelve_texto_sin_bloquear(capsys):
    dialogo = DialogoTextoAndroid(dependencias=_dependencias())
    assert dialogo.abrir("Tu nombre", "Jo", maximo=20)
    assert _ClaseFalsa.llamadas[-1] == ("Tu nombre", "Jo", "texto", 20)
    assert dialogo.recoger() == (True, "José áéí")
    assert dialogo.recoger() is None
    assert "José" not in capsys.readouterr().err      # nunca el texto tecleado en logcat


def test_contrasena_y_fallo_para_respaldo():
    dialogo = DialogoTextoAndroid(dependencias=_dependencias())
    assert dialogo.abrir("Clave", secreto=True)
    assert _ClaseFalsa.llamadas[-1][2] == "contrasena"
    roto = DialogoTextoAndroid(dependencias={"activity": object()})
    assert roto.abrir("Nombre") is False               # quien llama usa SDL y lo dice


def test_receta_y_java_accesible():
    base = os.path.join(rutas.base(), "android", "recipes", "pb_teclado")
    java = open(os.path.join(base, "PuertoBravoTeclado.java"), encoding="utf-8").read()
    for pieza in ("AlertDialog", "EditText", "setLabelFor", "setContentDescription",
                  "TYPE_TEXT_VARIATION_PASSWORD", "LengthFilter", "showSoftInput",
                  "setOnCancelListener", "PUERTOBRAVO_TECLADO"):
        assert pieza in java
    receta = open(os.path.join(base, "__init__.py"), encoding="utf-8").read()
    assert 'name = "pb_teclado"' in receta


def test_opcion_de_menu_se_crea(monkeypatch):
    # juego.menus importa pygame al cargarse, pero crear una Opcion no lo usa:
    # en el host de la compilación Android no hay pygame y basta un módulo vacío
    # para que el __init__ se ejecute de verdad (un NameError ahí debe fallar).
    import importlib.util
    import sys
    import types
    if importlib.util.find_spec("pygame") is None:
        monkeypatch.setitem(sys.modules, "pygame", types.ModuleType("pygame"))
    from juego.menus import Opcion
    assert Opcion("Nueva partida").texto == "Nueva partida"
