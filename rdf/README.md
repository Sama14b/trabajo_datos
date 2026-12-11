# Apartado 5 · Datos enlazados con schema.org

```bash
python rdf/generar_rdf.py    # datos/clean  ->  rdf/salida/fiestas.ttl
python rdf/validar_rdf.py    # comprobaciones ->  rdf/salida/informe_validacion.md
```

Los scripts leen los CSV de datos/clean, que ya están en el repositorio (los genera el job J00).

## Análisis de los datos

Se transforman las dimensiones de ciudades, fiestas e incidencias y las tres tablas de hechos. El registro
de viviendas turísticas vivienda a vivienda no se transforma: el análisis solo usa su agregado mensual,
que ya está en `hecho_oferta_alojamiento.csv`.

## Clases y propiedades

| CSV | Clase schema.org | Propiedades |
|---|---|---|
| `dim_ciudad.csv` | `City` | `name`, `identifier` (código INE), `geo` → `GeoCoordinates` (`latitude`, `longitude`), `containedInPlace` → `Country` |
| `dim_evento.csv` | `Festival` (la fiesta) | `name`, `location` |
| `dim_evento.csv` | `Festival` (cada edición) | `name`, `superEvent` (la fiesta), `location`, `startDate`, `endDate`, `eventStatus` |
| `dim_incidencia.csv` | `Event` | `name`, `keywords` (tipo), `startDate`, `endDate` |
| `hecho_*.csv` | `Observation` (una por valor) | `variableMeasured` (p. ej. `pernoctaciones_extranjeros`), `observationAbout` (ciudad), `observationDate` (primer día del mes), `value`, `unitCode` |

`Festival` es una subclase de `Event` más precisa. `Observation` es la clase de schema.org para datos
estadísticos y hereda de `QuantitativeValue`, por eso admite `value` y `unitCode`. Si un valor falta en
el CSV, no se crea su observación.

## Enriquecimiento y vocabularios controlados

- **Wikidata**: ciudades, fiestas y España se enlazan con `owl:sameAs` (València `Q8818`, Alicante
  `Q11959`, Fallas `Q1143768`, Hogueras `Q1236370`, España `Q29`). Coordenadas, población y superficie ya
  vienen de Wikidata desde el apartado 4.
- **Estado de cada edición** con la enumeración de schema.org: `EventScheduled` (celebrada),
  `EventCancelled` (suspendida: 2020 y Hogueras 2021) y `EventRescheduled` (trasladada: Fallas 2021).
- **Unidades** con los códigos UN/CEFACT que recomienda schema.org: `IE` personas, `C62` unidades,
  `P1` porcentaje y `DAY` días.
- **Fechas** en formato ISO 8601 (`xsd:date`).

## Comprobación

`validar_rdf.py` genera `salida/informe_validacion.md` con:

1. Recuentos: ciudades, fiestas, ediciones, incidencias y observaciones del RDF frente a las filas (o
   valores no nulos) de los CSV.
2. Clases y propiedades usadas, con su número de usos.
3. Consultas SPARQL: ediciones y su estado, ediciones con fechas incoherentes (debe salir vacía) y
   pernoctaciones de la ciudad sede en el mes de cada fiesta.
