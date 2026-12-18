"""Receta local de pygame-ce para el bootstrap SDL2 de python-for-android.

pygame-ce 2.5.8 rechaza Android en Meson.  Su setup.py legado todavía permite
cross-compilar; aquí se corrige la plantilla Android (que conserva rutas de
pygame 2.1), se generan los C de Cython y se instalan las extensiones con el
sufijo ABI de Android.  Es una receta de compilación, no una validación del
juego en un teléfono.
"""
from glob import glob
import os
from os.path import join
import re
import shutil
import struct

import sh

from pythonforandroid.logger import info, shprint
from pythonforandroid.recipe import CompiledComponentsPythonRecipe, Recipe
from pythonforandroid.toolchain import current_directory


def _parchar_setup(texto):
    """Adapta setup.py a setuptools moderno y al destino Android ARM64."""
    import_original = "import distutils.ccompiler\n"
    llamada_original = "distutils.ccompiler.spawn(cmd, dry_run=self.dry_run, **kwargs)"
    llamada_nueva = "distutils.spawn.spawn(cmd, dry_run=self.dry_run, **kwargs)"
    if texto.count(llamada_original) > 1:
        raise RuntimeError("La llamada distutils.ccompiler.spawn no es única")
    if llamada_original in texto:
        if texto.count(import_original) != 1:
            raise RuntimeError("No se reconoce el import distutils.ccompiler de pygame-ce")
        if "import distutils.spawn\n" not in texto:
            texto = texto.replace(import_original, import_original + "import distutils.spawn\n", 1)
        texto = texto.replace(llamada_original, llamada_nueva, 1)
    if texto.count(llamada_nueva) != 1 or "import distutils.spawn\n" not in texto:
        raise RuntimeError("No se pudo aplicar el parche distutils.spawn de pygame-ce")

    # setup.py detecta la CPU del host, no la del destino. En un host x86_64
    # añadiría -mavx2 aunque clang esté compilando para AArch64 Android.
    deteccion_original = "        should_use_avx2 = True\n"
    deteccion_android = "        should_use_avx2 = os.environ.get(\"PYGAME_ANDROID\") != \"TRUE\"\n"
    if texto.count(deteccion_original) > 1 or texto.count(deteccion_android) > 1:
        raise RuntimeError("La detección AVX2 de pygame-ce no es única")
    if deteccion_original in texto:
        if deteccion_android in texto:
            raise RuntimeError("La detección AVX2 de pygame-ce es ambigua")
        texto = texto.replace(deteccion_original, deteccion_android, 1)
    if texto.count(deteccion_android) != 1:
        raise RuntimeError("No se pudo desactivar AVX2 en Android")
    return texto


