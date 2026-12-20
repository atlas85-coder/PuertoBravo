"""Instala el puente Java de teclado nativo en la distribución de p4a.

No compila código nativo ni descarga nada. ``pyjnius`` aporta el proxy JNI y
esta receta copia la clase al directorio que el bootstrap SDL2 convierte en
``src/main/java``. La huella de Caché incluye esta receta y sus fuentes.
"""
import os
from os.path import join
import shutil

from pythonforandroid.logger import info
from pythonforandroid.recipe import Recipe


class PbTecladoRecipe(Recipe):
    name = "pb_teclado"
    version = "1.0"
    url = None
    depends = ["python3", "sdl2", "pyjnius"]

    def should_build(self, arch):
        """No hay biblioteca que compilar; postbuild siempre copia la fuente."""
        return False

    def postbuild_arch(self, arch):
        origen = join(self.get_recipe_dir(), "PuertoBravoTeclado.java")
        destino = join(self.ctx.javaclass_dir, "org", "puertobravo", "ley")
        os.makedirs(destino, exist_ok=True)
        shutil.copy2(origen, join(destino, "PuertoBravoTeclado.java"))
        info("Puente teclado nativo copiado para " + arch.arch)


recipe = PbTecladoRecipe()
