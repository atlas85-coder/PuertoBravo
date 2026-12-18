"""Pruebas del parche de pygame-ce; no compilan ni simulan Android."""
from contextlib import nullcontext
import importlib.util
from pathlib import Path
import sys
import types

import pytest


_FUENTE_SETUP = """import os
import platform
import distutils
import distutils.ccompiler

avx2_filenames = ['simd_blitters_avx2', 'simd_transform_avx2', 'simd_surface_fill_avx2']
compiler_options = {
    'unix': ('-mavx2',),
    'msvc': ('/arch:AVX2',)
}

def spawn(self, cmd, **kwargs):
    should_use_avx2 = False
    machine_name = platform.machine()
    if ((machine_name.startswith(("x86", "i686")) or
        machine_name.lower() == "amd64") and
            os.environ.get("MAC_ARCH") != "arm64"):
        should_use_avx2 = True

    if should_use_avx2:
        extra_options = compiler_options.get(self.compiler_type)
        if extra_options is not None:
            for argument in reversed(cmd):
                if not argument.endswith(self.obj_extension):
                    continue
                for filename in avx2_filenames:
                    off_end = -len(self.obj_extension)
                    off_start = -len(filename) + off_end
                    if argument.endswith(filename, off_start, off_end):
                        if self.compiler_type == 'bcpp':
                            cmd[-1:-1] = extra_options
                        else:
                            cmd += extra_options
                break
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


def test_parche_distutils_y_avx2_es_idempotente(monkeypatch):
    modulo = _cargar_receta(monkeypatch)
    parcheado = modulo._parchar_setup(_FUENTE_SETUP)
    assert "import distutils.spawn\n" in parcheado
    assert "distutils.spawn.spawn(cmd, dry_run=self.dry_run, **kwargs)" in parcheado
    assert "distutils.ccompiler.spawn(cmd" not in parcheado
    assert 'should_use_avx2 = os.environ.get("PYGAME_ANDROID") != "TRUE"' in parcheado
    assert "        should_use_avx2 = True\n" not in parcheado
    assert modulo._parchar_setup(parcheado) == parcheado


def test_parche_distutils_rechaza_fuente_ambigua_o_irreconocible(monkeypatch):
    modulo = _cargar_receta(monkeypatch)
    with pytest.raises(RuntimeError, match="No se pudo aplicar"):
        modulo._parchar_setup("import distutils.ccompiler\n")
    with pytest.raises(RuntimeError, match="no es única"):
        modulo._parchar_setup(_FUENTE_SETUP + "\n" + _FUENTE_SETUP)
    deteccion_duplicada = _FUENTE_SETUP.replace(
        "        should_use_avx2 = True\n",
        "        should_use_avx2 = True\n        should_use_avx2 = True\n",
    )
    with pytest.raises(RuntimeError, match="detección AVX2.*no es única"):
        modulo._parchar_setup(deteccion_duplicada)


def test_avx2_se_desactiva_solo_para_android(monkeypatch):
    import distutils.spawn
    import platform

    modulo = _cargar_receta(monkeypatch)
    espacio = {}
    exec(compile(modulo._parchar_setup(_FUENTE_SETUP), "<setup_parcheado>", "exec"), espacio)
    compilador = types.SimpleNamespace(compiler_type="unix", obj_extension=".o", dry_run=False)
    comandos = []

    def capturar(comando, **kwargs):
        comandos.append(list(comando))

    def compilar():
        comando = [
            "clang", "-c", "src_c/simd_blitters_avx2.c",
            "-o", "simd_blitters_avx2.o",
        ]
        espacio["spawn"](compilador, comando)
        return comandos[-1]

    monkeypatch.setattr(distutils.spawn, "spawn", capturar)
    monkeypatch.setattr(platform, "machine", lambda: "x86_64")
    monkeypatch.delenv("MAC_ARCH", raising=False)
    monkeypatch.setenv("PYGAME_ANDROID", "TRUE")
    assert "-mavx2" not in compilar()

    monkeypatch.delenv("PYGAME_ANDROID")
    assert compilar()[-1] == "-mavx2"


def _preparar_instalacion(modulo, tmp_path, extensiones):
    """Crea cabeceras ELF mínimas sintéticas sólo para probar la instalación."""
    import struct

    build_dir = tmp_path / "build"
    origen = build_dir / "android-build" / "lib.prueba" / "pygame"
    for extension in extensiones:
        ruta = origen / (extension + ".cpython-314-x86_64-linux-gnu.so")
        ruta.parent.mkdir(parents=True, exist_ok=True)
        cabecera = bytearray(20)
        cabecera[:7] = b"\x7fELF\x02\x01\x01"
        struct.pack_into("<H", cabecera, 18, 183)
        ruta.write_bytes(cabecera)
    instalacion = tmp_path / "instalacion"
    instalacion.mkdir()
    receta = object.__new__(modulo.PygameCERecipe)
    receta.ctx = types.SimpleNamespace(
        python_recipe=types.SimpleNamespace(version="3.14.2"),
        get_python_install_dir=lambda _arch: str(instalacion),
    )
    arch = types.SimpleNamespace(arch="arm64-v8a")
    return receta, arch, build_dir, instalacion


def test_instalacion_distingue_controller_de_controller_old(monkeypatch, tmp_path):
    modulo = _cargar_receta(monkeypatch)
    extensiones = (
        "_sdl2/controller", "_sdl2/controller_old",
        "font", "mixer", "display", "event",
    )
    receta, arch, build_dir, instalacion = _preparar_instalacion(
        modulo, tmp_path, extensiones,
    )
    receta._install_built_package(arch, str(build_dir))
    suffix = modulo.PygameCERecipe._suffix(arch, "3.14.2")
    for extension in extensiones:
        assert (instalacion / "pygame" / (extension + suffix)).is_file()
    assert not list(instalacion.rglob("*x86_64-linux-gnu.so"))


def test_instalacion_no_sustituye_controller_por_controller_old(monkeypatch, tmp_path):
    modulo = _cargar_receta(monkeypatch)
    receta, arch, build_dir, _instalacion = _preparar_instalacion(
        modulo, tmp_path,
        ("_sdl2/controller_old", "font", "mixer", "display", "event"),
    )
    with pytest.raises(RuntimeError, match="candidatos.*controller_old") as error:
        receta._install_built_package(arch, str(build_dir))
    assert "controller_old.cpython-314-aarch64-linux-android.so" in str(error.value)
