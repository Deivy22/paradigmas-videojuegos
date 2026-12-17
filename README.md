# `paradigmas-videojuegos` — Comparativa Empírica: Programación Imperativa vs. Programación Funcional en Python

Estudio comparativo de arquitectura, corrección, rendimiento temporal y consumo de memoria entre el **paradigma imperativo** y el **paradigma funcional** (en variantes **inmediata / eager** y **perezosa / lazy**) aplicados al procesamiento por lotes de estadísticas de partidas de videojuegos en Python 3.11+.

---

## 1. Descripción del Escenario (Opción E — Estadísticas de Videojuegos)

El sistema procesa colecciones de registros de partidas competitivas (`Partida`) y genera un reporte estadístico consolidado (`ResumenEstadistico`) aplicando reglas de negocio idénticas en las tres implementaciones:

1. **Filtrado de validez:** una partida es válida únicamente si cumple todas las condiciones:
   - `puntuacion_base >= 0`
   - `kills >= 0` y `muertes >= 0`
   - `duracion_min >= 5.0`
   - `modo in ("Ranked", "Torneo")` (se descartan partidas `"Casual"` y registros con valores inválidos)
2. **Transformación (`Partida` → `ResultadoPartida`):**
   - **KDA:** `kda = kills / max(1, muertes)` (sin redondeo previo para preservar exactitud en el umbral de bono).
   - **Multiplicador por región:** `NA: 1.1`, `EU: 1.15`, `LATAM: 1.0`, `ASIA: 1.2` (otra región: `1.0`).
   - **Puntaje final:** `max(0.0, round((puntuacion_base * multiplicador_region) + (kills * 50) - (muertes * 20), 2))`.
   - **Clasificación de rango:** `< 1000` → `"Bronce"`, `1000` a `2499.99` → `"Plata"`, `2500` a `4999.99` → `"Oro"`, `>= 5000` → `"Diamante"`.
   - **Recompensa en monedas:** base (`Bronce: 50`, `Plata: 150`, `Oro: 350`, `Diamante: 700`) más bono `+100` si `kda >= 3.0`.
3. **Consolidación (`ResumenEstadistico`):**
   - `total_partidas_validas`, `puntaje_total` (redondeado a 2 decimales), `puntaje_promedio` (`0.0` si no hay válidas), `recompensas_totales`, `conteo_por_rango` (inmutable con las 4 claves), `jugador_destacado` (mayor `puntaje_final`; ante empate, el primero encontrado; `None` si no hay válidas) y `puntaje_maximo`.

Las implementaciones `src/imperative/` y `src/functional/` están **totalmente aisladas** entre sí y libres de `print()` o efectos de I/O.

---

## 2. Estructura Modular del Repositorio

```text
paradigmas-videojuegos/
├── .gitignore
├── pytest.ini                         # Configura pythonpath = . para ejecutar pytest directamente
├── README.md
├── requirements.txt                   # matplotlib, pytest
├── src/
│   ├── __init__.py
│   ├── domain/
│   │   ├── __init__.py
│   │   └── models.py                  # Rango (Literal), Partida, ResultadoPartida, ResumenEstadistico
│   ├── generator/
│   │   ├── __init__.py
│   │   └── synthetic_data.py          # Generador determinista con semilla fija (~5% inválidos/casuales)
│   ├── imperative/
│   │   ├── __init__.py
│   │   └── processor.py               # Implementación A: ciclos for, if/elif/else y acumuladores mutables
│   └── functional/
│       ├── __init__.py
│       ├── pure_functions.py          # Funciones puras, closure y reductor inmutable en tupla plana
│       ├── composition.py             # Funciones de orden superior y composición tipada con TypeVar
│       ├── eager_processor.py         # Implementación B1: evaluación inmediata (listas intermedias)
│       └── lazy_processor.py          # Implementación B2: evaluación perezosa (generadores yield from)
├── tests/
│   └── test_equivalence.py            # 14 pruebas de equivalencia, casos borde, inmutabilidad y aislamiento
├── benchmarks/
│   ├── run_experiments.py             # Escenarios 100 a 1.000.000 + comparativa lazy vs eager
│   └── plot_results.py                # Generación de gráficos comparativos en PNG (300 DPI)
└── results/
    ├── mediciones.csv                 # Tiempos y memoria de las 3 implementaciones (100 a 1M)
    ├── lazy_vs_eager.csv              # Comparativa enfocada en 100K y 1M
    ├── system_info.txt                # Especificaciones del hardware y metodología de medición
    └── graficos/
        ├── tiempo_vs_registros.png
        ├── memoria_vs_registros.png
        └── lazy_vs_eager.png
```

