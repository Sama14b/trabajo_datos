# Apartado 4 · Limpiar, transformar y normalizar los datos (ETL con Pentaho)

El ETL carga el **almacén diseñado en la memoria (apartado 4): una constelación de hechos**, implementado en MySQL (`db_eventos`, creado con `sql/diseno_fisico.sql`).

La tabla describe los CSV que genera Pentaho en `datos/clean/`. En MySQL se cargan las 7 dimensiones y los 3 hechos (10 tablas); `observacion_evento` y `afectacion_incidencia` se quedan como CSV de apoyo: T11 las usa para asignar `id_evento` e `id_incidencia` a cada hecho, y T09b para los valores atípicos.

| Tabla | Grano | Contenido | Filas |
|---|---|---|---|
| `dim_tiempo` | mes | id_tiempo (AAAAMM), año, mes, trimestre, nombre del mes, días del mes, temporada | 144 |
| `dim_ciudad` | ciudad | código INE, nombres, provincia, comunidad autónoma, población y su año, coordenadas, Wikidata, aeropuerto, operador | 2 |
| `dim_evento` | edición | fiesta, año, sede, fechas, duración, si se celebró | 24 |
| `dim_incidencia` | incidencia | tipo (COVID, DANA, huelga), ámbito, fechas, si afecta al análisis | 6 |
| `dim_procedencia` / `dim_tipo_alojamiento` / `dim_medio_transporte` | categoría | categorías codificadas (1, 2, 3); el medio de transporte incluye ámbito (urbano / interurbano) y operador | 2 / 2 / 3 |
| **`hecho_demanda_hotelera`** | mes × ciudad × procedencia | viajeros, pernoctaciones, estancia_media | 564 |
| **`hecho_oferta_alojamiento`** | mes × ciudad × tipo | establecimientos, plazas, grado_ocupacion (hoteles), altas_registro (viviendas) | 566 |
| **`hecho_movilidad`** | mes × ciudad × medio | pasajeros (en MySQL, columna `viajeros`) | 554 |
| `observacion_evento` | edición × ciudad × mes | rol_ciudad (sede / control), periodo (fiesta / referencia) | 96 |
| `afectacion_incidencia` | incidencia × ciudad × mes | (sin medidas) | 45 |

## 1. Qué hay en cada carpeta

```
entrega/
├── datos/
│   ├── raw/            DATOS ORIGINALES (incluye incidencias/incidencias.csv). Solo wikidata/wikidata_ciudades.csv
│   │                   se refresca: el job J00 lo descarga de nuevo del servicio web en cada ejecución
│   ├── clean/          lo que genera PENTAHO (aparece al ejecutar): las 12 tablas + validacion/ + errores/
│   └── clean_python/   lo mismo generado por Python, para comparar
└── etl/
    ├── pentaho/        LO QUE SE ABRE EN SPOON: T01 … T11 y el job J00
    ├── python/         etl_referencia.py (misma limpieza) y comparar_con_pentaho.py
    └── sql/            diseno_fisico.sql (crea las 10 tablas en MySQL, una sola vez)
                        y vaciar_tablas_mysql.sql (lo ejecuta J00 antes de cada carga)
```

## 2. Cómo ejecutarlo

En Spoon, abrir y ejecutar (▶ → Run) **en este orden**, porque unas usan lo que generan otras:

