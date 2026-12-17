"""Procesador funcional con evaluación inmediata (Implementación B1).

Materializa explícitamente listas intermedias en cada etapa (`list(filter(...))`
y `list(map(...))`) antes de consolidar mediante `functools.reduce` (D-08).
"""

from __future__ import annotations

from collections.abc import Iterable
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


def _filtrar_inmediato(partidas: Iterable[Partida]) -> list[Partida]:
    """Etapa 1 (eager): filtra partidas válidas materializando una lista."""
    return list(filter(es_partida_valida, partidas))


def _transformar_inmediato(partidas: list[Partida]) -> list[ResultadoPartida]:
    """Etapa 2 (eager): transforma a ``ResultadoPartida`` materializando una lista."""
    return list(map(transformar_partida, partidas))


def _reducir_inmediato(resultados: list[ResultadoPartida]) -> AcumuladorResumen:
    """Etapa 3 (eager): consolida la lista de resultados con ``functools.reduce``."""
    return reduce(acumular_resultado, resultados, ACUMULADOR_INICIAL)


_PIPELINE_INMEDIATO = aplicar_pipeline(
    _filtrar_inmediato,
    _transformar_inmediato,
    _reducir_inmediato,
    construir_resumen,
)


def procesar_funcional_inmediato(partidas: Iterable[Partida]) -> ResumenEstadistico:
    """Procesa una colección de partidas con enfoque funcional e inmediato (eager).

    No muta la colección de entrada ni los modelos de dominio.

    Args:
        partidas: Colección iterable de registros ``Partida`` (D-07).

    Returns:
        Instancia inmutable de ``ResumenEstadistico``.
    """
    return _PIPELINE_INMEDIATO(partidas)
