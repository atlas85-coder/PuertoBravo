"""Las importaciones de juego/ (issue 127, E2).

Muchos módulos importan otros módulos del juego dentro de las funciones. Algunas hacen falta para romper un ciclo de
importación, pero la mayoría es costumbre, y esconden un ciclo grande: contando solo las importaciones de la cabecera,
el ciclo más largo es de dos módulos; contándolas todas, casi todo juego/ es un solo ciclo. Además están los
__import__("juego.x") sueltos en mitad del código.

Estas pruebas no dejan que crezcan. Al subir importaciones a la cabecera, o quitar __import__, se bajan los topes.
Los módulos hoja (menus, i18n, registro, rutas) no importan nada del juego que los vuelva a importar: lo suyo va en la
cabecera."""
import ast
import glob
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Contados al poner la prueba. Solo pueden bajar: si bajan, se bajan aquí también.
TOPE_DENTRO_DE_FUNCIONES = 1545
TOPE_DUNDER_IMPORT = 190

HOJAS = ("menus", "i18n", "registro", "rutas", "cuadro_windows", "plataforma")  # hojas: no importan el resto


def _arboles():
    for ruta in sorted(glob.glob(os.path.join(RAIZ, "juego", "*.py"))):
        with open(ruta, encoding="utf-8") as f:
            yield os.path.basename(ruta)[:-3], ast.parse(f.read(), ruta)


def _modulos_del_juego(n):
    """Los módulos de juego/ que importa un nodo Import o ImportFrom ([] si no importa ninguno)."""
    if isinstance(n, ast.ImportFrom):
        m = n.module or ""
        if n.level == 1:
            return [m] if m else [a.name for a in n.names]
        if m == "juego":
            return [a.name for a in n.names]
        if m.startswith("juego."):
            return [m[6:]]
        return []
    if isinstance(n, ast.Import):
        return [a.name[6:] for a in n.names if a.name.startswith("juego.")]
    return []


def contar():
    """(importaciones de juego dentro de funciones, llamadas a __import__, {módulo hoja: [archivos que lo importan dentro]})"""
    dentro = dunder = 0
    hojas = {h: [] for h in HOJAS}
    for nombre, arbol in _arboles():
        vistos = set()
        for f in ast.walk(arbol):
            if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for n in ast.walk(f):
                if id(n) in vistos:
                    continue
                mods = _modulos_del_juego(n)
                if mods:
                    vistos.add(id(n))
                    dentro += 1
                    for h in HOJAS:
                        if h in mods:
                            hojas[h].append(nombre)
        dunder += sum(1 for n in ast.walk(arbol) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "__import__")
    return dentro, dunder, hojas


def test_no_crecen_las_importaciones_dentro_de_funciones():
    dentro, dunder, _ = contar()
    assert dentro <= TOPE_DENTRO_DE_FUNCIONES, (
        f"Hay {dentro} importaciones de módulos del juego dentro de funciones (tope {TOPE_DENTRO_DE_FUNCIONES}). Ponlas en la "
        "cabecera del módulo; si de verdad hacen falta para romper un ciclo, quita otra.")
    assert dunder <= TOPE_DUNDER_IMPORT, (
        f"Hay {dunder} __import__ en juego/ (tope {TOPE_DUNDER_IMPORT}). Usa una importación normal en la cabecera.")


def test_los_topes_estan_al_dia():
    """Si se han quitado importaciones, se baja el tope para que no vuelvan a subir sin que nadie lo vea."""
    dentro, dunder, _ = contar()
    assert TOPE_DENTRO_DE_FUNCIONES - dentro < 50, f"Ya solo hay {dentro} importaciones dentro de funciones: baja el tope"
    assert TOPE_DUNDER_IMPORT - dunder < 10, f"Ya solo hay {dunder} __import__: baja el tope"


def test_los_modulos_hoja_no_importan_el_resto_del_juego():
    """Lo que hace que menus, i18n, registro y rutas se puedan importar en la cabecera de cualquier módulo sin crear un ciclo:
    en su cabecera solo se importan entre ellos."""
    for nombre, arbol in _arboles():
        if nombre not in HOJAS:
            continue
        for n in arbol.body:
            for m in _modulos_del_juego(n):
                assert m in HOJAS, f"juego/{nombre}.py importa juego.{m} en la cabecera: deja de ser un módulo hoja"


def test_el_contador_ve_lo_que_tiene_que_ver():
    arbol = ast.parse("from . import menus\n"
                      "def f():\n    from .menus import Menu\n    import juego.rutas\n    from juego import i18n, os\n"
                      "    def g():\n        from . import registro\n    __import__('juego.x')\n"
                      "def h():\n    import os\n    from random import choice\n")
    vistos, dentro = set(), 0
    for f in ast.walk(arbol):
        if isinstance(f, ast.FunctionDef):
            for n in ast.walk(f):
                if id(n) not in vistos and _modulos_del_juego(n):
                    vistos.add(id(n))
                    dentro += 1
    assert dentro == 4
