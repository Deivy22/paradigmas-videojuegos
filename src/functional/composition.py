"""Funciones de orden superior y utilidades de composición funcional."""

from __future__ import annotations

from collections.abc import Callable
from functools import reduce
from typing import Any, TypeVar, overload

T = TypeVar("T")
U = TypeVar("U")
V = TypeVar("V")
W = TypeVar("W")
R = TypeVar("R")


def _identidad(valor: T) -> T:
    """Función identidad tipada para composición vacía."""
    return valor


def _componer_par(
    externa: Callable[[U], V],
    interna: Callable[[T], U],
) -> Callable[[T], V]:
    """Compone dos funciones unarias: ``_componer_par(f, g)(x) == f(g(x))``."""
    return lambda valor: externa(interna(valor))


@overload
def componer() -> Callable[[T], T]: ...


@overload
def componer(f1: Callable[[T], U], /) -> Callable[[T], U]: ...


@overload
def componer(
    f2: Callable[[U], V],
    f1: Callable[[T], U],
    /,
) -> Callable[[T], V]: ...


@overload
def componer(
    f3: Callable[[V], W],
    f2: Callable[[U], V],
    f1: Callable[[T], U],
    /,
) -> Callable[[T], W]: ...


@overload
def componer(
    f4: Callable[[W], R],
    f3: Callable[[V], W],
    f2: Callable[[U], V],
    f1: Callable[[T], U],
    /,
) -> Callable[[T], R]: ...


@overload
def componer(*funciones: Callable[[Any], Any]) -> Callable[[Any], Any]: ...


def componer(*funciones: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Compone funciones de derecha a izquierda: ``componer(f, g)(x) == f(g(x))``.

    Args:
        *funciones: Secuencia de funciones unarias a componer.

    Returns:
        Nueva función resultante de la composición.
    """
    if not funciones:
        return _identidad
    return reduce(_componer_par, funciones)


@overload
def aplicar_pipeline() -> Callable[[T], T]: ...


@overload
def aplicar_pipeline(f1: Callable[[T], U], /) -> Callable[[T], U]: ...


@overload
def aplicar_pipeline(
    f1: Callable[[T], U],
    f2: Callable[[U], V],
    /,
) -> Callable[[T], V]: ...


@overload
def aplicar_pipeline(
    f1: Callable[[T], U],
    f2: Callable[[U], V],
    f3: Callable[[V], W],
    /,
) -> Callable[[T], W]: ...


@overload
def aplicar_pipeline(
    f1: Callable[[T], U],
    f2: Callable[[U], V],
    f3: Callable[[V], W],
    f4: Callable[[W], R],
    /,
) -> Callable[[T], R]: ...


@overload
def aplicar_pipeline(*funciones: Callable[[Any], Any]) -> Callable[[Any], Any]: ...


def aplicar_pipeline(*funciones: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Construye una función pipeline encadenando etapas de izquierda a derecha.

    Equivalente a ``componer(*reversed(funciones))``:
    ``aplicar_pipeline(f, g, h)(x) == h(g(f(x)))``.

    Args:
        *funciones: Etapas del pipeline en orden de ejecución.

    Returns:
        Función compuesta lista para aplicarse sobre un dato de entrada.
    """
    return componer(*reversed(funciones))


@overload
def ejecutar_pipeline(dato: T, /) -> T: ...


@overload
def ejecutar_pipeline(dato: T, f1: Callable[[T], U], /) -> U: ...


@overload
def ejecutar_pipeline(
    dato: T,
    f1: Callable[[T], U],
    f2: Callable[[U], V],
    /,
) -> V: ...


@overload
def ejecutar_pipeline(
    dato: T,
    f1: Callable[[T], U],
    f2: Callable[[U], V],
    f3: Callable[[V], W],
    /,
) -> W: ...


@overload
def ejecutar_pipeline(
    dato: T,
    f1: Callable[[T], U],
    f2: Callable[[U], V],
    f3: Callable[[V], W],
    f4: Callable[[W], R],
    /,
) -> R: ...


@overload
def ejecutar_pipeline(dato: Any, *funciones: Callable[[Any], Any]) -> Any: ...


def ejecutar_pipeline(dato: Any, *funciones: Callable[[Any], Any]) -> Any:
    """Aplica secuencialmente ``funciones`` de izquierda a derecha sobre ``dato``.

    Args:
        dato: Valor inicial que entra a la primera función.
        *funciones: Etapas a aplicar secuencialmente.

    Returns:
        Resultado tras aplicar todas las etapas del pipeline.
    """
    return reduce(lambda acumulado, fn: fn(acumulado), funciones, dato)
