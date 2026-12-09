# Validación de las tripletas

Tripletas: **20549**

## 1. Recuentos

| Recurso | Filas CSV | Recursos RDF | |
|---|--:|--:|:-:|
| Ciudades | 2 | 2 | ✔ |
| Fiestas + ediciones | 26 | 26 | ✔ |
| Incidencias | 6 | 6 | ✔ |
| Observaciones | 3388 | 3388 | ✔ |

## 2. Clases usadas

| clase | recursos |
|---|---|
| schema:Observation | 3388 |
| schema:Festival | 26 |
| schema:Event | 6 |
| schema:GeoCoordinates | 2 |
| schema:City | 2 |
| schema:Country | 1 |

## 3. Propiedades usadas

| propiedad | usos |
|---|---|
| rdf:type | 3425 |
| schema:observationDate | 3388 |
| schema:value | 3388 |
| schema:variableMeasured | 3388 |
| schema:observationAbout | 3388 |
| schema:unitCode | 3388 |
| schema:name | 35 |
| schema:startDate | 27 |
| schema:endDate | 27 |
| schema:location | 26 |
| schema:superEvent | 24 |
| schema:eventStatus | 24 |
| schema:keywords | 6 |
| owl:sameAs | 5 |
| schema:longitude | 2 |
| schema:containedInPlace | 2 |
| schema:geo | 2 |
| schema:latitude | 2 |
| schema:identifier | 2 |

## 4. Ediciones de cada fiesta y su estado

| edicion | inicio | fin | estado |
|---|---|---|---|
| Fallas 2015 | 2015-03-15 | 2015-03-19 | schema:EventScheduled |
| Fallas 2016 | 2016-03-15 | 2016-03-19 | schema:EventScheduled |
| Fallas 2017 | 2017-03-15 | 2017-03-19 | schema:EventScheduled |
| Fallas 2018 | 2018-03-15 | 2018-03-19 | schema:EventScheduled |
| Fallas 2019 | 2019-03-15 | 2019-03-19 | schema:EventScheduled |
| Fallas 2020 | None | None | schema:EventCancelled |
| Fallas 2021 | 2021-09-01 | 2021-09-05 | schema:EventRescheduled |
| Fallas 2022 | 2022-03-15 | 2022-03-19 | schema:EventScheduled |
| Fallas 2023 | 2023-03-15 | 2023-03-19 | schema:EventScheduled |
| Fallas 2024 | 2024-03-15 | 2024-03-19 | schema:EventScheduled |
| Fallas 2025 | 2025-03-15 | 2025-03-19 | schema:EventScheduled |
| Fallas 2026 | 2026-03-15 | 2026-03-19 | schema:EventScheduled |
| Hogueras de San Juan 2015 | 2015-06-20 | 2015-06-24 | schema:EventScheduled |
| Hogueras de San Juan 2016 | 2016-06-20 | 2016-06-24 | schema:EventScheduled |
| Hogueras de San Juan 2017 | 2017-06-20 | 2017-06-24 | schema:EventScheduled |
| Hogueras de San Juan 2018 | 2018-06-20 | 2018-06-24 | schema:EventScheduled |
| Hogueras de San Juan 2019 | 2019-06-20 | 2019-06-24 | schema:EventScheduled |
| Hogueras de San Juan 2020 | None | None | schema:EventCancelled |
| Hogueras de San Juan 2021 | None | None | schema:EventCancelled |
| Hogueras de San Juan 2022 | 2022-06-20 | 2022-06-24 | schema:EventScheduled |
| Hogueras de San Juan 2023 | 2023-06-20 | 2023-06-24 | schema:EventScheduled |
| Hogueras de San Juan 2024 | 2024-06-20 | 2024-06-24 | schema:EventScheduled |
| Hogueras de San Juan 2025 | 2025-06-20 | 2025-06-24 | schema:EventScheduled |
| Hogueras de San Juan 2026 | 2026-06-20 | 2026-06-24 | schema:EventScheduled |

## 5. Ediciones con fechas incoherentes (debe salir vacía)

| edicion |
|---|

## 6. Pernoctaciones en la ciudad sede durante el mes de cada fiesta

| edicion | ciudad | pernoctaciones |
|---|---|---|
| Fallas 2015 | Valencia | 278465.0 |
| Fallas 2016 | Valencia | 329117.0 |
| Fallas 2017 | Valencia | 315025.0 |
| Fallas 2018 | Valencia | 355332.0 |
| Fallas 2019 | Valencia | 354898.0 |
| Fallas 2021 | Valencia | 344114.0 |
| Fallas 2022 | Valencia | 319611.0 |
| Fallas 2023 | Valencia | 377073.0 |
| Fallas 2024 | Valencia | 443372.0 |
| Fallas 2025 | Valencia | 388426.0 |
| Fallas 2026 | Valencia | 450030.0 |
| Hogueras de San Juan 2015 | Alicante | 162633.0 |
| Hogueras de San Juan 2016 | Alicante | 165526.0 |
| Hogueras de San Juan 2017 | Alicante | 181645.0 |
| Hogueras de San Juan 2018 | Alicante | 182730.0 |
| Hogueras de San Juan 2019 | Alicante | 189985.0 |
| Hogueras de San Juan 2022 | Alicante | 168617.0 |
| Hogueras de San Juan 2023 | Alicante | 193179.0 |
| Hogueras de San Juan 2024 | Alicante | 198766.0 |
| Hogueras de San Juan 2025 | Alicante | 210074.0 |
| Hogueras de San Juan 2026 | Alicante | 231808.0 |

**Resultado: todo correcto**
