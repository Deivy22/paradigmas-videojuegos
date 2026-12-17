"""Generador determinista de datos sintéticos de partidas de videojuegos."""

from __future__ import annotations

from collections.abc import Iterator
import random

from src.domain.models import Partida

REGIONES: tuple[str, ...] = ("NA", "EU", "LATAM", "ASIA")
MODOS_VALIDOS: tuple[str, ...] = ("Ranked", "Torneo")
MODO_CASUAL: str = "Casual"


def generar_partidas_stream(
    cantidad: int,
    seed: int = 42,
    proporcion_invalidos: float = 0.05,
    num_jugadores: int = 500,
) -> Iterator[Partida]:
    """Genera un flujo perezoso y determinista de objetos ``Partida``.

    Aproximadamente ``proporcion_invalidos`` (por defecto 5%) de los registros
    son inválidos o corresponden al modo ``"Casual"`` según las reglas de negocio:
    ``modo == "Casual"``, ``puntuacion_base < 0``, ``kills < 0``,
    ``muertes < 0`` o ``duracion_min < 5.0``.

    Args:
        cantidad: Número total de partidas a generar (debe ser >= 0).
        seed: Semilla fija para garantizar reproducibilidad.
        proporcion_invalidos: Fracción esperada de registros inválidos/casuales
            en el rango ``[0.0, 1.0]``.
        num_jugadores: Cantidad de identificadores únicos de jugador a simular.

    Yields:
        Instancias inmutables de ``Partida``.

    Raises:
        ValueError: Si algún parámetro numérico está fuera de rango.
    """
    if cantidad < 0:
        raise ValueError("cantidad debe ser mayor o igual a 0.")
    if not 0.0 <= proporcion_invalidos <= 1.0:
        raise ValueError("proporcion_invalidos debe estar entre 0.0 y 1.0.")
    if num_jugadores < 1:
        raise ValueError("num_jugadores debe ser al menos 1.")

    rng = random.Random(seed)
    jugadores = tuple(f"JUG_{i:04d}" for i in range(1, num_jugadores + 1))

    rand = rng.random
    randint = rng.randint
    randrange = rng.randrange
    uniform = rng.uniform

    num_regiones = len(REGIONES)
    num_modos_validos = len(MODOS_VALIDOS)

    for id_partida in range(1, cantidad + 1):
        jugador_id = jugadores[randrange(num_jugadores)]
        region = REGIONES[randrange(num_regiones)]
        modo = MODOS_VALIDOS[randrange(num_modos_validos)]
        puntuacion_base = randint(0, 5500)
        kills = randint(0, 30)
        muertes = randint(0, 20)
        duracion_min = round(uniform(5.0, 60.0), 2)

        if rand() < proporcion_invalidos:
            tipo_invalido = randrange(5)
            if tipo_invalido == 0:
                modo = MODO_CASUAL
            elif tipo_invalido == 1:
                puntuacion_base = randint(-500, -1)
            elif tipo_invalido == 2:
                kills = randint(-10, -1)
            elif tipo_invalido == 3:
                muertes = randint(-10, -1)
            else:
                duracion_min = round(uniform(0.1, 4.99), 2)

        yield Partida(
            id_partida=id_partida,
            jugador_id=jugador_id,
            region=region,
            modo=modo,
            puntuacion_base=puntuacion_base,
            kills=kills,
            muertes=muertes,
            duracion_min=duracion_min,
        )


def generar_partidas(
    cantidad: int,
    seed: int = 42,
    proporcion_invalidos: float = 0.05,
    num_jugadores: int = 500,
) -> list[Partida]:
    """Genera una lista determinista de objetos ``Partida``.

    Args:
        cantidad: Número total de partidas a generar (debe ser >= 0).
        seed: Semilla fija para garantizar reproducibilidad.
        proporcion_invalidos: Fracción esperada de registros inválidos/casuales
            en el rango ``[0.0, 1.0]``.
        num_jugadores: Cantidad de identificadores únicos de jugador a simular.

    Returns:
        Lista de instancias inmutables de ``Partida``.
    """
    return list(
        generar_partidas_stream(
            cantidad=cantidad,
            seed=seed,
            proporcion_invalidos=proporcion_invalidos,
            num_jugadores=num_jugadores,
        )
    )
