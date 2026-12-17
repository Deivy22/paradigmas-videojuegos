"""Generación de gráficos comparativos en PNG a partir de los resultados CSV.

Lee ``results/mediciones.csv`` y ``results/lazy_vs_eager.csv`` y genera en
``results/graficos/``:
1. ``tiempo_vs_registros.png`` (3 series, eje X logarítmico)
2. ``memoria_vs_registros.png`` (3 series, eje X logarítmico, contraste O(1) vs O(N))
3. ``lazy_vs_eager.png`` (comparativa de tiempo y memoria con valores exactos)

Compatible tanto con ``python benchmarks/plot_results.py`` como con
``python -m benchmarks.plot_results`` (D-14).
"""

from __future__ import annotations

import csv
from pathlib import Path
import sys

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FixedFormatter, FixedLocator  # noqa: E402

RESULTS_DIR: Path = RAIZ_PROYECTO / "results"
MEDICIONES_CSV: Path = RESULTS_DIR / "mediciones.csv"
LAZY_VS_EAGER_CSV: Path = RESULTS_DIR / "lazy_vs_eager.csv"
GRAFICOS_DIR: Path = RESULTS_DIR / "graficos"

COLOR_IMPERATIVO = "#1f77b4"
COLOR_EAGER = "#d62728"
COLOR_LAZY = "#2ca02c"


def _formatear_registros(valor: int) -> str:
    """Etiqueta legible para ejes de cantidad de registros."""
    if valor >= 1_000_000:
        return f"{valor // 1_000_000}M"
    if valor >= 1_000:
        return f"{valor // 1_000}K"
    return str(valor)