---

## 3. Ubicación de los 9 Conceptos Funcionales Obligatorios

| # | Concepto Funcional | Archivo(s) | Funciones / Definiciones |
| :---: | :--- | :--- | :--- |
| 1 | **Funciones puras** | `src/functional/pure_functions.py` | `es_partida_valida`, `calcular_kda`, `clasificar_rango`, `determinar_recompensa`, `transformar_partida`, `acumular_resultado`, `construir_resumen` |
| 2 | **Inmutabilidad** | `src/domain/models.py`<br>`src/functional/pure_functions.py` | `@dataclass(frozen=True, slots=True)` en `Partida` y `ResultadoPartida`; `@dataclass(frozen=True)` + `MappingProxyType` en `ResumenEstadistico.__post_init__`; tupla plana inmutable `AcumuladorResumen` (`ACUMULADOR_INICIAL`) y tablas `MappingProxyType` |
| 3 | **Funciones de orden superior** | `src/functional/composition.py`<br>`src/functional/pure_functions.py` | `componer`, `aplicar_pipeline`, `ejecutar_pipeline`, `crear_calculador_puntaje` |
| 4 | **`filter`** | `src/functional/eager_processor.py`<br>`src/functional/lazy_processor.py` | `_filtrar_inmediato` (`list(filter(...))`) y `filtrar_partidas_perezoso` (`yield from filter(...)`) |
| 5 | **`map`** | `src/functional/eager_processor.py`<br>`src/functional/lazy_processor.py` | `_transformar_inmediato` (`list(map(...))`) y `transformar_partidas_perezoso` (`yield from map(...)`) |
| 6 | **`reduce`** | `src/functional/eager_processor.py`<br>`src/functional/lazy_processor.py`<br>`src/functional/composition.py` | `functools.reduce` en `_reducir_inmediato`, `_reducir_perezoso`, `componer` y `ejecutar_pipeline` |
| 7 | **Closure** | `src/functional/pure_functions.py` | `crear_calculador_puntaje(bono_kill=50, penalizacion_muerte=20, multiplicadores=...)` |
| 8 | **Generadores (Evaluación perezosa)** | `src/functional/lazy_processor.py`<br>`src/generator/synthetic_data.py` | `filtrar_partidas_perezoso`, `transformar_partidas_perezoso` (`yield from`), `procesar_funcional_perezoso`; `generar_partidas_stream` (`yield`) |
| 9 | **Composición de funciones** | `src/functional/composition.py`<br>`src/functional/eager_processor.py`<br>`src/functional/lazy_processor.py` | `componer`, `aplicar_pipeline` encadenando las 4 etapas en `_PIPELINE_INMEDIATO` y `_PIPELINE_PEREZOSO` |

---

## 4. Resultados Experimentales

### Entorno y Metodología (`results/system_info.txt`)

- **Fecha de ejecución:** `2026-12-17T17:18:35`
- **Intérprete:** `CPython 3.13.15`
- **Sistema Operativo:** `Windows-11-10.0.22631-SP0` (`AMD64`)
- **Procesador:** `Intel64 Family 6 Model 42 Stepping 7, GenuineIntel` (`4` núcleos lógicos)
- **Reproducibilidad:** semilla fija `seed=42` (~5% de registros inválidos o casuales; mismos datos de entrada para las 3 implementaciones)
- **Medición de tiempo:** promedio de 3 ejecuciones con `time.perf_counter()` en milisegundos, ejecutando `gc.collect()` antes de cada corrida y excluyendo generación de datos e impresión por consola.
- **Medición de memoria:** pico de memoria adicional en MB (4 decimales) mediante `tracemalloc.get_traced_memory()[1]` en una corrida separada de las mediciones de tiempo para evitar sobrecarga.

### Tabla Principal (`results/mediciones.csv`)

