"""Pruebas de equivalencia funcional, casos borde y arquitectura.

Valida la equivalencia exacta entre las tres implementaciones:
- ``procesar_imperativo`` (Implementación A)
- ``procesar_funcional_inmediato`` (Implementación B1, evaluación inmediata)
- ``procesar_funcional_perezoso`` (Implementación B2, evaluación perezosa)
"""

from __future__ import annotations

import ast
from dataclasses import FrozenInstanceError
import inspect
from pathlib import Path

import pytest

from src.domain.models import Partida, ResultadoPartida, ResumenEstadistico
from src.functional import (
    aplicar_pipeline,
    clasificar_rango,
    componer,
    crear_calculador_puntaje,
    ejecutar_pipeline,
    filtrar_partidas_perezoso,
    procesar_funcional_inmediato,
    procesar_funcional_perezoso,
    transformar_partidas_perezoso,
)
from src.generator.synthetic_data import generar_partidas, generar_partidas_stream
from src.imperative import procesar_imperativo

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent

RESUMEN_VACIO = ResumenEstadistico(
    total_partidas_validas=0,
    puntaje_total=0.0,
    puntaje_promedio=0.0,
    recompensas_totales=0,
    conteo_por_rango={"Bronce": 0, "Plata": 0, "Oro": 0, "Diamante": 0},
    jugador_destacado=None,
    puntaje_maximo=0.0,
)


def _assert_equivalencia_tres_implementaciones(
    partidas: list[Partida] | tuple[Partida, ...],
) -> ResumenEstadistico:
    """Ejecuta los tres procesadores y exige igualdad exacta entre todos."""
    res_imperativo = procesar_imperativo(partidas)
    res_inmediato = procesar_funcional_inmediato(partidas)
    res_perezoso = procesar_funcional_perezoso(partidas)

    assert res_imperativo == res_inmediato
    assert res_imperativo == res_perezoso
    return res_imperativo


# =============================================================================
# 6 CASOS DE PRUEBA OBLIGATORIOS (docs/03_PRUEBAS_Y_EXPERIMENTOS.md)
# =============================================================================


def test_01_equivalencia_estandar() -> None:
    """Caso obligatorio 1: equivalencia exacta en dataset sintético con semilla fija."""
    dataset_50 = generar_partidas(50, seed=42)
    resumen_50 = _assert_equivalencia_tres_implementaciones(dataset_50)

    assert resumen_50.total_partidas_validas > 0
    assert sum(resumen_50.conteo_por_rango.values()) == resumen_50.total_partidas_validas
    assert set(resumen_50.conteo_por_rango.keys()) == {"Bronce", "Plata", "Oro", "Diamante"}
    assert resumen_50.jugador_destacado is not None

    # Equivalencia también sobre flujo perezoso (Iterable[Partida], D-07)
    assert procesar_imperativo(generar_partidas_stream(50, seed=42)) == resumen_50
    assert procesar_funcional_inmediato(generar_partidas_stream(50, seed=42)) == resumen_50
    assert procesar_funcional_perezoso(generar_partidas_stream(50, seed=42)) == resumen_50


def test_02_coleccion_vacia() -> None:
    """Caso obligatorio 2: colección vacía retorna ceros, promedios 0.0 y jugador None."""
    assert _assert_equivalencia_tres_implementaciones([]) == RESUMEN_VACIO
    assert _assert_equivalencia_tres_implementaciones(()) == RESUMEN_VACIO


def test_03_unico_registro_valido() -> None:
    """Caso obligatorio 3: un único registro válido validando todos los cálculos paso a paso."""
    # NA (1.1): 1000 * 1.1 + 6 * 50 - 2 * 20 = 1100 + 300 - 40 = 1360.0 -> Plata (150)
    # KDA = 6 / max(1, 2) = 3.0 -> bono +100 => recompensa = 250
    partida = Partida(
        id_partida=1,
        jugador_id="JUG_0042",
        region="NA",
        modo="Ranked",
        puntuacion_base=1000,
        kills=6,
        muertes=2,
        duracion_min=15.0,
    )
    esperado = ResumenEstadistico(
        total_partidas_validas=1,
        puntaje_total=1360.0,
        puntaje_promedio=1360.0,
        recompensas_totales=250,
        conteo_por_rango={"Bronce": 0, "Plata": 1, "Oro": 0, "Diamante": 0},
        jugador_destacado="JUG_0042",
        puntaje_maximo=1360.0,
    )
    assert _assert_equivalencia_tres_implementaciones([partida]) == esperado


