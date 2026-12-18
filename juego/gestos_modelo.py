"""Modelo semántico neutral de un gesto ya reconocido.

No contiene coordenadas crudas, tiempos de captura ni dependencias de pygame. La
capa de reconocimiento produce estos valores; `gestos_entrada` los traduce a entrada
funcional del juego.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Gesto:
    """Evento semántico intercambiable por el puente JSON."""

    tipo: str                         # toque, doble_toque, deslizamiento, mantenimiento, arrastre o cancelar
    dedos: int = 1
    direccion: str | None = None      # arriba, abajo, izquierda o derecha
    fase: str = "pulso"              # pulso; inicio/mover/fin/cancelar para gestos mantenidos
    x: float = 0.0
    y: float = 0.0
    modificador: str | None = None    # mayus/shift para una combinación reconocida con un tercero