class PygameCERecipe(CompiledComponentsPythonRecipe):
    name = "pygame_ce"
    version = "2.5.8"
    url = "https://github.com/pygame-community/pygame-ce/archive/refs/tags/{version}.tar.gz"
    sha512sum = "edb68e87e3ed16b5b4a7948f7e86b4e68a1149cc1b904294ddbff3507922222da0b29829b4cb495489c763850b9f901f1a57639cce733f705c31b6ea35f9b8ec"
    site_packages_name = "pygame"
    depends = ["sdl2", "sdl2_image", "sdl2_mixer", "sdl2_ttf", "setuptools", "jpeg", "png"]
    call_hostpython_via_targetpython = False
    install_in_hostpython = False
    hostpython_prerequisites = ["setuptools>=75,<81", "cython==3.2.9"]

    @staticmethod
    def _includes(recipe, arch, fallback):
        method = getattr(recipe, "get_include_dirs", None)
        directories = method(arch) if method else [fallback]
        return " ".join("-I" + directory for directory in directories)

    def _setup_flags(self, arch):
        bootstrap = self.ctx.bootstrap.build_dir
        libs = join(bootstrap, "libs", arch.arch)
        common_lib = "-L{} -L{}".format(libs, arch.ndk_lib_dir_versioned)
        sdl_include = join(bootstrap, "jni", "SDL", "include")
        image = Recipe.get_recipe("sdl2_image", self.ctx)
        mixer = Recipe.get_recipe("sdl2_mixer", self.ctx)
        image_include = self._includes(
            image, arch, join(bootstrap, "jni", "SDL2_image", "include"))
        mixer_include = self._includes(
            mixer, arch, join(bootstrap, "jni", "SDL2_mixer", "include"))
        ttf_include = join(bootstrap, "jni", "SDL2_ttf", "include")
        # La macro evita que las cabeceras AVX del host se seleccionen en ARM.
        sdl = "-I{} -D_REENTRANT -DSDL2 -DSDL_DISABLE_IMMINTRIN_H=1 {} -lSDL2".format(
            sdl_include, common_lib)
        font = "-I{} -I{} {} -lSDL2_ttf".format(
            ttf_include, join(bootstrap, "jni", "SDL2_ttf"), common_lib)
        image_flags = "{} {} -lSDL2_image".format(image_include, common_lib)
        mixer_flags = "{} {} -lSDL2_mixer".format(mixer_include, common_lib)
        return "\n".join((
            "SDL = " + sdl,
            "FONT = " + font,
            "IMAGE = " + image_flags,
            "MIXER = " + mixer_flags,
            "SCRAP =",
            "PORTMIDI =",
            "PORTTIME =",
            "FREETYPE =",
        ))

    def prebuild_arch(self, arch):
        super().prebuild_arch(arch)
        build_dir = self.get_build_dir(arch.arch)
        setup_py = join(build_dir, "setup.py")
        with open(setup_py, encoding="utf-8") as archivo:
            setup_texto = archivo.read()
        setup_parcheado = _parchar_setup(setup_texto)
        if setup_parcheado != setup_texto:
            with open(setup_py, "w", encoding="utf-8", newline="\n") as archivo:
                archivo.write(setup_parcheado)
        template = join(build_dir, "buildconfig", "Setup.SDL2.in")
        with open(template, encoding="utf-8") as archivo:
            texto = archivo.read()
        inicio = texto.index("#--StartConfig")
        fin_marker = "#--EndConfig"
        fin = texto.index(fin_marker, inicio) + len(fin_marker)
        texto = texto[:inicio] + "#--StartConfig\n" + self._setup_flags(arch) + "\n" + fin_marker + texto[fin:]
        lineas = []
        for linea in texto.splitlines():
            # No hay PortMidi ni FreeType independiente en este bootstrap.
            # scrap se compila con SCRAP vacío; su uso en Android se portará
            # mediante el puente Java, no mediante clip.exe.
            if linea.startswith(("pypm ", "_freetype ")):
                linea = "# " + linea
            lineas.append(linea)
        with open(join(build_dir, "Setup"), "w", encoding="utf-8", newline="\n") as archivo:
            archivo.write("\n".join(lineas) + "\n")

    def get_recipe_env(self, arch):
        env = super().get_recipe_env(arch)
        env["USE_SDL2"] = "1"
        env["PYGAME_CROSS_COMPILE"] = "TRUE"
        env["PYGAME_ANDROID"] = "TRUE"
        env["ANDROID_ROOT"] = join(self.ctx.ndk.sysroot, "usr")
        env["CFLAGS"] += " -DSDL_DISABLE_IMMINTRIN_H=1"
        env["LDFLAGS"] += " -L{}".format(self.ctx.get_libs_dir(arch.arch))
        # CI activa -Werror en setup.py; no convertir avisos de C generado en
        # un fallo independiente del error de cross-compilación que buscamos.
        env.pop("CI", None)
        return env

    @staticmethod
    def _suffix(arch, python_version):
        major, minor = python_version.split(".")[:2]
        cpu = {"arm64-v8a": "aarch64", "armeabi-v7a": "arm", "x86_64": "x86_64", "x86": "i686"}[arch.arch]
        return ".cpython-{}{}-{}-linux-android.so".format(major, minor, cpu)

    def _install_built_package(self, arch, build_dir):
        candidatos = glob(join(build_dir, "android-build", "lib.*"))
        if len(candidatos) != 1:
            raise RuntimeError("No se encontró un único build/lib.* de pygame-ce: {!r}".format(candidatos))
        origen = join(candidatos[0], "pygame")
        if not os.path.isdir(origen):
            raise RuntimeError("setup.py no generó el paquete pygame")
        destino = join(self.ctx.get_python_install_dir(arch.arch), "pygame")
        if os.path.isdir(destino):
            shutil.rmtree(destino)
        shutil.copytree(origen, destino)
        suffix = self._suffix(arch, self.ctx.python_recipe.version)
        for raiz, _dirs, archivos in os.walk(destino):
            for nombre in archivos:
                if not nombre.endswith(".so"):
                    continue
                ruta = join(raiz, nombre)
                base = re.split(r"\.(?:cpython|abi3)[.-]", nombre, maxsplit=1)[0]
                if base.endswith(".so"):
                    base = base[:-3]
                nueva = join(raiz, base + suffix)
                if ruta != nueva:
                    os.replace(ruta, nueva)
        maquina_esperada = {"arm64-v8a": 183, "armeabi-v7a": 40, "x86_64": 62, "x86": 3}[arch.arch]
        for raiz, _dirs, archivos in os.walk(destino):
            for nombre in archivos:
                if not nombre.endswith(".so"):
                    continue
                ruta = join(raiz, nombre)
                with open(ruta, "rb") as extension:
                    cabecera = extension.read(20)
                if len(cabecera) < 20 or cabecera[:4] != b"\x7fELF":
                    raise RuntimeError("Extensión sin cabecera ELF: " + ruta)
                maquina = struct.unpack_from("<H", cabecera, 18)[0]
                if cabecera[4] != 2 or cabecera[5] != 1 or maquina != maquina_esperada:
                    raise RuntimeError(
                        "Extensión compilada para otra arquitectura: {} (ELF {} {}, máquina {})".format(
                            ruta, cabecera[4], cabecera[5], maquina))
        controlador = join(destino, "_sdl2", "controller" + suffix)
        if not os.path.isfile(controlador):
            candidatos = glob(join(destino, "_sdl2", "controller*"))
            raise RuntimeError(
                "pygame-ce no instaló pygame._sdl2.controller para Android; "
                "candidatos: {!r}".format(candidatos))
        for requerido in ("font", "mixer", "display", "event"):
            if not glob(join(destino, requerido + "*" + suffix)):
                raise RuntimeError("Falta la extensión Android de pygame." + requerido)
        info("pygame-ce instalado con ABI " + suffix)

    def build_arch(self, arch):
        self.install_hostpython_prerequisites()
        env = self.get_recipe_env(arch)
        build_dir = self.get_build_dir(arch.arch)
        with current_directory(build_dir):
            # No usar pip install .: pyproject.toml seleccionaría Meson, que
            # pygame-ce 2.5.8 rechaza explícitamente para Android.
            shprint(sh.Command(self.real_hostpython_location), "setup.py", "build",
                    "--build-base", join(build_dir, "android-build"), "-v", _env=env)
        self._install_built_package(arch, build_dir)


recipe = PygameCERecipe()