| # | Transformación | Lee | Genera |
|---|---|---|---|
| T01 | `T01_dim_tiempo` | — (se genera) | dim_tiempo |
| T02 | `T02_dim_ciudad` | Wikidata + INE 2078 | dim_ciudad |
| T03a | `T03a_eventos` | eventos.csv | dim_evento, observacion_evento |
| T03b | `T03b_incidencias` | incidencias.csv, dim_tiempo | dim_incidencia, afectacion_incidencia |
| T04 | `T04_hecho_demanda_hotelera` | INE 2078 | hecho_demanda_hotelera, dim_procedencia |
| T05 | `T05_vut_gva_limpieza` | registro GVA (90.015 filas) | stg_vut_gva (una vivienda por fila, limpia) |
| T06 | `T06_vut_gva_mensual` | stg_vut_gva | stg_vut_gva_mensual (altas y stock por mes) |
| T07 | `T07_hecho_oferta_alojamiento` | INE 2076, INE experimental, stg_vut_gva_mensual | hecho_oferta_alojamiento, dim_tipo_alojamiento |
| T08 | `T08_hecho_movilidad` | Eurostat, INE 20193 | hecho_movilidad, dim_medio_transporte |
| T09a | `T09a_validacion_ocupacion` | hechos de demanda y oferta (el grado del INE se toma del hecho de oferta) | validacion/validacion_grado_ocupacion.csv |
| T09b | `T09b_outliers` | hechos de demanda y movilidad, afectacion_incidencia | validacion/outliers_detectados.csv |
| T10 | `T10_carga_dimensiones` | dim_*.csv | las 7 dimensiones en MySQL (`db_eventos`) |
| T11 | `T11_carga_hechos` | hecho_*.csv, dim_evento, afectacion_incidencia | los 3 hechos en MySQL, con `id_ciudad`, `id_evento` e `id_incidencia` |

O todo seguido con **`J00_etl_completo.kjb`** (ver apartado 2.1). Con `CARGAR_DW = S` también vacía las tablas de MySQL (`sql/vaciar_tablas_mysql.sql`) y las carga (T10 y T11). Las tablas se crean antes, **una sola vez**, con `sql/diseno_fisico.sql`.

### 2.1 Job J00 (flujo de trabajo)

Sigue el esquema del tema 7: **inicio → parametrización → llamada a transformaciones → fin**, con gestión de errores.

```
START → ¿Existen los 9 ficheros de entrada? → Descargar Wikidata (HTTP)
      → T01 → T02 → … → T09b → ¿CARGAR_DW = S? ──no──→ Fin OK
                                    └─sí→ Vaciar tablas (SQL) → T10 → T11 → Fin OK
Cualquier error (flecha roja) → Write to log → Abortar ETL
```

