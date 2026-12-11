# ETL con Pentaho

Limpieza de los datos originales (`datos/raw/`) y carga en el almacén MySQL `db_eventos`. Pentaho genera los
CSV limpios en `datos/clean/` y después carga las 7 dimensiones y los 3 hechos en MySQL.

## Contenido de la carpeta

- `pentaho/`: las 13 transformaciones y el job `J00_etl_completo.kjb`.
- `sql/`: `diseno_fisico.sql` (crea las tablas, una sola vez), `vaciar_tablas_mysql.sql` (lo ejecuta el job
  antes de cargar) y `consulta_impacto_did.sql` (calcula el impacto de cada fiesta).
- `python/`: la misma limpieza hecha en Python, para comprobar el resultado de Pentaho.

## Transformaciones

1. **T01** · `dim_tiempo`: genera los 144 meses de 2015 a 2026, con trimestre y temporada turística.
2. **T02** · `dim_ciudad`: València y Alicante, enriquecidas con Wikidata (coordenadas, población, superficie).
3. **T03a** · `dim_evento`: ediciones de Fallas y Hogueras, y los meses que se comparan en cada una.
4. **T03b** · `dim_incidencia`: COVID, DANA y huelgas, y los meses y ciudades a los que afectan.
5. **T04** · `hecho_demanda_hotelera`: viajeros y pernoctaciones del INE.
6. **T05** · limpieza del registro de viviendas turísticas de la Generalitat Valenciana.
7. **T06** · altas de viviendas turísticas por mes.
8. **T07** · `hecho_oferta_alojamiento`: hoteles (INE) y viviendas turísticas (INE y Generalitat).
9. **T08** · `hecho_movilidad`: aeropuertos (Eurostat), metro y autobús de València (INE).
10. **T09a** · validación del grado de ocupación hotelera.
11. **T09b** · detección de meses atípicos.
12. **T10** · carga de las dimensiones en MySQL.
13. **T11** · carga de los hechos en MySQL.

## Job J00

El job sigue el esquema del tema 7 (inicio → parámetros → transformaciones → fin): comprueba que existen los
ficheros de entrada, descarga los datos de Wikidata, ejecuta T01–T09b y, si `CARGAR_DW = S`, vacía las tablas
y ejecuta T10 y T11. Si algún paso falla, lo registra en el log y detiene el proceso.

Parámetros: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASS` (conexión a MySQL), `DIR_RAW`, `DIR_CLEAN`
(carpetas de datos) y `CARGAR_DW` (`S` carga MySQL; `N` solo genera los CSV).

## Tareas del enunciado

- **Conectar con fuentes:** ficheros CSV, servicio web (Wikidata) y base de datos (MySQL).
- **Fusionar fuentes:** INE con Wikidata por código INE; hoteles del INE con viviendas del INE y de la
  Generalitat; Eurostat con INE.
- **Corregir errores:** formatos numéricos del INE (`19.522`, `71,92`), superficies mal escritas (`5.369.00`),
  codificación ISO-8859-1 y tipos de vía (C/CALLE → CL).
- **Valores que faltan:** los `.` del INE pasan a NULL; habitaciones y dormitorios se calculan desde las plazas;
  las fiestas no celebradas usan su mes habitual.
- **Redundancia:** se eliminan columnas constantes y duplicados.
- **Nuevas características:** splitting (fechas, coordenadas, direcciones), codificación de categorías, binning
  (temporada turística, rangos de plazas y superficie) y variables nuevas (estancia media, duración, densidad).
- **Enriquecer:** datos de las ciudades desde Wikidata.
- **Valores atípicos:** se detectan 71 meses atípicos y 57 coinciden con una incidencia conocida. No se borran,
  porque son datos reales. También se marcan las 109 altas de viviendas con fecha por defecto (16/11/1993).
- **Validar:** grado de ocupación calculado frente al publicado por el INE (diferencia mediana de 0,79 pp),
  fechas coherentes, pernoctaciones ≥ viajeros, reglas del registro de viviendas (*Data validator*) y claves
  foráneas al cargar en MySQL.

## Resultado

Dimensiones: 144 meses, 2 ciudades, 24 ediciones, 6 incidencias, 2 procedencias, 2 tipos de alojamiento y
3 medios de transporte. Hechos: 564 filas de demanda hotelera, 566 de oferta de alojamiento y 554 de movilidad.

Para comprobar Pentaho, `python etl/python/comparar_con_pentaho.py` compara su salida con la de Python: los
16 ficheros coinciden.

## Fuentes de las incidencias

- [BOE · RD 463/2020 (primer estado de alarma)](https://www.boe.es/eli/es/rd/2020/03/14/463) y [RD 926/2020 (segundo estado de alarma)](https://www.boe.es/eli/es/rd/2020/10/25/926)
- [Valencia News · reapertura de Metrovalencia tras la DANA](https://valencianews.es/comarcas/carlos-mazon-anuncia-la-reapertura-del-100-de-metrovalencia-el-proximo-27-de-junio/)
- [Trenvista · huelga en FGV del 13 al 26 de marzo de 2026](https://www.trenvista.net/en/news/flash/semaf-calls-strike-on-fgv-from-13-to-26-march/)
- [El Debate · huelga en Metrovalencia de junio a octubre de 2026](https://www.eldebate.com/espana/comunidad-valenciana/20260610/huelga-metrovalencia-toma-testigo-educacion-paros-desde-junio-octubre_427273_amp.html)
