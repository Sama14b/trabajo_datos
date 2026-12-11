# Fallas y Hogueras: impacto de las fiestas en el turismo y la movilidad

Las **Fallas de Valencia** y las **Hogueras de San Juan de Alicante** son las dos grandes fiestas de la
Comunitat Valenciana. Este proyecto mide cuánto aumentan los viajeros, la ocupación hotelera, el tráfico
aéreo y el transporte público en cada ciudad durante su fiesta. 

Para ello integra datos abiertos oficiales
(INE, Eurostat, Generalitat Valenciana y Wikidata) en un almacén de datos, los transforma a datos enlazados
con schema.org y los visualiza.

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

Ninguna fuente publica datos "de Fallas" ni "de Hogueras", sino los datos de cada año separados por meses.
Por eso cada ciudad actúa como **grupo de control** de la otra:

| Fiesta | Mes | Sede | Control |
|---|---|---|---|
| Fallas | marzo | Valencia | Alicante |
| Hogueras | junio | Alicante | Valencia |

Calculamos la variación del mes de la fiesta respecto a su mes de referencia, primero en la
ciudad sede y después en la de control. La diferencia entre las dos es el impacto de la fiesta.

Comparar solo junio con mayo y julio no serviría en Alicante, porque en julio ya empieza la temporada de
playa. La ciudad de control descuenta ese efecto de temporada.

## Resultados

Impacto en el **sector hotelero**: variación del mes de la fiesta respecto al mes anterior, en la
ciudad sede menos en la de control. Hemos excluido las ediciones afectadas por eñ COVID ya que no reflejaban realmente el impacto habitual.

| Fiesta | Ediciones | Variación en la sede | Variación en el control | Impacto |
|---|:-:|:-:|:-:|:-:|
| Fallas | 11 | +21,6 % | +18,1 % | **+3,6 pp** |
| Hogueras | 10 | +3,7 % | −1,5 % | **+5,2 pp** |

La ciudad de control es muy importante, ya que Alicante también crece un 18 % en marzo sin tener Fallas, por
temporada. Sin restar eso, todo el crecimiento se atribuiría a la fiesta y no sería un resultado que refleje su impacto real.

## Fuentes de datos

