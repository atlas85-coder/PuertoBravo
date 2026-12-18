"""Pruebas del parche de pygame-ce; no compilan ni simulan Android."""
from contextlib import nullcontext
import importlib.util
from pathlib import Path
import sys
import types

import pytest


_FUENTE_SETUP = """import distutils
import distutils.ccompiler

def spawn(self, cmd, **kwargs):
    distutils.ccompiler.spawn(cmd, dry_run=self.dry_run, **kwargs)
"""


def _cargar_receta(monkeypatch):
    """Carga la receta real sin instalar p4a en el entorno de pruebas PC."""
    paquete = types.ModuleType("pythonforandroid")
    paquete.__path__ = []
    logger = types.ModuleType("pythonforandroid.logger")
    logger.info = lambda *args, **kwargs: None
    logger.shprint = lambda *args, **kwargs: None
    recipe = types.ModuleType("pythonforandroid.recipe")

    class BaseRecipe:
        pass

    recipe.CompiledComponentsPythonRecipe = BaseRecipe
    recipe.Recipe = BaseRecipe
    toolchain = types.ModuleType("pythonforandroid.toolchain")
    toolchain.current_directory = nullcontext
    modulos = {
        "pythonforandroid": paquete,
        "pythonforandroid.logger": logger,
        "pythonforandroid.recipe": recipe,
        "pythonforandroid.toolchain": toolchain,
        "sh": types.ModuleType("sh"),
    }
    for nombre, modulo in modulos.items():
        monkeypatch.setitem(sys.modules, nombre, modulo)
    ruta = Path(__file__).resolve().parents[1] / "android" / "recipes" / "pygame_ce" / "__init__.py"
    spec = importlib.util.spec_from_file_location("_receta_pygame_ce_bajo_prueba", ruta)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_parche_distutils_spawn_es_idempotente(monkeypatch):
    modulo = _cargar_receta(monkeypatch)
    parcheado = modulo._parchar_setup(_FUENTE_SETUP)
    assert "import distutils.spawn\n" in parcheado
    assert "distutils.spawn.spawn(cmd, dry_run=self.dry_run, **kwargs)" in parcheado
    assert "distutils.ccompiler.spawn(cmd" not in parcheado
    assert modulo._parchar_setup(parcheado) == parcheado


def test_parche_distutils_rechaza_fuente_ambigua_o_irreconocible(monkeypatch):
    modulo = _cargar_receta(monkeypatch)
    with pytest.raises(RuntimeError, match="No se pudo aplicar"):
        modulo._parchar_setup("import distutils.ccompiler\n")
    with pytest.raises(RuntimeError, match="no es única"):
        modulo._parchar_setup(_FUENTE_SETUP + "\n" + _FUENTE_SETUP)
