"""Benchmark reproducible de rendimiento y memoria para los 3 procesadores.

Compara `procesar_imperativo`, `procesar_funcional_inmediato` y
`procesar_funcional_perezoso` en escenarios de 100 a 1.000.000 de registros
con semilla fija (`seed=42`), generando:
- ``results/mediciones.csv`` (D-01, D-13)
- ``results/lazy_vs_eager.csv`` (enfocado en 100.000 y 1.000.000 registros)
- ``results/system_info.txt`` (D-09)

Compatible tanto con ``python benchmarks/run_experiments.py`` como con
``python -m benchmarks.run_experiments`` (D-14).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
import csv
from datetime import datetime
import gc
import os
from pathlib import Path
import platform
import sys
import time
import tracemalloc

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from src.domain.models import Partida, ResumenEstadistico  # noqa: E402
from src.functional import (  # noqa: E402
    procesar_funcional_inmediato,
    procesar_funcional_perezoso,
)
from src.generator import generar_partidas  # noqa: E402
from src.imperative import procesar_imperativo  # noqa: E402

SEED: int = 42
REPETICIONES: int = 3
ESCENARIOS: tuple[int, ...] = (100, 1_000, 10_000, 100_000, 1_000_000)
ESCENARIOS_LAZY_VS_EAGER: frozenset[int] = frozenset((100_000, 1_000_000))

RESULTS_DIR: Path = RAIZ_PROYECTO / "results"
MEDICIONES_CSV: Path = RESULTS_DIR / "mediciones.csv"
LAZY_VS_EAGER_CSV: Path = RESULTS_DIR / "lazy_vs_eager.csv"
SYSTEM_INFO_TXT: Path = RESULTS_DIR / "system_info.txt"

Procesador = Callable[[Iterable[Partida]], ResumenEstadistico]


def obtener_info_sistema() -> str:
    """Construye el reporte textual de especificaciones del entorno de ejecución."""
    lineas = [
        "=== Especificaciones del Entorno de Benchmark ===",
        f"Fecha de ejecucion : {datetime.now().isoformat(timespec='seconds')}",
        f"Python             : {platform.python_implementation()} {platform.python_version()}",
        f"Sistema Operativo  : {platform.platform()}",
        f"Arquitectura       : {platform.machine()}",
        f"Procesador         : {platform.processor() or 'No disponible'}",
        f"Nucleos logicos    : {os.cpu_count()}",
        f"Semilla fija       : {SEED}",
        f"Repeticiones tiempo: {REPETICIONES}",
        f"Escenarios         : {', '.join(f'{n:,}' for n in ESCENARIOS)}",
        "Metodologia        : gc.collect() antes de cada medicion; tiempo con time.perf_counter()",
        "                     en ms; memoria pico adicional con tracemalloc en ejecucion separada",
        "                     (excluye generacion de datos e impresion por consola).",
    ]
    return "\n".join(lineas) + "\n"


def medir_tiempo_promedio_ms(
    procesador: Procesador,
    partidas: list[Partida],
    repeticiones: int = REPETICIONES,
) -> tuple[float, ResumenEstadistico]:
    """Mide el tiempo promedio (ms) en ``repeticiones`` ejecuciones limpias."""
    tiempos_ms: list[float] = []
    ultimo_resumen: ResumenEstadistico | None = None

    for _ in range(repeticiones):
        gc.collect()
        inicio = time.perf_counter()
        ultimo_resumen = procesador(partidas)
        fin = time.perf_counter()
        tiempos_ms.append((fin - inicio) * 1000.0)

    assert ultimo_resumen is not None
    promedio_ms = sum(tiempos_ms) / len(tiempos_ms)
    return promedio_ms, ultimo_resumen


def medir_memoria_pico_mb(
    procesador: Procesador,
    partidas: list[Partida],
) -> tuple[float, ResumenEstadistico]:
    """Mide el pico de memoria adicional (MB) con ``tracemalloc`` en ejecución aislada."""
    gc.collect()
    tracemalloc.start()
    try:
        resumen = procesador(partidas)
        _, pico_bytes = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    pico_mb = pico_bytes / (1024 * 1024)
    return pico_mb, resumen


def ejecutar_experimentos() -> None:
    """Ejecuta todos los escenarios, verifica equivalencia y escribe los resultados."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    info_sistema = obtener_info_sistema()
    SYSTEM_INFO_TXT.write_text(info_sistema, encoding="utf-8")
    print(info_sistema, flush=True)

    filas_mediciones: list[dict[str, str | int]] = []
    filas_lazy_vs_eager: list[dict[str, str | int]] = []

    encabezado = (
        f"{'Registros':>10} | {'Imp (ms)':>10} | {'Eager (ms)':>11} | "
        f"{'Lazy (ms)':>10} | {'Imp (MB)':>9} | {'Eager (MB)':>10} | "
        f"{'Lazy (MB)':>9} | {'Eq':>3}"
    )
    print(encabezado, flush=True)
    print("-" * len(encabezado), flush=True)

    for cantidad in ESCENARIOS:
        # Generación fuera de toda medición de tiempo y memoria
        partidas = generar_partidas(cantidad, seed=SEED)

        # Mediciones de tiempo (3 repeticiones promedio, sin tracemalloc)
        t_imp_ms, res_t_imp = medir_tiempo_promedio_ms(procesar_imperativo, partidas)
        t_eag_ms, res_t_eag = medir_tiempo_promedio_ms(procesar_funcional_inmediato, partidas)
        t_laz_ms, res_t_laz = medir_tiempo_promedio_ms(procesar_funcional_perezoso, partidas)

        # Mediciones de memoria pico adicional (ejecución separada con tracemalloc)
        m_imp_mb, res_m_imp = medir_memoria_pico_mb(procesar_imperativo, partidas)
        m_eag_mb, res_m_eag = medir_memoria_pico_mb(procesar_funcional_inmediato, partidas)
        m_laz_mb, res_m_laz = medir_memoria_pico_mb(procesar_funcional_perezoso, partidas)

        equivalentes = (
            res_t_imp
            == res_t_eag
            == res_t_laz
            == res_m_imp
            == res_m_eag
            == res_m_laz
        )
        etiqueta_eq = "Si" if equivalentes else "No"

        filas_mediciones.append(
            {
                "registros": cantidad,
                "partidas_validas": res_t_imp.total_partidas_validas,
                "tiempo_imperativo_ms": f"{t_imp_ms:.3f}",
                "tiempo_funcional_inmediato_ms": f"{t_eag_ms:.3f}",
                "tiempo_funcional_perezoso_ms": f"{t_laz_ms:.3f}",
                "memoria_imperativo_mb": f"{m_imp_mb:.4f}",
                "memoria_funcional_inmediato_mb": f"{m_eag_mb:.4f}",
                "memoria_funcional_perezoso_mb": f"{m_laz_mb:.4f}",
                "equivalencia": etiqueta_eq,
            }
        )

        if cantidad in ESCENARIOS_LAZY_VS_EAGER:
            reduccion_pct = (
                ((m_eag_mb - m_laz_mb) / m_eag_mb) * 100.0 if m_eag_mb > 0.0 else 0.0
            )
            filas_lazy_vs_eager.append(
                {
                    "registros": cantidad,
                    "partidas_validas": res_t_imp.total_partidas_validas,
                    "tiempo_eager_ms": f"{t_eag_ms:.3f}",
                    "tiempo_lazy_ms": f"{t_laz_ms:.3f}",
                    "memoria_eager_mb": f"{m_eag_mb:.4f}",
                    "memoria_lazy_mb": f"{m_laz_mb:.4f}",
                    "reduccion_memoria_pct": f"{reduccion_pct:.4f}",
                    "equivalencia": etiqueta_eq,
                }
            )

        print(
            f"{cantidad:>10,} | {t_imp_ms:>10.3f} | {t_eag_ms:>11.3f} | "
            f"{t_laz_ms:>10.3f} | {m_imp_mb:>9.4f} | {m_eag_mb:>10.4f} | "
            f"{m_laz_mb:>9.4f} | {etiqueta_eq:>3}",
            flush=True,
        )

        # Liberar el dataset antes de pasar al siguiente escenario
        del partidas
        gc.collect()

        if not equivalentes:
            raise AssertionError(
                f"Fallo de equivalencia en escenario de {cantidad} registros."
            )

    with MEDICIONES_CSV.open("w", newline="", encoding="utf-8") as archivo:
        writer = csv.DictWriter(archivo, fieldnames=list(filas_mediciones[0].keys()))
        writer.writeheader()
        writer.writerows(filas_mediciones)

    with LAZY_VS_EAGER_CSV.open("w", newline="", encoding="utf-8") as archivo:
        writer = csv.DictWriter(archivo, fieldnames=list(filas_lazy_vs_eager[0].keys()))
        writer.writeheader()
        writer.writerows(filas_lazy_vs_eager)

    print("\nArchivos generados:", flush=True)
    print(f"  - {MEDICIONES_CSV}", flush=True)
    print(f"  - {LAZY_VS_EAGER_CSV}", flush=True)
    print(f"  - {SYSTEM_INFO_TXT}", flush=True)


if __name__ == "__main__":
    ejecutar_experimentos()
