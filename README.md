# Fallas y Hogueras: impacto de las fiestas en el turismo y la movilidad

Las **Fallas de València** y las **Hogueras de San Juan de Alicante** son las dos grandes fiestas de la
Comunitat Valenciana. Este proyecto mide cuánto aumentan los viajeros, la ocupación hotelera, el tráfico
aéreo y el transporte público en cada ciudad durante su fiesta. Para ello integra datos abiertos oficiales
(INE, Eurostat, Generalitat Valenciana y Wikidata) en un almacén de datos, los transforma a datos enlazados
con schema.org y los visualiza.

Práctica de la asignatura **Adquisición y Preparación de Datos** · Universidad de Alicante · Curso 2026-27.

[![Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/Sama14b/trabajo_datos/HEAD?labpath=visualizaciones%2Fvisualizaciones.ipynb)
Abre el cuaderno de visualizaciones en la nube, sin instalar nada (puede tardar unos minutos en cargar).

---

## Índice

1. [Preguntas](#preguntas)
2. [Cómo se mide el impacto](#cómo-se-mide-el-impacto)
3. [Resultados](#resultados)
4. [Fuentes de datos](#fuentes-de-datos)
5. [Flujo de trabajo](#flujo-de-trabajo)
6. [Almacén de datos](#almacén-de-datos)
7. [Limpieza y carga con Pentaho](#limpieza-y-carga-con-pentaho)
8. [Datos enlazados (RDF)](#datos-enlazados-rdf)
9. [Visualizaciones](#visualizaciones)
10. [Estructura del repositorio](#estructura-del-repositorio)
11. [Cómo reproducirlo](#cómo-reproducirlo)
12. [Limitaciones y valores atípicos](#limitaciones-y-valores-atípicos)
13. [Autoras, licencia y referencias](#autoras)

---

## Preguntas

1. ¿Cuántos pasajeros más llegan a cada aeropuerto en el mes de su fiesta?
2. ¿Cuánto suben los viajeros, las pernoctaciones y el grado de ocupación hotelera durante Fallas y Hogueras?
3. ¿Aumenta el uso del metro y el autobús de València durante las Fallas?
4. ¿Cómo evoluciona la oferta de viviendas turísticas en las dos ciudades?
5. ¿Qué fiesta tiene más impacto si se tiene en cuenta el tamaño de cada ciudad?

## Cómo se mide el impacto

Ninguna fuente publica datos "de Fallas" ni "de Hogueras": todas son series mensuales de todo el año.
Por eso cada ciudad actúa como **grupo de control** de la otra:

| Fiesta | Mes | Ciudad sede | Ciudad de control |
|---|---|---|---|
| Fallas | marzo | València | Alicante |
| Hogueras | junio | Alicante | València |

En cada edición se calcula la variación del mes de la fiesta respecto a su mes de referencia, primero en la
ciudad sede y después en la de control. La diferencia entre las dos es el impacto que se atribuye a la fiesta
(**diferencias en diferencias**).

Comparar solo junio con mayo y julio no serviría en Alicante, porque en julio ya empieza la temporada de
playa. La ciudad de control descuenta ese efecto de temporada. La consulta está en
[`etl/sql/consulta_impacto_did.sql`](etl/sql/consulta_impacto_did.sql).

## Resultados

Impacto en las **pernoctaciones hoteleras**: variación del mes de la fiesta respecto al mes anterior, en la
ciudad sede menos en la de control. Se excluyen las ediciones afectadas por la COVID-19.

| Fiesta | Ediciones | Variación en la sede | Variación en el control | Impacto atribuible |
|---|:-:|:-:|:-:|:-:|
| Fallas | 11 | +21,6 % | +18,1 % | **+3,6 pp** |
| Hogueras | 10 | +3,7 % | −1,5 % | **+5,2 pp** |

La ciudad de control es imprescindible: Alicante también crece un 18 % en marzo sin tener Fallas, por
temporada. Sin restar ese efecto, todo el crecimiento se atribuiría a la fiesta.

## Fuentes de datos

| Bloque | Fuente | Organismo | València | Alicante | Periodo | Granularidad | Licencia |
|---|---|---|:-:|:-:|---|---|---|
| Aeropuerto | [Air passenger transport by reporting airport (`avia_paoa`)](https://ec.europa.eu/eurostat/databrowser/view/avia_paoa/default/table) | Eurostat | Sí (`ES_LEVC`) | Sí (`ES_LEAL`) | 2015-01 a 2026-06 | Mes | CC BY 4.0 |
| Hoteles: viajeros y pernoctaciones | [EOH, tabla 2078](https://www.ine.es/jaxiT3/Tabla.htm?t=2078) | INE | Sí | Sí | 2015M01 a 2026M09 | Mes · residencia | Reutilización libre citando al INE |
| Hoteles: plazas y ocupación | [EOH, tabla 2076](https://www.ine.es/jaxiT3/Tabla.htm?t=2076) | INE | Sí | Sí | 2015M01 a 2026M09 | Mes | Reutilización libre citando al INE |
| Transporte público | [Estadística de Transporte de Viajeros, tabla 20193](https://www.ine.es/jaxiT3/Tabla.htm?t=20193) | INE | Sí (metro y autobús) | No disponible | 2015M01 a 2026M08 | Mes | Reutilización libre citando al INE |
| Viviendas turísticas | [Medición del número de viviendas turísticas (experimental)](https://ine.es/experimental/viv_turistica/exp_viv_turistica_tablas.htm) | INE | Sí | Sí | 2020M08 a 2026M05 | 13 mediciones | Reutilización libre citando al INE |
| Registro de viviendas turísticas | [Registro de viviendas de uso turístico](https://dadesobertes.gva.es/es/dataset/tur-gestur-vt) | Generalitat Valenciana | Sí | Sí | Altas 1993 a 2026 | Vivienda | CC BY 4.0 |
| Ciudades | [Wikidata](https://query.wikidata.org) (`Q8818`, `Q11959`) | Wikidata | Sí | Sí | Fecha de descarga | Ciudad | CC0 |
| Ediciones de las fiestas | `eventos.csv`, elaboración propia | JCF, Federació de Fogueres, Ayto. de Alicante, DOGV | Sí | Sí | 2015 a 2026 | Edición anual | CC BY 4.0 |
| Incidencias | `incidencias.csv`, elaboración propia | BOE, FGV y prensa (ver `etl/README_ETL.md`) | Sí | Sí | 2015 a 2026 | Periodo | CC BY 4.0 |

Todos los ficheros se descargaron el 5 de noviembre de 2026. En
[`datos/raw/registro_datos.csv`](datos/raw/registro_datos.csv) están, para cada fichero, la URL de origen,
la codificación, el separador, el formato de los números, los filtros aplicados al descargarlo, el periodo,
el número de filas, la licencia y los avisos.

**Enriquecimiento con Wikidata.** La consulta [`datos/raw/wikidata/wikidata.rq`](datos/raw/wikidata/wikidata.rq)
obtiene el código INE (`P772`), las coordenadas (`P625`), la población (`P1082`) y la superficie (`P2046`)
de las dos ciudades. Con estos datos se completa `DIM_CIUDAD`, y el código INE sirve para unir Wikidata con
las tablas del INE. Las fiestas también se enlazan con Wikidata: Fallas es `Q1143768` y Hogueras, `Q1236370`.

## Flujo de trabajo

```mermaid
flowchart LR
    A[Fuentes oficiales<br/>INE · Eurostat · GVA · Wikidata] --> B[datos/raw]
    B --> C[Pentaho PDI<br/>T01–T11 + J00]
    C --> D[datos/clean<br/>CSV limpios]
    C --> E[(MySQL<br/>db_eventos)]
    D --> F[Python + rdflib<br/>schema.org]
    F --> G[rdf/*.ttl<br/>enlazado con Wikidata]
    D --> H[Visualizaciones]
```

## Almacén de datos

Es una **constelación de hechos**: tres tablas de hechos comparten las dimensiones de tiempo, ciudad, evento e
incidencia. Cada fila de hechos es un mes en una ciudad. `id_evento` e `id_incidencia` señalan si ese mes
hubo fiesta o alguna incidencia, y son nulos si no la hubo.

| Tabla de hechos | Medidas | Dimensiones propias |
|---|---|---|
| `HECHO_DEMANDA_HOTELERA` | viajeros, pernoctaciones, estancia media | `DIM_PROCEDENCIA` (residentes en España o en el extranjero) |
| `HECHO_OFERTA_ALOJAMIENTO` | establecimientos, plazas, grado de ocupación, altas en el registro | `DIM_TIPO_ALOJAMIENTO` |
| `HECHO_MOVILIDAD` | viajeros | `DIM_MEDIO_TRANSPORTE` (avión, metro, autobús) |

Dimensiones comunes: `DIM_TIEMPO` (año, trimestre, mes, temporada), `DIM_CIUDAD` (código INE, coordenadas,
población, superficie, QID de Wikidata), `DIM_EVENTO` (edición, fechas, duración, si se celebró, QID de
Wikidata) y `DIM_INCIDENCIA`.

**Modelo conceptual**

![Modelo conceptual del almacén](almacen/mapa_conceptual.png)

**Modelo lógico**

![Modelo lógico del almacén](almacen/mapa_logico.png)

Los diagramas editables (`.drawio`) están en [`almacen/`](almacen/). El diseño físico es el script de
creación en MySQL [`etl/sql/diseno_fisico.sql`](etl/sql/diseno_fisico.sql).

## Limpieza y carga con Pentaho

Hay 11 transformaciones y un job (`J00_etl_completo.kjb`) que las ejecuta en orden en Pentaho Data Integration. Con ellas se
cubren todas las tareas obligatorias del apartado:

- **Corregir errores**: formatos numéricos del INE (miles con punto, decimales con coma), codificaciones
  (UTF-8 con BOM, ISO-8859-1) y nombres de municipio distintos en cada fuente.
- **Valores ausentes**: datos marcados con `.` en el INE, meses sin publicar en Eurostat y ediciones suspendidas.
- **Redundancia**: filtrado por los códigos INE `46250` (València) y `03014` (Alicante) y eliminación de duplicados.
- **Nuevas características**: temporada, estancia media, duración de cada edición, marcas de mes de fiesta y
  de incidencia.
- **Enriquecimiento**: datos de las ciudades obtenidos de Wikidata.
- **Valores atípicos**: detección y tratamiento, con las incidencias conocidas como explicación.
- **Validación**: rangos del grado de ocupación, huecos en las series e integridad referencial antes de cargar.

Para comprobar que Pentaho funciona bien, la misma limpieza está hecha también en Python
(`etl/python/etl_referencia.py`). El script `comparar_con_pentaho.py` compara las dos salidas fichero a
fichero y los 17 ficheros coinciden.

Detalle de cada transformación, de las decisiones y de qué paso cumple cada requisito del enunciado en
[`etl/README_ETL.md`](etl/README_ETL.md).

## Datos enlazados (RDF)

Los datos limpios se transforman a tripletas con [schema.org](https://schema.org) usando Python y `rdflib`:

| Recurso | Clase | Enlace externo |
|---|---|---|
| Fiesta y cada una de sus ediciones | `schema:Festival` (con `superEvent`, `startDate`, `endDate` y `eventStatus`: celebrada, suspendida o trasladada) | `owl:sameAs` → Wikidata |
| Ciudad | `schema:City` (con `geo` y el código INE como `identifier`) | `owl:sameAs` → Wikidata |
| Incidencia | `schema:Event` | — |
| Valor mensual | `schema:Observation` (con unidades UN/CEFACT) | — |

```bash
python rdf/generar_rdf.py    # tripletas en rdf/salida/fiestas.ttl
python rdf/validar_rdf.py    # recuentos, clases y propiedades usadas y consultas SPARQL
```

Diseño y comprobaciones en [`rdf/README.md`](rdf/README.md).

## Visualizaciones

El cuaderno [`visualizaciones/visualizaciones.ipynb`](visualizaciones/visualizaciones.ipynb) reutiliza los datos
limpios del apartado 4 para responder a las preguntas. Cada gráfico se guarda en HTML interactivo y en PNG.

| | Visualización | Datos | Preguntas |
|---|---|---|---|
| V1 | [Impacto de cada edición: ciudad sede frente a ciudad de control](visualizaciones/v1_impacto_por_edicion.png) | `datos/clean` | 2 y 5 |
| V2 | [Evolución mensual 2015–2026 con las fiestas y las incidencias](visualizaciones/v2_evolucion_mensual.png) | `datos/clean` | 1, 2, 3 y 4 |

![Impacto de cada edición](visualizaciones/v1_impacto_por_edicion.png)

```bash
pip install -r requirements.txt
jupyter notebook visualizaciones/visualizaciones.ipynb
```

## Estructura del repositorio

```
├── datos/
│   ├── raw/                 Datos originales, tal como se descargaron (no se modifican)
│   │   └── registro_datos.csv   Inventario de fuentes (URL, fecha, formato, licencia)
│   ├── clean/               Datos limpios que genera Pentaho (T01–T09)
│   │   ├── errores/             Filas rechazadas durante la limpieza
│   │   └── validacion/          Informes de calidad (T09)
│   └── clean_python/        Los mismos datos limpios hechos con Python, para comparar
├── almacen/                 Apartado 3: diagramas conceptual y lógico (.drawio y .png)
├── etl/                     Apartado 4
│   ├── pentaho/                 Transformaciones T01–T11 y job J00
│   ├── python/                  ETL de referencia y script de comparación
│   ├── sql/                     Diseño físico, vaciado de tablas y consulta de impacto
│   └── README_ETL.md            Explicación detallada del ETL
├── rdf/                     Apartado 5: scripts de generación y validación
│   └── salida/                  fiestas.ttl e informe de validación
├── visualizaciones/         Apartado 6: cuaderno y gráficos (HTML y PNG)
├── LICENSE
├── requirements.txt         Librerías de Python
└── README.md
```

## Cómo reproducirlo

**Requisitos:** Pentaho Data Integration 9 o posterior, MySQL 8, MySQL Connector/J y Python 3.10 o posterior.

1. Clonar el repositorio.
2. Crear la base de datos ejecutando `etl/sql/diseno_fisico.sql` (por ejemplo, desde MySQL Workbench).
3. Copiar `mysql-connector-j-*.jar` en `data-integration/lib` y reiniciar Spoon.
4. Abrir `etl/pentaho/J00_etl_completo.kjb` en Spoon y ejecutarlo con los parámetros `DB_PASS` (contraseña
   de MySQL) y `CARGAR_DW = S`. Con `CARGAR_DW = N` solo genera los CSV de `datos/clean` sin tocar la base de datos.
5. Comprobar la carga con `etl/sql/consulta_impacto_did.sql`: debe dar +3,6 pp en Fallas y +5,2 pp en Hogueras.
6. Opcional: comprobar que Pentaho y Python dan lo mismo.
   ```bash
   pip install -r requirements.txt
   python etl/python/etl_referencia.py
   python etl/python/comparar_con_pentaho.py
   ```

Los datos originales ya están en `datos/raw/`. Si se quieren volver a descargar, las URL y los filtros de
cada fichero están en `registro_datos.csv`.

## Limitaciones y valores atípicos

- **COVID-19**: las Fallas de 2020 y las Hogueras de 2020 y 2021 se suspendieron. Las Fallas de 2021 se
  celebraron del 1 al 5 de septiembre, así que en marzo de 2021 no hubo fiesta. En el INE no hay datos
  hoteleros de mayo y junio de 2020.
- **Meses atípicos**: se detectan 71 y 57 coinciden con una incidencia conocida. Los 14 restantes son el
  verano de 2020 y junio–julio de 2021, con restricciones por la COVID-19 sin estado de alarma. Los atípicos
  no se borran, porque son datos reales: se marcan y se cruzan con las incidencias.
- **Transporte público de Alicante**: el INE no publica datos del TRAM d'Alacant ni del autobús urbano de
  Alicante en una tabla comparable. Por eso la movilidad de las dos ciudades solo se compara con el
  aeropuerto, y el metro y el autobús se analizan solo en València.
- **Viviendas turísticas**: la estadística del INE no es mensual (13 mediciones), por lo que no sirve para
  medir el efecto de un mes concreto. En el registro de la GVA aparecen 109 altas con fecha del 16/11/1993,
  que probablemente es una fecha por defecto: se marcan como dudosas.
- **Incidencias que alteran las series**: la DANA de octubre de 2024 afectó a Metrovalencia y en marzo de
  2026 hubo huelga en el metro.
- **Eurostat**: falta enero de 2026 y, en la fecha de descarga, el último mes publicado era junio de 2026.
- Los datos de población y superficie de Wikidata son los vigentes en la fecha de descarga.

## Autoras

- Sama Al Adib
- Carla Carreras Villarejo
- Alba García Calvete
- Jordi Cantó Cartagena

## Licencia

- **Código** (transformaciones, SQL y scripts): MIT. Ver [`LICENSE`](LICENSE).
- **Datos de elaboración propia** (`eventos.csv`, `incidencias.csv`, datos procesados y RDF): CC BY 4.0.
- **Datos de terceros**: conservan la licencia de su fuente original, indicada en la tabla de fuentes.

## Referencias

- Eurostat. *Air passenger transport by reporting airport (avia_paoa)*. https://ec.europa.eu/eurostat/databrowser/view/avia_paoa/default/table
- INE. *Encuesta de Ocupación Hotelera: puntos turísticos* (tablas 2076 y 2078). https://www.ine.es/jaxiT3/Tabla.htm?t=2078
- INE. *Estadística de Transporte de Viajeros* (tabla 20193). https://www.ine.es/jaxiT3/Tabla.htm?t=20193
- INE. *Medición del número de viviendas turísticas en España y su capacidad*. https://ine.es/experimental/viv_turistica/exp_viv_turistica_tablas.htm
- Generalitat Valenciana. *Registro de viviendas de uso turístico*. https://dadesobertes.gva.es/es/dataset/tur-gestur-vt
- Wikidata. *Query Service*. https://query.wikidata.org
- Junta Central Fallera. https://www.fallas.com
- Federació de les Fogueres de Sant Joan. https://hogueras.com
- schema.org. https://schema.org
- Candela, G., Rosiński, C. y Margraf, A. (2025). *A reproducible framework to publish and reuse Collections as data: the case of the European Literary Bibliography*. Transformations: A DARIAH Journal. https://transformations.episciences.org/en/articles/14729
- Candela, G., Escobar, P., Carrasco, R. y Marco-Such, M. (2018). *Migration of a library catalogue into RDA linked open data*. Semantic Web, 9(4), 481-491. http://hdl.handle.net/10045/65427
