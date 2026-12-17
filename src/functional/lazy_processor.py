"""Procesador funcional con evaluación perezosa (Implementación B2).

Encadena generadores (`yield from` sobre `filter` y `map`) sin materializar
listas intermedias hasta el consumo final en `functools.reduce`.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from functools import reduce

from src.domain.models import Partida, ResultadoPartida, ResumenEstadistico
from src.functional.composition import aplicar_pipeline
from src.functional.pure_functions import (
    ACUMULADOR_INICIAL,
    AcumuladorResumen,
    acumular_resultado,
    construir_resumen,
    es_partida_valida,
    transformar_partida,
)


def filtrar_partidas_perezoso(partidas: Iterable[Partida]) -> Iterator[Partida]:
    """Etapa 1 (lazy): generador que produce únicamente las partidas válidas."""
    yield from filter(es_partida_valida, partidas)


def transformar_partidas_perezoso(
    partidas: Iterable[Partida],
) -> Iterator[ResultadoPartida]:
    """Etapa 2 (lazy): generador que transforma cada partida en ``ResultadoPartida``."""
    yield from map(transformar_partida, partidas)


def _reducir_perezoso(resultados: Iterable[ResultadoPartida]) -> AcumuladorResumen:
    """Etapa 3 (lazy): consume el flujo perezoso con ``functools.reduce``."""
    return reduce(acumular_resultado, resultados, ACUMULADOR_INICIAL)


_PIPELINE_PEREZOSO = aplicar_pipeline(
    filtrar_partidas_perezoso,
    transformar_partidas_perezoso,
    _reducir_perezoso,
    construir_resumen,
)


def procesar_funcional_perezoso(partidas: Iterable[Partida]) -> ResumenEstadistico:
    """Procesa una colección de partidas con enfoque funcional perezoso (lazy).

    Mantiene consumo de memoria adicional O(1) al no construir colecciones
    intermedias entre las etapas de filtrado, transformación y reducción.

    Args:
        partidas: Colección iterable de registros ``Partida`` (D-07).

    Returns:
        Instancia inmutable de ``ResumenEstadistico``.
    """
    return _PIPELINE_PEREZOSO(partidas)