- **Parámetros del job** (doble clic en el lienzo → *Parámetros*), que se pasan a todas las transformaciones: `DIR_RAW`, `DIR_CLEAN`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASS` y `CARGAR_DW`.
- Todas las transformaciones usan la conexión **`DW`**, definida con esas variables (`${DB_HOST}`…). Al ejecutar desde el job, sus valores **sustituyen** a los que T10 y T11 tienen por defecto, así que solo hay que cambiarlos en el job.
- Si no hay red, la descarga de Wikidata deja un aviso en el log y se usa la copia local.
- Resultado de la ejecución completa: dimensiones 144 / 2 / 24 / 6 / 2 / 2 / 3 filas; hechos 564 / 566 / 554 filas.

**Comprobación final:** `python3 etl/python/comparar_con_pentaho.py` compara `datos/clean` (Pentaho) con `datos/clean_python`, fichero a fichero.

> Corrección tras la primera ejecución del job: Wikidata pasó a devolver la población con decimales (`840792.0`) y la conversión a entero de T02 fallaba. Se añadió en T02 (*Extraer wikidata_id y limpiar coord*) la regex `\.0+$` sobre `poblacion`, y el mismo cambio en `etl_referencia.py`.

## 3. Requisitos del enunciado → dónde se cumplen

| Requisito | Ejemplo con nuestros datos | Dónde (transformación · paso) |
|---|---|---|
| Conectar con **ficheros** | 9 CSV en UTF-8, UTF-8 con BOM e **ISO-8859-1** | todas · *CSV file input* |
| Conectar con **servicios web** | consulta SPARQL a Wikidata | J00 · *HTTP* |
| Conectar con **BD** | vaciado de tablas y carga en MySQL | J00 · *SQL*; T10–T11 · *Table output*; T11 · *Database lookup* |
| **Fusión** de fuentes | INE + Wikidata por código INE; hoteles INE + viviendas INE + registro GVA; Eurostat + INE | T02 · *Stream lookup*; T07 y T08 · unión de dos ramas; T03a y T03b · *Join rows* |
| Seleccionar / filtrar / ordenar | de 144.072 filas del INE 2078 quedan 1.128; solo 3 de 7 variables del INE 2076 | *Filter rows*, *Select values*, *Sort rows* |
| **Corregir errores** | `5.369.00` → 5369 (116); `19.522` y `71,92`; tipos de vía C/CALLE → CL (382); viajeros en miles → ×1000 | T05 · *Replace in string* / *Value mapper*; T04, T07 · conversión con máscara; T08 · *Calculator* |
| **Valores que faltan** | `.` del INE (mayo y junio de 2020) → NULL; viviendas y plazas del INE (tipo vivienda) solo en 13 meses → NULL el resto; habitaciones y dormitorios desde las plazas (15); `estudio` vacío → 'N'; fiestas no celebradas → mes habitual | T04 · *Null if*; T07 · *Stream lookup*; T05 · *Calculator* e *If null*; T03a · *Stream lookup* |
| **Redundancia** | 9 columnas constantes de Eurostat; del INE 2076 no se guardan habitaciones, personal ni los otros grados de ocupación; columna «ciudad» de eventos (= código INE); municipio, provincia y nombre del registro GVA; duplicados por signatura | T08 · *Select values*; T07 · filtro de variables; T05 · *Unique rows* |
| FE · **splitting** | `2024M03` → año y mes; `Point(lon lat)` → longitud y latitud; dirección → 7 campos | *Split fields*; T05 · *Regex evaluation* |
| FE · **codificación de categorías** | procedencia → 1/2; tipo de alojamiento → 1/2; medio → 1/2/3 (y one-hot del rango de plazas en T05) | T04, T07, T08 · *Value mapper* + *Data grid*; T05 · *Formula* |
| FE · **binning** | temporada turística (baja, media o alta) a partir del mes; rangos de plazas y de superficie | T01, T05 · *Number range* |
| FE · nuevas variables | estancia media, id_tiempo, trimestre, días del mes, duración de eventos e incidencias, densidad | T04, T01, T03a, T03b, T02 |
| **Enriquecer** | coordenadas, población (y su año), superficie y QID de Wikidata; jerarquía provincia → CA; aeropuerto y operador | T02 |
| **Outliers** | 109 altas del 16/11/1993 (fecha por defecto) marcadas como dudosas; **71 meses atípicos**, de los que **57 coinciden con una incidencia** (COVID, DANA, huelgas) | T05; T09b · *Group by MEDIAN* + *Stream lookup* a afectacion_incidencia |
| **Validar** | grado de ocupación calculado frente al del INE (diferencia mediana de 0,79 pp); fechas coherentes; pernoctaciones ≥ viajeros; *Data validator* (signatura, plazas en [1,30], fecha de alta) en el registro de viviendas; claves foráneas del almacén al cargar | T09a; T03a; T03b; T04; T05; T11 |
| Flujo de trabajo | comprobación de ficheros → HTTP → T01…T09b → [vaciar tablas → T10 → T11]; ante cualquier error: log y abortar | J00 |

## 4. Decisiones (para la memoria)

- **Claves:** `id_tiempo = año·100 + mes` (202403) es una clave natural estable, así que los hechos la llevan ya calculada. En los CSV la ciudad se identifica por `codigo_ine`; en MySQL `DIM_CIUDAD` tiene una clave subrogada (`id_ciudad`, AUTO_INCREMENT) y T11 la busca por `codigo_ine` (*Database lookup*). Si una fila no encuentra su ciudad, MySQL la rechaza por la clave foránea. `id_incidencia` es la incidencia que afecta a todo en esa ciudad y mes.
- **Mes de referencia = mes anterior** (febrero para Fallas, mayo para Hogueras, agosto para Fallas 2021), como dice la memoria. Las ediciones no celebradas (2020, Hogueras 2021) también tienen sus 4 observaciones, con el mes habitual: `dim_evento.celebrado` permite filtrarlas o usarlas como contrafactual.
- **Oferta de alojamiento** (según el diseño lógico y físico): para hoteles (tipo 1), `establecimientos`, `plazas` y `grado_ocupacion` del INE 2076; para viviendas turísticas (tipo 2), `establecimientos` y `plazas` = viviendas y plazas del INE experimental (solo en los 13 meses que mide el INE, NULL el resto) y `altas_registro` = altas del registro GVA. Cada fuente llega hasta su último dato publicado: hoteles hasta 2026-09 y GVA hasta 2026-10.
- **Los outliers no se borran:** son datos reales (la COVID es precisamente lo que hay que aislar). Se detectan y se cruzan con `afectacion_incidencia`. Los 14 que no explica ninguna incidencia son el verano de 2020 y junio–julio de 2021: restricciones sin estado de alarma. **Habría que añadirlas a `incidencias.csv`** (o explicarlo en la memoria).
- **Grado de ocupación:** se guarda en `hecho_oferta_alojamiento` (hoteles) con el valor publicado por el INE. Además, en T09a (que lo lee del hecho de oferta) se recalcula como pernoctaciones / (plazas × días del mes) y se compara con el del INE para validarlo. Coincide con una diferencia mediana de 0,79 pp. Los 15 meses que superan ±3 pp son todos de **agosto**, en los que el INE usa los días de apertura real.
- **Población:** Wikidata da la cifra oficial del INE a 1/1/2025 (València 840.792; RD 1117/2025), por eso `anio_poblacion = 2025`.

## 5. Primer resultado con el modelo

Diferencias en diferencias en pernoctaciones (variación fiesta vs. mes anterior, sede menos control), excluyendo las ediciones con incidencia COVID:

| Fiesta | Ediciones | Variación sede | Variación control | **Impacto atribuible** |
|---|---|---|---|---|
| Fallas | 11 | +21,6 % | +18,1 % | **+3,6 pp** |
| Hogueras | 10 | +3,7 % | −1,5 % | **+5,2 pp** |

Que el control también suba un 18 % en marzo demuestra por qué hace falta una ciudad de control: sin ella se atribuiría a las Fallas todo el crecimiento de temporada.

## 6. Si algún paso falla en Spoon

Copiar el texto rojo de la pestaña *Logging*. Los pasos menos habituales, que conviene revisar primero, son: *Data validator* (T05), *Regex evaluation* (T05), *Join rows* con condición (T03a y T03b), *Calculator* `ADD_MONTHS` / `ADD_DAYS` (T01), *Group by* `MEDIAN` / `CONCAT_STRING` (T09b) y el *Merge join* (T06).

## 7. Por qué hay Python

Todo el ETL está en Pentaho. Python solo sirve para: (1) tener una implementación de referencia con la que comprobar automáticamente las salidas de Pentaho, (2) perfilar los datos antes de diseñar las transformaciones (así se encontraron `5.369.00`, la fecha de 1993 y el hueco de 2026-01). Las versiones definitivas son los `.ktr` de `etl/pentaho/`.

## Fuentes de `incidencias.csv` y de la población

- [BOE · RD 463/2020 (primer estado de alarma)](https://www.boe.es/eli/es/rd/2020/03/14/463) · [BOE · RD 926/2020 (segundo estado de alarma)](https://www.boe.es/eli/es/rd/2020/10/25/926)
- [Valencia News · reapertura del 100 % de Metrovalencia tras la DANA](https://valencianews.es/comarcas/carlos-mazon-anuncia-la-reapertura-del-100-de-metrovalencia-el-proximo-27-de-junio/)
- [Trenvista · huelga de SEMAF en FGV del 13 al 26 de marzo de 2026](https://www.trenvista.net/en/news/flash/semaf-calls-strike-on-fgv-from-13-to-26-march/)
- [El Debate · huelga del SIF en Metrovalencia de junio a octubre de 2026](https://www.eldebate.com/espana/comunidad-valenciana/20260610/huelga-metrovalencia-toma-testigo-educacion-paros-desde-junio-octubre_427273_amp.html)
- [Valencia News · cifra oficial de población de València (840.792)](https://valencianews.es/valencia/valencia-gana-habitantes-crecimiento-demografico-840792/)
