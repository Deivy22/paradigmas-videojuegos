"""Implementaciones funcionales del procesador de partidas."""

from .composition import aplicar_pipeline, componer, ejecutar_pipeline
from .eager_processor import procesar_funcional_inmediato
from .lazy_processor import (
    filtrar_partidas_perezoso,
    procesar_funcional_perezoso,
    transformar_partidas_perezoso,
)
from .pure_functions import (
    ACUMULADOR_INICIAL,
    CALCULADOR_PUNTAJE_DEFAULT,
    MULTIPLICADORES_REGION_DEFAULT,
    RECOMPENSAS_BASE,
    AcumuladorResumen,
    acumular_resultado,
    calcular_kda,
    clasificar_rango,
    construir_resumen,
    crear_calculador_puntaje,
    determinar_recompensa,
    es_partida_valida,
    transformar_partida,
)

__all__ = [
    "ACUMULADOR_INICIAL",
    "CALCULADOR_PUNTAJE_DEFAULT",
    "MULTIPLICADORES_REGION_DEFAULT",
    "RECOMPENSAS_BASE",
    "AcumuladorResumen",
    "acumular_resultado",
    "aplicar_pipeline",
    "calcular_kda",
    "clasificar_rango",
    "componer",
    "construir_resumen",
    "crear_calculador_puntaje",
    "determinar_recompensa",
    "ejecutar_pipeline",
    "es_partida_valida",
    "filtrar_partidas_perezoso",
    "procesar_funcional_inmediato",
    "procesar_funcional_perezoso",
    "transformar_partida",
    "transformar_partidas_perezoso",
]