def _cargar_csv(ruta: Path) -> list[dict[str, str]]:
    """Lee un archivo CSV en UTF-8 y retorna sus filas como diccionarios."""
    if not ruta.exists():
        raise FileNotFoundError(
            f"No se encontró {ruta}. Ejecuta primero benchmarks/run_experiments.py."
        )
    with ruta.open("r", newline="", encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def _configurar_eje_x_log(
    ax: plt.Axes,
    registros: list[int],
    factor_derecho: float = 1.65,
) -> None:
    """Configura el eje X logarítmico con etiquetas limpias para los escenarios."""
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(FixedLocator(registros))
    ax.xaxis.set_major_formatter(
        FixedFormatter([_formatear_registros(n) for n in registros])
    )
    ax.xaxis.set_minor_locator(FixedLocator([]))
    ax.set_xlim(min(registros) * 0.70, max(registros) * factor_derecho)


def graficar_tiempo_vs_registros(filas: list[dict[str, str]]) -> Path:
    """Genera ``tiempo_vs_registros.png`` con las 3 series en escala logarítmica en X."""
    registros = [int(f["registros"]) for f in filas]
    t_imp = [float(f["tiempo_imperativo_ms"]) for f in filas]
    t_eag = [float(f["tiempo_funcional_inmediato_ms"]) for f in filas]
    t_laz = [float(f["tiempo_funcional_perezoso_ms"]) for f in filas]

    fig, ax = plt.subplots(figsize=(9.5, 5.5), dpi=300)

    ax.plot(
        registros,
        t_imp,
        marker="o",
        linewidth=2.2,
        markersize=7,
        color=COLOR_IMPERATIVO,
        label="Imperativo (ciclos + acumuladores)",
    )
    ax.plot(
        registros,
        t_eag,
        marker="s",
        linewidth=2.2,
        markersize=7,
        color=COLOR_EAGER,
        label="Funcional Inmediato (Eager / listas)",
    )
    ax.plot(
        registros,
        t_laz,
        marker="^",
        linewidth=2.2,
        markersize=7,
        linestyle="--",
        color=COLOR_LAZY,
        label="Funcional Perezoso (Lazy / generadores)",
    )

    # Anotar valores en 1M evitando solapamientos
    ultimo_x = registros[-1]
    puntos_finales = sorted(
        [
            (t_imp[-1], COLOR_IMPERATIVO, f"{t_imp[-1]:.1f} ms"),
            (t_eag[-1], COLOR_EAGER, f"{t_eag[-1]:.1f} ms"),
            (t_laz[-1], COLOR_LAZY, f"{t_laz[-1]:.1f} ms"),
        ],
        key=lambda item: item[0],
    )
    y_max = max(t_imp[-1], t_eag[-1], t_laz[-1])
    separacion_min = y_max * 0.065
    posiciones_y: list[float] = []
    for valor_y, _, _ in puntos_finales:
        y_texto = valor_y
        if posiciones_y and y_texto - posiciones_y[-1] < separacion_min:
            y_texto = posiciones_y[-1] + separacion_min
        posiciones_y.append(y_texto)

    for (valor_y, color, texto), y_texto in zip(puntos_finales, posiciones_y):
        ax.annotate(
            texto,
            xy=(ultimo_x, valor_y),
            xytext=(ultimo_x * 1.18, y_texto),
            color=color,
            fontsize=9,
            fontweight="bold",
            va="center",
            arrowprops={"arrowstyle": "-", "color": color, "lw": 0.9, "alpha": 0.75},
        )

    _configurar_eje_x_log(ax, registros, factor_derecho=4.2)
    ax.set_ylim(bottom=0, top=max(y_max, posiciones_y[-1]) * 1.12)
    ax.set_xlabel("Cantidad de registros (escala logarítmica)", fontsize=11)
    ax.set_ylabel("Tiempo promedio de ejecución (ms)", fontsize=11)
    ax.set_title(
        "Tiempo de Ejecución vs. Cantidad de Registros\n"
        "(Promedio de 3 ejecuciones, seed=42)",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(loc="upper left", frameon=True, fontsize=9.5)

    salida = GRAFICOS_DIR / "tiempo_vs_registros.png"
    fig.tight_layout()
    fig.savefig(salida, dpi=300)
    plt.close(fig)
    return salida


def graficar_memoria_vs_registros(filas: list[dict[str, str]]) -> Path:
    """Genera ``memoria_vs_registros.png`` evidenciando el contraste O(1) vs O(N)."""
    registros = [int(f["registros"]) for f in filas]
    m_imp = [float(f["memoria_imperativo_mb"]) for f in filas]
    m_eag = [float(f["memoria_funcional_inmediato_mb"]) for f in filas]
    m_laz = [float(f["memoria_funcional_perezoso_mb"]) for f in filas]

    fig, ax = plt.subplots(figsize=(9.5, 5.5), dpi=300)

    ax.plot(
        registros,
        m_eag,
        marker="s",
        linewidth=2.4,
        markersize=7,
        color=COLOR_EAGER,
        label="Funcional Inmediato — Eager (O(N))",
    )
    ax.plot(
        registros,
        m_imp,
        marker="o",
        linewidth=2.2,
        markersize=7,
        color=COLOR_IMPERATIVO,
        label="Imperativo (O(1))",
    )
    ax.plot(
        registros,
        m_laz,
        marker="^",
        linewidth=2.2,
        markersize=7,
        linestyle="--",
        color=COLOR_LAZY,
        label="Funcional Perezoso — Lazy (O(1))",
    )

    ultimo_x = registros[-1]
    y_max = max(m_eag)

    # Anotación para Eager O(N) en zona despejada a la izquierda de la curva
    ax.annotate(
        f"Eager (1M):\n{m_eag[-1]:.4f} MB  [O(N)]",
        xy=(ultimo_x, m_eag[-1]),
        xytext=(15_000, m_eag[-1] * 0.86),
        color=COLOR_EAGER,
        fontsize=9.5,
        fontweight="bold",
        bbox={"boxstyle": "round,pad=0.4", "fc": "#fff5f5", "ec": COLOR_EAGER, "lw": 1},
        arrowprops={"arrowstyle": "->", "color": COLOR_EAGER, "lw": 1.3},
    )

    # Anotación combinada para Imperativo y Lazy O(1) en zona despejada
    ax.annotate(
        f"Imperativo (1M): {m_imp[-1]:.4f} MB  [O(1)]\n"
        f"Lazy (1M): {m_laz[-1]:.4f} MB  [O(1)]",
        xy=(ultimo_x, max(m_imp[-1], m_laz[-1])),
        xytext=(2_200, y_max * 0.34),
        color="#1b4332",
        fontsize=9.2,
        fontweight="bold",
        bbox={"boxstyle": "round,pad=0.4", "fc": "#f0fff4", "ec": COLOR_LAZY, "lw": 1},
        arrowprops={
            "arrowstyle": "->",
            "color": COLOR_LAZY,
            "lw": 1.3,
            "connectionstyle": "arc3,rad=0.14",
        },
    )

    _configurar_eje_x_log(ax, registros, factor_derecho=1.8)
    ax.set_ylim(bottom=-y_max * 0.03, top=y_max * 1.14)
    ax.set_xlabel("Cantidad de registros (escala logarítmica)", fontsize=11)
    ax.set_ylabel("Memoria pico adicional (MB)", fontsize=11)
    ax.set_title(
        "Memoria Pico Adicional vs. Cantidad de Registros\n"
        "(Contraste de complejidad espacial O(1) vs. O(N), tracemalloc)",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(loc="upper left", frameon=True, fontsize=9.5)

    salida = GRAFICOS_DIR / "memoria_vs_registros.png"
    fig.tight_layout()
    fig.savefig(salida, dpi=300)
    plt.close(fig)
    return salida


def graficar_lazy_vs_eager(filas: list[dict[str, str]]) -> Path:
    """Genera ``lazy_vs_eager.png`` comparando tiempo y memoria con valores anotados."""
    etiquetas = [_formatear_registros(int(f["registros"])) for f in filas]
    t_eag = [float(f["tiempo_eager_ms"]) for f in filas]
    t_laz = [float(f["tiempo_lazy_ms"]) for f in filas]
    m_eag = [float(f["memoria_eager_mb"]) for f in filas]
    m_laz = [float(f["memoria_lazy_mb"]) for f in filas]
    red_pct = [float(f["reduccion_memoria_pct"]) for f in filas]

    fig, (ax_tiempo, ax_memoria) = plt.subplots(1, 2, figsize=(12.2, 5.4), dpi=300)
    x_pos = list(range(len(etiquetas)))
    ancho = 0.35

    # Panel izquierdo: Tiempo promedio (ms)
    barras_t_eag = ax_tiempo.bar(
        [x - ancho / 2 for x in x_pos],
        t_eag,
        width=ancho,
        color=COLOR_EAGER,
        label="Inmediato (Eager)",
    )
    barras_t_laz = ax_tiempo.bar(
        [x + ancho / 2 for x in x_pos],
        t_laz,
        width=ancho,
        color=COLOR_LAZY,
        label="Perezoso (Lazy)",
    )

    for barra in barras_t_eag:
        altura = barra.get_height()
        ax_tiempo.text(
            barra.get_x() + barra.get_width() / 2,
            altura,
            f"{altura:.1f} ms",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color=COLOR_EAGER,
        )
    for barra in barras_t_laz:
        altura = barra.get_height()
        ax_tiempo.text(
            barra.get_x() + barra.get_width() / 2,
            altura,
            f"{altura:.1f} ms",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color=COLOR_LAZY,
        )

    ax_tiempo.set_xticks(x_pos)
    ax_tiempo.set_xticklabels([f"{e} registros" for e in etiquetas], fontsize=10)
    ax_tiempo.set_ylabel("Tiempo promedio (ms)", fontsize=10.5)
    ax_tiempo.set_title("Tiempo de Ejecución", fontsize=11.5, fontweight="bold")
    ax_tiempo.set_ylim(0, max(max(t_eag), max(t_laz)) * 1.18)
    ax_tiempo.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax_tiempo.legend(loc="upper left", fontsize=9)

    # Panel derecho: Memoria pico adicional (MB)
    barras_m_eag = ax_memoria.bar(
        [x - ancho / 2 for x in x_pos],
        m_eag,
        width=ancho,
        color=COLOR_EAGER,
        label="Inmediato (Eager)",
    )
    barras_m_laz = ax_memoria.bar(
        [x + ancho / 2 for x in x_pos],
        m_laz,
        width=ancho,
        color=COLOR_LAZY,
        label="Perezoso (Lazy)",
    )

    max_mem = max(max(m_eag), max(m_laz))
    for barra in barras_m_eag:
        altura = barra.get_height()
        ax_memoria.text(
            barra.get_x() + barra.get_width() / 2,
            altura + max_mem * 0.015,
            f"{altura:.4f} MB",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color=COLOR_EAGER,
        )
    for barra, pct in zip(barras_m_laz, red_pct):
        altura = barra.get_height()
        ax_memoria.text(
            barra.get_x() + barra.get_width() / 2,
            altura + max_mem * 0.015,
            f"{altura:.4f} MB\n(-{pct:.4f}%)",
            ha="center",
            va="bottom",
            fontsize=8.6,
            fontweight="bold",
            color=COLOR_LAZY,
        )

    ax_memoria.set_xticks(x_pos)
    ax_memoria.set_xticklabels([f"{e} registros" for e in etiquetas], fontsize=10)
    ax_memoria.set_ylabel("Memoria pico adicional (MB)", fontsize=10.5)
    ax_memoria.set_title("Memoria Pico Adicional (tracemalloc)", fontsize=11.5, fontweight="bold")
    ax_memoria.set_ylim(0, max_mem * 1.22)
    ax_memoria.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax_memoria.legend(loc="upper left", fontsize=9)

    fig.suptitle(
        "Evaluación Inmediata (Eager) vs. Evaluación Perezosa (Lazy)",
        fontsize=13.5,
        fontweight="bold",
        y=0.98,
    )

    salida = GRAFICOS_DIR / "lazy_vs_eager.png"
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(salida, dpi=300)
    plt.close(fig)
    return salida


def generar_graficos() -> list[Path]:
    """Genera los 3 gráficos PNG a partir de los archivos CSV de resultados."""
    GRAFICOS_DIR.mkdir(parents=True, exist_ok=True)
    filas_mediciones = _cargar_csv(MEDICIONES_CSV)
    filas_lazy_vs_eager = _cargar_csv(LAZY_VS_EAGER_CSV)

    rutas = [
        graficar_tiempo_vs_registros(filas_mediciones),
        graficar_memoria_vs_registros(filas_mediciones),
        graficar_lazy_vs_eager(filas_lazy_vs_eager),
    ]
    print("Gráficos generados:")
    for ruta in rutas:
        print(f"  - {ruta}")
    return rutas


if __name__ == "__main__":
    generar_graficos()
