"""Decodificador FLAC mínimo para Puerto Bravo, sin libsndfile.

dr_flac 0.12.38 está fijado en esta receta (véase ORIGEN.md). El puente C
exporta apertura, información, búsqueda y lectura PCM por tramas; Python lo
usa mediante ctypes. No es una validación de salida de audio en Android.
"""
import hashlib
import os
from os.path import join
import shlex
import shutil
import struct

import sh

from pythonforandroid.logger import info, shprint
from pythonforandroid.recipe import Recipe


FUENTES = ("__init__.py", "pb_flac.c", "dr_flac.h")
SHA256_DR_FLAC = "78318d26d7036258c7278c2fa0730bba3f4019328a699b8428cf507e1b320086"


class PbFlacRecipe(Recipe):
    name = "pb_flac"
    version = "0.12.38"
    url = None
    built_libraries = {"libpb_flac.so": "."}

    def _huella_fuentes(self):
        digest = hashlib.sha256()
        for nombre in FUENTES:
            with open(join(self.get_recipe_dir(), nombre), "rb") as archivo:
                digest.update(nombre.encode("utf-8") + b"\0")
                digest.update(archivo.read())
        return digest.hexdigest()

    def prepare_build_dir(self, arch):
        """Copia las fuentes fijadas; arch aquí es el nombre que pasa p4a."""
        destino = self.get_build_dir(arch)
        os.makedirs(destino, exist_ok=True)
        for nombre in ("pb_flac.c", "dr_flac.h"):
            shutil.copy2(join(self.get_recipe_dir(), nombre), join(destino, nombre))
        with open(join(destino, "dr_flac.h"), "rb") as archivo:
            if hashlib.sha256(archivo.read()).hexdigest() != SHA256_DR_FLAC:
                raise RuntimeError("La cabecera dr_flac fijada ha cambiado; revisa ORIGEN.md y su licencia")

    def should_build(self, arch):
        biblioteca = join(self.get_build_dir(arch.arch), "libpb_flac.so")
        marca = join(self.get_build_dir(arch.arch), ".fuentes-sha256")
        if not os.path.isfile(biblioteca) or not os.path.isfile(marca):
            return True
        try:
            with open(marca, encoding="ascii") as archivo:
                return archivo.read().strip() != self._huella_fuentes()
        except OSError:
            return True

    def build_arch(self, arch):
        build_dir = self.get_build_dir(arch.arch)
        biblioteca = join(build_dir, "libpb_flac.so")
        env = self.get_recipe_env(arch)
        compilador = shlex.split(env["CC"])
        if not compilador:
            raise RuntimeError("p4a no definió un compilador C para pb_flac")
        argumentos = compilador[1:] + shlex.split(env.get("CPPFLAGS", "")) + [
            "-fPIC", "-shared", "-O2", "-std=c99",
            "-I" + build_dir,
            join(build_dir, "pb_flac.c"),
            "-o", biblioteca,
        ] + shlex.split(env.get("LDFLAGS", "")) + shlex.split(env.get("LDLIBS", "")) + ["-lm"]
        shprint(sh.Command(compilador[0]), *argumentos, _env=env)

        # No aceptar una biblioteca del host disfrazada con el nombre Android.
        with open(biblioteca, "rb") as archivo:
            cabecera = archivo.read(20)
        esperada = {
            "arm64-v8a": (2, 183),
            "armeabi-v7a": (1, 40),
            "x86_64": (2, 62),
            "x86": (1, 3),
        }.get(arch.arch)
        if esperada is None:
            raise RuntimeError("Arquitectura no admitida por pb_flac: " + arch.arch)
        if len(cabecera) < 20 or cabecera[:4] != b"\x7fELF" or cabecera[5] != 1:
            raise RuntimeError("pb_flac no generó una biblioteca ELF little-endian")
        clase, maquina = esperada
        if cabecera[4] != clase or struct.unpack_from("<H", cabecera, 18)[0] != maquina:
            raise RuntimeError("pb_flac compiló para otra arquitectura: " + arch.arch)
        with open(join(build_dir, ".fuentes-sha256"), "w", encoding="ascii") as archivo:
            archivo.write(self._huella_fuentes() + "\n")
        info("pb_flac instalado para " + arch.arch)


recipe = PbFlacRecipe()
