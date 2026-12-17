"""Procesador imperativo de partidas de videojuegos.

Implementación A basada en ciclos explícitos, condicionales, variables
auxiliares y acumuladores mutables, sin dependencias del módulo funcional.
"""

from __future__ import annotations

from collections.abc import Iterable

from src.domain.models import Partida, ResumenEstadistico

MULTIPLICADORES_REGION: dict[str, float] = {
    "NA": 1.1,
    "EU": 1.15,
    "LATAM": 1.0,
    "ASIA": 1.2,
}

BONO_POR_KILL: int = 50
PENALIZACION_POR_MUERTE: int = 20
BONO_KDA_ALTO: int = 100
UMBRAL_KDA_ALTO: float = 3.0


def procesar_imperativo(partidas: Iterable[Partida]) -> ResumenEstadistico:
    """Procesa una colección de partidas usando programación imperativa clásica.

    Aplica filtrado de validez, cálculo de KDA, puntaje final, clasificación de
    rango, cálculo de recompensa y consolidación estadística mediante un ciclo
    explícito y acumuladores mutables.

    Args:
        partidas: Colección iterable de registros ``Partida``.

    Returns:
        Instancia inmutable de ``ResumenEstadistico`` con las métricas consolidadas.
    """
    total_partidas_validas = 0
    suma_puntajes = 0.0
    recompensas_totales = 0
    conteo_por_rango: dict[str, int] = {
        "Bronce": 0,
        "Plata": 0,
        "Oro": 0,
        "Diamante": 0,
    }
    jugador_destacado: str | None = None
    puntaje_maximo = 0.0

    for partida in partidas:
        # 1. Filtrado de validez
        if not (
            partida.puntuacion_base >= 0
            and partida.kills >= 0
            and partida.muertes >= 0
            and partida.duracion_min >= 5.0
            and (partida.modo == "Ranked" or partida.modo == "Torneo")
        ):
            continue

        # 2. Cálculo de KDA (sin redondear, D-04)
        if partida.muertes > 0:
            divisor_muertes = partida.muertes
        else:
            divisor_muertes = 1
        kda = partida.kills / divisor_muertes

        # 3. Multiplicador por región y puntaje final
        if partida.region in MULTIPLICADORES_REGION:
            multiplicador_region = MULTIPLICADORES_REGION[partida.region]
        else:
            multiplicador_region = 1.0

        puntaje_bruto = round(
            (partida.puntuacion_base * multiplicador_region)
            + (partida.kills * BONO_POR_KILL)
            - (partida.muertes * PENALIZACION_POR_MUERTE),
            2,
        )
        if puntaje_bruto <= 0.0:
            puntaje_final = 0.0
        else:
            puntaje_final = puntaje_bruto

        # 4. Clasificación de rango (umbrales continuos, D-03) y recompensa base
        if puntaje_final < 1000.0:
            rango = "Bronce"
            recompensa = 50
        elif puntaje_final < 2500.0:
            rango = "Plata"
            recompensa = 150
        elif puntaje_final < 5000.0:
            rango = "Oro"
            recompensa = 350
        else:
            rango = "Diamante"
            recompensa = 700

        if kda >= UMBRAL_KDA_ALTO:
            recompensa += BONO_KDA_ALTO

        # 5. Consolidación mediante acumuladores mutables
        total_partidas_validas += 1
        suma_puntajes += puntaje_final
        recompensas_totales += recompensa
        conteo_por_rango[rango] += 1

        # D-02: el primer registro válido inicializa el máximo incluso si es 0.0;
        # en empate se conserva el primero encontrado (comparación estricta >).
        if jugador_destacado is None or puntaje_final > puntaje_maximo:
            puntaje_maximo = puntaje_final
            jugador_destacado = partida.jugador_id

    if total_partidas_validas > 0:
        puntaje_total = round(suma_puntajes, 2)
        puntaje_promedio = round(puntaje_total / total_partidas_validas, 2)
    else:
        puntaje_total = 0.0
        puntaje_promedio = 0.0

    return ResumenEstadistico(
        total_partidas_validas=total_partidas_validas,
        puntaje_total=puntaje_total,
        puntaje_promedio=puntaje_promedio,
        recompensas_totales=recompensas_totales,
        conteo_por_rango=conteo_por_rango,
        jugador_destacado=jugador_destacado,
        puntaje_maximo=puntaje_maximo,
    )