def test_04_valores_limite() -> None:
    """Caso obligatorio 4: muertes=0, duracion=5.0, kda=3.0, bordes de rango y truncado a 0.0."""
    # Validación directa de umbrales exactos en clasificar_rango (incl. D-03)
    assert clasificar_rango(0.0) == "Bronce"
    assert clasificar_rango(999.99) == "Bronce"
    assert clasificar_rango(1000.0) == "Plata"
    assert clasificar_rango(2499.99) == "Plata"
    assert clasificar_rango(2500.0) == "Oro"
    assert clasificar_rango(4999.99) == "Oro"
    assert clasificar_rango(5000.0) == "Diamante"

    partidas = [
        # Truncado negativo a 0.0 -> Bronce (50), muertes=5, kda=0.0
        Partida(1, "J_TRUNC", "LATAM", "Ranked", 0, 0, 5, 5.0),
        # Borde superior Bronce (EU: 1113 * 1.15 - 14 * 20 = 999.95) -> Bronce (50)
        Partida(2, "J_BRONCE", "EU", "Ranked", 1113, 0, 14, 5.0),
        # Borde exacto Plata (1000.0), muertes=0, kills=0 -> Plata (150)
        Partida(3, "J_PLATA_MIN", "LATAM", "Torneo", 1000, 0, 0, 5.0),
        # Borde superior Plata (EU: 2313 * 1.15 - 8 * 20 = 2499.95) -> Plata (150)
        Partida(4, "J_PLATA_MAX", "EU", "Ranked", 2313, 0, 8, 5.0),
        # Borde exacto Oro (2500.0), muertes=0, kills=3 -> kda=3.0 (+100), puntaje=2500 -> Oro (450)
        # p_base=2350 + 3*50 = 2500.0
        Partida(5, "J_ORO_MIN", "LATAM", "Ranked", 2350, 3, 0, 5.0),
        # Borde superior Oro (EU: 4713 * 1.15 - 21 * 20 = 4999.95) -> Oro (350)
        Partida(6, "J_ORO_MAX", "EU", "Torneo", 4713, 0, 21, 5.0),
        # Borde exacto Diamante (5000.0), muertes=0 -> Diamante (700)
        Partida(7, "J_DIAMANTE", "LATAM", "Ranked", 5000, 0, 0, 5.0),
        # Caso D-04: kda = 299 / 100 = 2.99 < 3.0 (sin bono), puntaje = 12950.0 -> Diamante (700)
        Partida(8, "J_KDA_299", "LATAM", "Ranked", 0, 299, 100, 5.0),
    ]

    resumen = _assert_equivalencia_tres_implementaciones(partidas)

    puntaje_total_esperado = round(
        0.0 + 999.95 + 1000.0 + 2499.95 + 2500.0 + 4999.95 + 5000.0 + 12950.0,
        2,
    )
    esperado = ResumenEstadistico(
        total_partidas_validas=8,
        puntaje_total=puntaje_total_esperado,
        puntaje_promedio=round(puntaje_total_esperado / 8, 2),
        recompensas_totales=50 + 50 + 150 + 150 + 450 + 350 + 700 + 700,
        conteo_por_rango={"Bronce": 2, "Plata": 2, "Oro": 2, "Diamante": 2},
        jugador_destacado="J_KDA_299",
        puntaje_maximo=12950.0,
    )
    assert resumen == esperado


def test_05_datos_invalidos_y_casuales() -> None:
    """Caso obligatorio 5: descarta puntuacion_base<0, kills<0, muertes<0, duracion<5.0 y Casual."""
    valida = Partida(1, "J_VALIDA", "ASIA", "Torneo", 1000, 4, 2, 10.0)
    # ASIA (1.2): 1000*1.2 + 4*50 - 2*20 = 1200 + 200 - 40 = 1360.0 -> Plata (150), kda=2.0
    partidas = [
        Partida(2, "J_INV_BASE", "NA", "Ranked", -1, 5, 1, 10.0),
        Partida(3, "J_INV_KILLS", "NA", "Ranked", 500, -1, 1, 10.0),
        Partida(4, "J_INV_MUERTES", "NA", "Ranked", 500, 5, -1, 10.0),  # D-10
        Partida(5, "J_INV_DUR", "NA", "Ranked", 500, 5, 1, 4.99),
        Partida(6, "J_CASUAL", "NA", "Casual", 500, 5, 1, 20.0),
        Partida(7, "J_NAN_DUR", "NA", "Ranked", 500, 5, 1, float("nan")),
        valida,
    ]
    esperado = ResumenEstadistico(
        total_partidas_validas=1,
        puntaje_total=1360.0,
        puntaje_promedio=1360.0,
        recompensas_totales=150,
        conteo_por_rango={"Bronce": 0, "Plata": 1, "Oro": 0, "Diamante": 0},
        jugador_destacado="J_VALIDA",
        puntaje_maximo=1360.0,
    )
    assert _assert_equivalencia_tres_implementaciones(partidas) == esperado


