"""Funciones puras, closure y reductores inmutables para el módulo funcional."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from types import MappingProxyType

from src.domain.models import Partida, Rango, ResultadoPartida, ResumenEstadistico

MULTIPLICADORES_REGION_DEFAULT: Mapping[str, float] = MappingProxyType(
    {
        "NA": 1.1,
        "EU": 1.15,
        "LATAM": 1.0,
        "ASIA": 1.2,
    }
)

RECOMPENSAS_BASE: Mapping[Rango, int] = MappingProxyType(
    {
        "Bronce": 50,
        "Plata": 150,
        "Oro": 350,
        "Diamante": 700,
    }
)

MODOS_VALIDOS: frozenset[str] = frozenset(("Ranked", "Torneo"))
UMBRAL_KDA_ALTO: float = 3.0
BONO_KDA_ALTO: int = 100

# Acumulador estrictamente inmutable en tupla plana para functools.reduce (D-05):
# (total_validas, suma_puntajes, recompensas_totales,
#  bronce, plata, oro, diamante, jugador_destacado, puntaje_maximo)
AcumuladorResumen = tuple[int, float, int, int, int, int, int, str | None, float]

ACUMULADOR_INICIAL: AcumuladorResumen = (
    0,
    0.0,
    0,
    0,
    0,
    0,
    0,
    None,
    0.0,
)


def es_partida_valida(partida: Partida) -> bool:
    """Función pura: determina si una partida cumple todas las reglas de validez."""
    return (
        partida.puntuacion_base >= 0
        and partida.kills >= 0
        and partida.muertes >= 0
        and partida.duracion_min >= 5.0
        and partida.modo in MODOS_VALIDOS
    )


def calcular_kda(kills: int, muertes: int) -> float:
    """Función pura: calcula el índice KDA sin redondeo previo (D-04)."""
    return kills / max(1, muertes)


def clasificar_rango(puntaje_final: float) -> Rango:
    """Función pura: asigna el rango usando umbrales continuos (D-03)."""
    if puntaje_final < 1000.0:
        return "Bronce"
    if puntaje_final < 2500.0:
        return "Plata"
    if puntaje_final < 5000.0:
        return "Oro"
    return "Diamante"


def determinar_recompensa(rango: Rango, kda: float) -> int:
    """Función pura: calcula las monedas base por rango más el bono por KDA alto."""
    bono = BONO_KDA_ALTO if kda >= UMBRAL_KDA_ALTO else 0
    return RECOMPENSAS_BASE[rango] + bono


def crear_calculador_puntaje(
    bono_kill: int = 50,
    penalizacion_muerte: int = 20,
    multiplicadores: Mapping[str, float] | None = None,
) -> Callable[[Partida], float]:
    """Closure: construye un calculador de puntaje final con parámetros encapsulados.

    Args:
        bono_kill: Puntos otorgados por cada kill.
        penalizacion_muerte: Puntos restados por cada muerte.
        multiplicadores: Tabla opcional de multiplicadores por región. Se captura
            como vista inmutable para evitar mutaciones externas posteriores.

    Returns:
        Función pura ``(Partida) -> float`` que calcula el puntaje final >= 0.0.
    """
    tabla_multiplicadores: Mapping[str, float] = (
        MappingProxyType(dict(multiplicadores))
        if multiplicadores is not None
        else MULTIPLICADORES_REGION_DEFAULT
    )

    def calcular_puntaje(partida: Partida) -> float:
        multiplicador = tabla_multiplicadores.get(partida.region, 1.0)
        puntaje_bruto = round(
            (partida.puntuacion_base * multiplicador)
            + (partida.kills * bono_kill)
            - (partida.muertes * penalizacion_muerte),
            2,
        )
        return 0.0 if puntaje_bruto <= 0.0 else puntaje_bruto

    return calcular_puntaje


CALCULADOR_PUNTAJE_DEFAULT: Callable[[Partida], float] = crear_calculador_puntaje()


def transformar_partida(
    partida: Partida,
    calculador_puntaje: Callable[[Partida], float] = CALCULADOR_PUNTAJE_DEFAULT,
) -> ResultadoPartida:
    """Función pura: transforma una ``Partida`` válida en ``ResultadoPartida``."""
    kda = calcular_kda(partida.kills, partida.muertes)
    puntaje_final = calculador_puntaje(partida)
    rango = clasificar_rango(puntaje_final)
    recompensa = determinar_recompensa(rango, kda)
    return ResultadoPartida(
        id_partida=partida.id_partida,
        jugador_id=partida.jugador_id,
        kda=kda,
        puntaje_final=puntaje_final,
        rango=rango,
        recompensa=recompensa,
    )


def acumular_resultado(
    acumulador: AcumuladorResumen,
    resultado: ResultadoPartida,
) -> AcumuladorResumen:
    """Función reductora pura sobre un acumulador inmutable en tupla plana (D-05).

    Preserva la regla D-02: el primer registro válido inicializa el máximo incluso
    si su puntaje es ``0.0``, y en empates se conserva el primero encontrado.
    """
    (
        total,
        suma_puntajes,
        recompensas,
        bronce,
        plata,
        oro,
        diamante,
        jugador_destacado,
        puntaje_maximo,
    ) = acumulador

    rango = resultado.rango
    if rango == "Bronce":
        bronce += 1
    elif rango == "Plata":
        plata += 1
    elif rango == "Oro":
        oro += 1
    else:
        diamante += 1

    puntaje = resultado.puntaje_final
    if jugador_destacado is None or puntaje > puntaje_maximo:
        jugador_destacado = resultado.jugador_id
        puntaje_maximo = puntaje

    return (
        total + 1,
        suma_puntajes + puntaje,
        recompensas + resultado.recompensa,
        bronce,
        plata,
        oro,
        diamante,
        jugador_destacado,
        puntaje_maximo,
    )


def construir_resumen(acumulador: AcumuladorResumen) -> ResumenEstadistico:
    """Función pura: materializa ``ResumenEstadistico`` una sola vez al final (D-03, D-05)."""
    (
        total,
        suma_puntajes,
        recompensas,
        bronce,
        plata,
        oro,
        diamante,
        jugador_destacado,
        puntaje_maximo,
    ) = acumulador

    if total > 0:
        puntaje_total = round(suma_puntajes, 2)
        puntaje_promedio = round(puntaje_total / total, 2)
    else:
        puntaje_total = 0.0
        puntaje_promedio = 0.0

    return ResumenEstadistico(
        total_partidas_validas=total,
        puntaje_total=puntaje_total,
        puntaje_promedio=puntaje_promedio,
        recompensas_totales=recompensas,
        conteo_por_rango={
            "Bronce": bronce,
            "Plata": plata,
            "Oro": oro,
            "Diamante": diamante,
        },
        jugador_destacado=jugador_destacado,
        puntaje_maximo=puntaje_maximo,
    )
