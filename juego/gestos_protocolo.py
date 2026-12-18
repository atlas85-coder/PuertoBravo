"""Codificación JSON de los eventos semánticos de `gestos_modelo`.

El transporte y sus límites viven en `puente`; este módulo sólo añade el esquema
`{"t": "gesto", "v": 1, ...}`. No importa pygame ni abre conexiones.
"""
import math

from . import puente
from .gestos_modelo import Gesto

VERSION_GESTOS = 1
_TIPO_MENSAJE = "gesto"
_CLAVES = frozenset(("t", "v", "tipo", "dedos", "direccion", "fase", "x", "y", "modificador"))
_TIPOS = frozenset(("toque", "doble_toque", "deslizamiento", "mantenimiento", "arrastre", "cancelar"))
_DIRECCIONES = frozenset(("arriba", "abajo", "izquierda", "derecha"))
_FASES = frozenset(("pulso", "inicio", "mover", "fin", "cancelar"))
_MODIFICADORES = frozenset(("mayus", "shift"))


def _error(texto):
    raise puente.ErrorProtocolo(texto)


def _numero(valor, nombre):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        _error(f"{nombre} debe ser un número finito")
    try:
        numero = float(valor)
    except (OverflowError, ValueError):
        _error(f"{nombre} debe ser un número finito")
    if not math.isfinite(numero):
        _error(f"{nombre} debe ser un número finito")
    return numero


def _validar_gesto(gesto):
    if not isinstance(gesto, Gesto):
        _error("Se esperaba un Gesto")
    if not isinstance(gesto.tipo, str) or gesto.tipo not in _TIPOS:
        _error("Tipo de gesto desconocido")
    if type(gesto.dedos) is not int or not 1 <= gesto.dedos <= 3:
        _error("dedos debe ser un entero entre 1 y 3")
    if gesto.direccion is not None and (not isinstance(gesto.direccion, str) or gesto.direccion not in _DIRECCIONES):
        _error("Dirección de gesto desconocida")
    if not isinstance(gesto.fase, str) or gesto.fase not in _FASES:
        _error("Fase de gesto desconocida")
    if gesto.modificador is not None and (not isinstance(gesto.modificador, str) or gesto.modificador not in _MODIFICADORES):
        _error("Modificador de gesto desconocido")
    x = _numero(gesto.x, "x")
    y = _numero(gesto.y, "y")

    discreto = gesto.tipo in ("toque", "doble_toque", "deslizamiento")
    if discreto:
        if gesto.fase != "pulso" or x != 0.0 or y != 0.0:
            _error("Un gesto discreto usa fase pulso y no lleva ejes")
        if gesto.tipo in ("toque", "doble_toque") and gesto.direccion is not None:
            _error("Un toque no lleva dirección")
        if gesto.tipo == "doble_toque" and gesto.dedos != 1:
            _error("El doble toque es de un dedo")
        if gesto.tipo == "deslizamiento" and gesto.direccion is None:
            _error("El deslizamiento necesita dirección")
    elif gesto.tipo == "mantenimiento":
        if (gesto.dedos not in (1, 2) or gesto.fase not in ("inicio", "fin", "cancelar")
                or gesto.direccion is not None or gesto.modificador is not None or x != 0.0 or y != 0.0):
            _error("Mantenimiento semántico no válido")
    elif gesto.tipo == "arrastre":
        if (gesto.dedos != 1 or gesto.fase not in ("inicio", "mover", "fin", "cancelar")
                or gesto.direccion is not None or gesto.modificador is not None):
            _error("Arrastre semántico no válido")
    elif gesto.tipo == "cancelar":
        if (gesto.fase != "pulso" or gesto.dedos != 1 or gesto.direccion is not None
                or gesto.modificador is not None or x != 0.0 or y != 0.0):
            _error("Cancelación semántica no válida")
    return x, y


def a_mensaje(gesto):
    """Convierte un `Gesto` validado en el objeto JSON de la versión 1."""
    x, y = _validar_gesto(gesto)
    return {
        "t": _TIPO_MENSAJE,
        "v": VERSION_GESTOS,
        "tipo": gesto.tipo,
        "dedos": gesto.dedos,
        "direccion": gesto.direccion,
        "fase": gesto.fase,
        "x": x,
        "y": y,
        "modificador": gesto.modificador,
    }


def desde_mensaje(mensaje):
    """Valida un objeto ya decodificado y devuelve su `Gesto`."""
    if not isinstance(mensaje, dict):
        _error("El mensaje de gesto debe ser un objeto")
    if set(mensaje) - _CLAVES:
        _error("El mensaje de gesto contiene claves desconocidas")
    if mensaje.get("t") != _TIPO_MENSAJE:
        _error("El mensaje no es de tipo gesto")
    if type(mensaje.get("v")) is not int or mensaje.get("v") != VERSION_GESTOS:
        _error("Versión de gestos no soportada")
    if "tipo" not in mensaje:
        _error("Falta el tipo de gesto")
    gesto = Gesto(
        tipo=mensaje["tipo"],
        dedos=mensaje.get("dedos", 1),
        direccion=mensaje.get("direccion"),
        fase=mensaje.get("fase", "pulso"),
        x=mensaje.get("x", 0.0),
        y=mensaje.get("y", 0.0),
        modificador=mensaje.get("modificador"),
    )
    _validar_gesto(gesto)
    return gesto


def codificar_gesto(gesto):
    """Devuelve un mensaje JSON UTF-8 terminado en exactamente un LF."""
    return puente.codificar(a_mensaje(gesto))


def decodificar_gesto(linea):
    """Decodifica una trama del puente y valida además el esquema de gestos."""
    return desde_mensaje(puente.decodificar(linea))