def test_06_inmutabilidad() -> None:
    """Caso obligatorio 6: la colección de entrada y los modelos inmutables no cambian."""
    lista_entrada = generar_partidas(50, seed=42)
    tupla_entrada = tuple(lista_entrada)
    copia_referencia = list(lista_entrada)

    res_eager_lista = procesar_funcional_inmediato(lista_entrada)
    res_lazy_lista = procesar_funcional_perezoso(lista_entrada)
    res_eager_tupla = procesar_funcional_inmediato(tupla_entrada)
    res_lazy_tupla = procesar_funcional_perezoso(tupla_entrada)

    assert lista_entrada == copia_referencia
    assert tupla_entrada == tuple(copia_referencia)
    assert res_eager_lista == res_lazy_lista == res_eager_tupla == res_lazy_tupla

    # Verificar frozen=True y slots=True (D-06) en Partida y ResultadoPartida
    partida = lista_entrada[0]
    resultado = ResultadoPartida(1, "J1", 2.0, 1200.0, "Plata", 150)

    assert not hasattr(partida, "__dict__")
    assert not hasattr(resultado, "__dict__")

    with pytest.raises(FrozenInstanceError):
        partida.kills = 999  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        resultado.puntaje_final = 9999.0  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        res_lazy_lista.total_partidas_validas = 0  # type: ignore[misc]


# =============================================================================
# CASOS COMPLEMENTARIOS APROBADOS EN D-10
# =============================================================================


def test_d10_todos_registros_invalidos() -> None:
    """D-10: una colección con 100% de registros inválidos equivale a colección vacía."""
    partidas_invalidas = [
        Partida(1, "J1", "NA", "Ranked", -10, 2, 1, 10.0),
        Partida(2, "J2", "EU", "Torneo", 100, -3, 1, 10.0),
        Partida(3, "J3", "LATAM", "Ranked", 100, 2, -2, 10.0),
        Partida(4, "J4", "ASIA", "Ranked", 100, 2, 1, 0.5),
        Partida(5, "J5", "NA", "Casual", 5000, 20, 0, 30.0),
    ]
    assert _assert_equivalencia_tres_implementaciones(partidas_invalidas) == RESUMEN_VACIO


def test_d10_empate_puntaje_maximo_conserva_primero() -> None:
    """D-10: ante empate en puntaje_maximo, jugador_destacado conserva el primero encontrado."""
    partidas = [
        Partida(1, "J_BAJO", "LATAM", "Ranked", 500, 0, 0, 10.0),
        Partida(2, "J_EMPATE_1", "LATAM", "Ranked", 3000, 0, 0, 10.0),
        Partida(3, "J_EMPATE_2", "LATAM", "Torneo", 3000, 0, 0, 10.0),
        Partida(4, "J_EMPATE_3", "LATAM", "Ranked", 2500, 10, 0, 10.0),  # también 3000.0
    ]
    resumen = _assert_equivalencia_tres_implementaciones(partidas)
    assert resumen.puntaje_maximo == 3000.0
    assert resumen.jugador_destacado == "J_EMPATE_1"


def test_d10_region_desconocida_usa_multiplicador_uno() -> None:
    """D-10: cualquier región fuera de NA/EU/LATAM/ASIA aplica multiplicador 1.0."""
    partida = Partida(1, "J_OCE", "OCE", "Ranked", 1200, 2, 1, 12.0)
    # 1200 * 1.0 + 2 * 50 - 1 * 20 = 1280.0 -> Plata (150), kda=2.0
    resumen = _assert_equivalencia_tres_implementaciones([partida])
    assert resumen.puntaje_total == 1280.0
    assert resumen.recompensas_totales == 150
    assert resumen.conteo_por_rango["Plata"] == 1


def test_d10_todas_validas_con_puntaje_cero() -> None:
    """D-02 / D-10: si todas las partidas válidas truncan a 0.0, jugador_destacado no es None."""
    partidas = [
        Partida(1, "J_CERO_1", "LATAM", "Ranked", 0, 0, 5, 10.0),
        Partida(2, "J_CERO_2", "NA", "Torneo", 10, 0, 10, 15.0),
    ]
    resumen = _assert_equivalencia_tres_implementaciones(partidas)
    assert resumen.total_partidas_validas == 2
    assert resumen.puntaje_total == 0.0
    assert resumen.puntaje_promedio == 0.0
    assert resumen.puntaje_maximo == 0.0
    assert resumen.jugador_destacado == "J_CERO_1"
    assert resumen.recompensas_totales == 100
    assert resumen.conteo_por_rango == {"Bronce": 2, "Plata": 0, "Oro": 0, "Diamante": 0}


