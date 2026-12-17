"""Modelos de dominio inmutables para el análisis de partidas de videojuegos."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

Rango = Literal["Bronce", "Plata", "Oro", "Diamante"]


@dataclass(frozen=True, slots=True)
class Partida:
    """Representa el registro de entrada de una partida de videojuego."""

    id_partida: int
    jugador_id: str
    region: str
    modo: str
    puntuacion_base: int
    kills: int
    muertes: int
    duracion_min: float


@dataclass(frozen=True, slots=True)
class ResultadoPartida:
    """Representa el resultado transformado de una partida válida."""

    id_partida: int
    jugador_id: str
    kda: float
    puntaje_final: float
    rango: Rango
    recompensa: int


@dataclass(frozen=True)
class ResumenEstadistico:
    """Representa la consolidación estadística de las partidas válidas procesadas."""

    total_partidas_validas: int
    puntaje_total: float
    puntaje_promedio: float
    recompensas_totales: int
    conteo_por_rango: Mapping[Rango, int]
    jugador_destacado: str | None
    puntaje_maximo: float

    def __post_init__(self) -> None:
        """Envuelve ``conteo_por_rango`` en ``MappingProxyType`` para inmutabilidad real."""
        object.__setattr__(
            self,
            "conteo_por_rango",
            MappingProxyType(dict(self.conteo_por_rango)),
        )