| Bloque | Fuente | Organismo | València | Alicante | Periodo | Granularidad | Licencia |
|---|---|---|:-:|:-:|---|---|---|
| Aeropuerto | [Air passenger transport by reporting airport (`avia_paoa`)](https://ec.europa.eu/eurostat/databrowser/view/avia_paoa/default/table) | Eurostat | Sí | Sí | 2015-01 a 2026-06 | Mes | CC BY 4.0 |
| Hoteles: viajeros y pernoctaciones | [EOH, tabla 2078](https://www.ine.es/jaxiT3/Tabla.htm?t=2078) | INE | Sí | Sí | 2015M01 a 2026M09 | Mes · residencia | Reutilización libre citando al INE |
| Hoteles: plazas y ocupación | [EOH, tabla 2076](https://www.ine.es/jaxiT3/Tabla.htm?t=2076) | INE | Sí | Sí | 2015M01 a 2026M09 | Mes | Reutilización libre citando al INE |
| Transporte público | [Estadística de Transporte de Viajeros, tabla 20193](https://www.ine.es/jaxiT3/Tabla.htm?t=20193) | INE | Sí | No disponible | 2015M01 a 2026M08 | Mes | Reutilización libre citando al INE |
| Viviendas turísticas | [Medición del número de viviendas turísticas (experimental)](https://ine.es/experimental/viv_turistica/exp_viv_turistica_tablas.htm) | INE | Sí | Sí | 2020M08 a 2026M05 | 13 mediciones | Reutilización libre citando al INE |
| Registro de viviendas turísticas | [Registro de viviendas de uso turístico](https://dadesobertes.gva.es/es/dataset/tur-gestur-vt) | Generalitat Valenciana | Sí | Sí | Altas 1993 a 2026 | Vivienda | CC BY 4.0 |
| Ciudades | [Wikidata](https://query.wikidata.org) (`Q8818`, `Q11959`) | Wikidata | Sí | Sí | Fecha de descarga | Ciudad | CC0 |
| Ediciones de las fiestas | `eventos.csv`, elaboración propia | JCF, Federació de Fogueres, Ayto. de Alicante, DOGV | Sí | Sí | 2015 a 2026 | Edición anual | CC BY 4.0 |
| Incidencias | `incidencias.csv`, elaboración propia | BOE, FGV y prensa (ver `etl/README_ETL.md`) | Sí | Sí | 2015 a 2026 | Periodo | CC BY 4.0 |

En datos/raw/registro_datos.csv están la URL,
la codificación, el separador, el formato de los números, los filtros, el periodo,
el número de filas, la licencia y los avisos de cada fichero.

**Enriquecimiento con Wikidata.** En datos/raw/wikidata/wikidata.rq
obtenemos los datos que hemos utilizado para completar `DIM_CIUDAD`, y el código INE nos sirve para unir Wikidata con
las tablas del INE..

## Flujo de trabajo

El trabajo sigue cinco pasos:

* Descarga. Los datos originales del INE, Eurostat, la Generalitat Valenciana y Wikidata se guardan sin modificar en datos/raw/.
* Limpieza con Pentaho. El job J00_etl_completo.kjb ejecuta en orden las 13 transformaciones (T01–T09b). Limpian, integran y validan los datos y guardan el resultado en datos/clean/.
* Carga en el almacén. Las transformaciones T10 y T11 cargan las 7 dimensiones y los 3 hechos en la base de datos MySQL db_eventos.
* Datos enlazados. Un script de Python con rdflib transforma los datos limpios en tripletas schema.org, enlazadas con Wikidata (rdf/salida/fiestas.ttl).
* Visualizaciones. El cuaderno visualizaciones/visualizaciones.ipynb usa los datos limpios para responder a las preguntas del proyecto.

## Almacén de datos

Hemos definido 3 tablas de hechos que comparten las dimensiones de tiempo, ciudad, evento e
incidencia. Cada fila de hechos es un mes en una ciudad. `id_evento` e `id_incidencia` señalan si ese mes
hubo fiesta o alguna incidencia.

| Tabla de hechos | Medidas | Dimensiones propias |
|---|---|---|
| `HECHO_DEMANDA_HOTELERA` | viajeros, pernoctaciones, estancia media | `DIM_PROCEDENCIA` |
| `HECHO_OFERTA_ALOJAMIENTO` | establecimientos, plazas, grado de ocupación, altas en el registro | `DIM_TIPO_ALOJAMIENTO` |
| `HECHO_MOVILIDAD` | viajeros | `DIM_MEDIO_TRANSPORTE` |

Dimensiones comunes: `DIM_TIEMPO` (año, trimestre, mes, temporada), `DIM_CIUDAD` (código INE, coordenadas,
población, superficie, QID de Wikidata), `DIM_EVENTO` (edición, fechas, duración, si se celebró, QID de
Wikidata) y `DIM_INCIDENCIA`.

**Modelo conceptual**

![Modelo conceptual del almacén](almacen/mapa_conceptual.png)

**Modelo lógico**

![Modelo lógico del almacén](almacen/mapa_logico.png)

Los diagramas están en almacen/. El diseño físico se encuentra en etl/sql/diseno_fisico.sql).

## Limpieza y carga con Pentaho

Hay 13 transformaciones (T01–T11; la T03 y la T09 están divididas en dos: T03a/T03b y T09a/T09b) y un job (`J00_etl_completo.kjb`) que las ejecuta en orden en Pentaho Data Integration. Con ellas hemos cubierto las siguientes tareas:

- **Corregir errores**: formatos numéricos del INE (miles con punto, decimales con coma), codificaciones
  (UTF-8 con BOM, ISO-8859-1) y nombres de municipio distintos en cada fuente.
- **Valores ausentes**: datos marcados con `.` en el INE, meses sin publicar en Eurostat y ediciones suspendidas.
- **Redundancia**: filtrado por los códigos INE `46250` (València) y `03014` (Alicante) y eliminación de duplicados.
- **Nuevas características**: temporada, estancia media, duración de cada edición, marcas de mes de fiesta y
  de incidencia.
- **Enriquecimiento**: datos de las ciudades obtenidos de Wikidata.
- **Valores atípicos**: detección y tratamiento, con las incidencias conocidas como explicación.
- **Validación**: grado de ocupación calculado frente al del INE, fechas coherentes, pernoctaciones ≥ viajeros,
  reglas del registro de viviendas (*Data validator*) y claves foráneas del almacén al cargar en MySQL.

Para comprobar que Pentaho funciona bien, hemos realizado la misma limpieza también el Python (`etl/python/etl_referencia.py`). En el archivo `comparar_con_pentaho.py` vemos una comparación de las dos salidas y que los 16 ficheros coinciden.

Para entender más en detalle cada transformación, hemos hecho un readme a parte:
[`etl/README_ETL.md`].

## Datos enlazados (RDF)

Los datos limpios se transforman a tripletas con [schema.org](https://schema.org) usando Python y `rdflib`:

| Recurso | Clase | Enriquecimiento |
|---|---|---|
| Fiesta | `schema:Festival` (con `superEvent`, `startDate`, `endDate` y `eventStatus`: celebrada, suspendida o trasladada) | `owl:sameAs` → Wikidata |
| Ciudad | `schema:City` (con `geo` y el código INE como `identifier`) | `owl:sameAs` → Wikidata |
| Incidencia | `schema:Event` | — |
| Valor mensual | `schema:Observation` | — |


Para este apartado hemos hecho otro readme que se encuentra en [`rdf/README.md`](rdf/README.md).

## Visualizaciones

En el cuaderno [`visualizaciones/visualizaciones.ipynb`](visualizaciones/visualizaciones.ipynb) se pueden ver los gráficos que hemos generado. Hemos subido tanto los PNG como el notebook completo de su creación. Este se puede abrir utilizando el siguiente comando:

```bash
pip install -r requirements.txt
jupyter notebook visualizaciones/visualizaciones.ipynb
```


## Indicaciones de uso

**Requisitos** Pentaho Data Integration 9 o posterior, MySQL 8, MySQL Connector/J y Python 3.10 o posterior.

1. Clonar repositorio.
2. Crear la base de datos ejecutando `etl/sql/diseno_fisico.sql` desde MySQL Workbench.
3. Copiar `mysql-connector-j-*.jar` en `data-integration/lib` y reiniciar Spoon.
4. Abrir `etl/pentaho/J00_etl_completo.kjb` en Spoon y ejecutarlo indicando la contraseña de MySQL en el parámetro
   `DB_PASS`. Genera los CSV de `datos/clean/` y carga la base de datos. Con `CARGAR_DW = N` solo genera los CSV.


Los datos originales están en `datos/raw/`.

## Limitaciones y valores atípicos

- **COVID-19**: las Fallas de 2020 y las Hogueras de 2020 y 2021 se suspendieron. Además, las Fallas de 2021 se
  celebraron del 1 al 5 de septiembre.
- **Meses atípicos**: no se borran, porque son datos reales, así que se marcan y se cruzan con las incidencias.
- **Transporte público de Alicante**: no hemos encontrado datos del tram ni del bus urbano de Alicante. Por eso la movilidad de las dos ciudades solo la comparamos con el
  aeropuerto, y el metro, y el autobús lo hemos analizado solo en Valencia.
- **Viviendas turísticas**: la estadística del INE no es mensual por lo que no hemos podido medir meses concretos.
- **Incidencias que alteran las series**: la DANA de 2024 afectó a Metrovalencia y en marzo de
  2026 hubo huelga en el metro.
- **Eurostat**: falta enero de 2026 y, en la fecha de descarga, el último mes publicado era junio de 2026.

## Alumnos

- Sama Al Adib
- Carla Carreras Villarejo
- Alba García Calvete
- Jordi Cantó Cartagena

## Licencia

- **Código** (transformaciones, SQL y scripts): MIT. Se pueden ver en LICENSE.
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