def test_d10_determinismo_y_proporcion_generador() -> None:
    """D-10: el generador es determinista por semilla y produce ~5% de registros inválidos/casuales."""
    lote_a = generar_partidas(5000, seed=42)
    lote_b = generar_partidas(5000, seed=42)
    lote_c = generar_partidas(5000, seed=99)

    assert lote_a == lote_b
    assert lote_a != lote_c
    assert list(generar_partidas_stream(200, seed=42)) == generar_partidas(200, seed=42)

    resumen = _assert_equivalencia_tres_implementaciones(lote_a)
    proporcion_invalidos = (len(lote_a) - resumen.total_partidas_validas) / len(lote_a)
    assert 0.035 <= proporcion_invalidos <= 0.065


def test_d10_aislamiento_entre_paradigmas_y_sin_io() -> None:
    """D-10: verifica aislamiento total entre imperative y functional y ausencia de print() en src/."""
    src_dir = RAIZ_PROYECTO / "src"

    for archivo in src_dir.rglob("*.py"):
        arbol = ast.parse(archivo.read_text(encoding="utf-8"))
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name):
                assert nodo.func.id != "print", f"Se encontró print() en {archivo}"

            if isinstance(nodo, (ast.Import, ast.ImportFrom)):
                modulo = getattr(nodo, "module", "") or ""
                nombres = [alias.name for alias in nodo.names]
                referencias = [modulo, *nombres]
                if "imperative" in archivo.parts:
                    assert all(
                        "functional" not in ref for ref in referencias
                    ), f"Import prohibido desde functional en {archivo}"
                if "functional" in archivo.parts:
                    assert all(
                        "imperative" not in ref for ref in referencias
                    ), f"Import prohibido desde imperative en {archivo}"

    # Verificar que src/imperative/processor.py no use map/filter/reduce/comprensiones/generadores
    proc_imp = (src_dir / "imperative" / "processor.py").read_text(encoding="utf-8")
    arbol_imp = ast.parse(proc_imp)
    nodos_prohibidos = (
        ast.ListComp,
        ast.SetComp,
        ast.DictComp,
        ast.GeneratorExp,
        ast.Yield,
        ast.YieldFrom,
    )
    for nodo in ast.walk(arbol_imp):
        assert not isinstance(nodo, nodos_prohibidos), f"Construcción no imperativa: {type(nodo)}"
        if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name):
            assert nodo.func.id not in ("map", "filter", "reduce")


def test_componentes_funcionales_closure_composicion_generadores() -> None:
    """Verifica el comportamiento del closure, composición de funciones y generadores perezosos."""
    # Closure con copia defensiva de multiplicadores
    mults = {"NA": 2.0}
    calculador = crear_calculador_puntaje(bono_kill=100, penalizacion_muerte=10, multiplicadores=mults)
    mults["NA"] = 999.0
    partida = Partida(1, "J1", "NA", "Ranked", 100, 2, 1, 10.0)
    assert calculador(partida) == 390.0

    # Composición y pipelines
    f_comp = componer(lambda x: x * 2, lambda x: x + 3)
    f_pipe = aplicar_pipeline(lambda x: x + 3, lambda x: x * 2)
    assert f_comp(4) == 14
    assert f_pipe(4) == 14
    assert ejecutar_pipeline(4, lambda x: x + 3, lambda x: x * 2) == 14
    assert componer()(42) == 42

    # Generadores reales en lazy_processor
    assert inspect.isgeneratorfunction(filtrar_partidas_perezoso)
    assert inspect.isgeneratorfunction(transformar_partidas_perezoso)


def test_inmutabilidad_real_conteo_por_rango() -> None:
    """Auditoría: intentar mutar ``resumen.conteo_por_rango`` lanza ``TypeError``."""
    dataset = generar_partidas(50, seed=42)
    for procesador in (
        procesar_imperativo,
        procesar_funcional_inmediato,
        procesar_funcional_perezoso,
    ):
        resumen = procesador(dataset)
        with pytest.raises(TypeError):
            resumen.conteo_por_rango["Oro"] = 999  # type: ignore[index]

    # Verificar copia defensiva en ResumenEstadistico.__post_init__
    conteo_externo = {"Bronce": 1, "Plata": 0, "Oro": 0, "Diamante": 0}
    resumen_directo = ResumenEstadistico(1, 500.0, 500.0, 50, conteo_externo, "J1", 500.0)
    conteo_externo["Oro"] = 999
    assert resumen_directo.conteo_por_rango["Oro"] == 0
    with pytest.raises(TypeError):
        resumen_directo.conteo_por_rango["Oro"] = 999  # type: ignore[index]