| Registros | Partidas Válidas | Imperativo (ms) | Funcional Eager (ms) | Funcional Lazy (ms) | Imperativo (MB) | Funcional Eager (MB) | Funcional Lazy (MB) | Equivalencia |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| 100 | 96 | 0.340 | 0.727 | 0.737 | 0.0011 | 0.0167 | 0.0020 | Si |
| 1,000 | 955 | 2.896 | 5.713 | 7.773 | 0.0011 | 0.1521 | 0.0020 | Si |
| 10,000 | 9,508 | 25.603 | 59.997 | 72.127 | 0.0012 | 1.5213 | 0.0021 | Si |
| 100,000 | 95,086 | 297.714 | 765.762 | 791.523 | 0.0012 | 15.1056 | 0.0021 | Si |
| 1,000,000 | 950,302 | 2,912.617 | 8,148.450 | 7,417.054 | 0.0012 | 151.7666 | 0.0021 | Si |

### Comparativa Evaluación Inmediata vs. Perezosa (`results/lazy_vs_eager.csv`)

| Registros | Partidas Válidas | Tiempo Eager (ms) | Tiempo Lazy (ms) | Memoria Eager (MB) | Memoria Lazy (MB) | Reducción Memoria | Equivalencia |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| 100,000 | 95,086 | 765.762 | 791.523 | 15.1056 | 0.0021 | **99.9862%** | Si |
| 1,000,000 | 950,302 | 8,148.450 | 7,417.054 | 151.7666 | 0.0021 | **99.9986%** | Si |

### Hallazgos Principales

- **Equivalencia total verificada:** las tres implementaciones producen resultados idénticos (`Si`) en las 14 pruebas unitarias y en todos los escenarios desde `100` hasta `1.000.000` de registros.
- **Tiempo de ejecución (`O(N)`):** la implementación imperativa fue ~2.55× más rápida que la funcional perezosa y ~2.80× más rápida que la funcional inmediata en `1.000.000` de registros (`2,912.6 ms` vs. `7,417.1 ms` y `8,148.5 ms`), debido a que opera en un único ciclo con variables locales sin instanciar objetos intermedios `ResultadoPartida` ni incurrir en el despacho de múltiples funciones por registro.
- **Complejidad espacial (`O(1)` vs. `O(N)`):** la evaluación inmediata (eager) escala linealmente hasta `151.7666 MB` adicionales al materializar listas intermedias de ~950.302 elementos, mientras que la evaluación perezosa (lazy) y el enfoque imperativo permanecen constantes en `0.0021 MB` y `0.0012 MB` respectivamente. En `1.000.000` de registros, **Lazy reduce el pico de memoria adicional en 99.9986%** y además resulta **~9.0% más rápida que Eager** al evitar la asignación y liberación de colecciones intermedias masivas.

### Gráficos Generados

![Tiempo de ejecución vs. cantidad de registros](results/graficos/tiempo_vs_registros.png)

![Memoria pico adicional vs. cantidad de registros](results/graficos/memoria_vs_registros.png)

![Comparativa Evaluación Inmediata (Eager) vs. Evaluación Perezosa (Lazy)](results/graficos/lazy_vs_eager.png)

---

## 5. Instalación y Ejecución Paso a Paso

### Requisitos previos
- Python **3.11 o superior**

### 1. Crear y activar el entorno virtual (`.venv`)

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Ejecutar la suite de pruebas de equivalencia (`pytest`)

Gracias a `pytest.ini` (`pythonpath = .`), las pruebas se ejecutan directamente desde la raíz del repositorio:

```bash
pytest -v
```

*(También funciona con `python -m pytest -v`.)*

### 4. Ejecutar los benchmarks de rendimiento y memoria

> **Nota:** la corrida completa hasta `1.000.000` de registros (incluyendo 3 repeticiones de tiempo y pasada aislada con `tracemalloc`) puede tardar entre 1 y 3 minutos dependiendo del procesador.

```bash
python benchmarks/run_experiments.py
```

*(Alternativamente: `python -m benchmarks.run_experiments`.)*

Esto generará o actualizará:
- `results/mediciones.csv`
- `results/lazy_vs_eager.csv`
- `results/system_info.txt`

### 5. Generar los gráficos comparativos en PNG

```bash
python benchmarks/plot_results.py
```

*(Alternativamente: `python -m benchmarks.plot_results`.)*

Los tres gráficos en alta resolución (300 DPI) se guardan en `results/graficos/`.
