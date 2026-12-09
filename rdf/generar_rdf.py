"""
Apartado 5. Transforma los CSV limpios de Pentaho (datos/clean) a tripletas RDF con schema.org.

    python rdf/generar_rdf.py      ->  rdf/salida/fiestas.ttl
"""

import csv
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, XSD

RAIZ = Path(__file__).resolve().parent.parent
CLEAN = RAIZ / "datos" / "clean"
SALIDA = RAIZ / "rdf" / "salida"

SDO = Namespace("https://schema.org/")
WD = Namespace("http://www.wikidata.org/entity/")
EX = Namespace("https://sama14b.github.io/trabajo_datos/id/")


def leer(nombre):
    with open(CLEAN / nombre, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def hay(valor):
    return valor not in (None, "", ".")


g = Graph()
g.bind("schema", SDO)
g.bind("wd", WD)
g.bind("owl", OWL)
g.bind("ex", EX)

# --- País ---------------------------------------------------------------------------------------
espana = EX["pais/ES"]
g.add((espana, RDF.type, SDO.Country))
g.add((espana, SDO.name, Literal("España", lang="es")))
g.add((espana, OWL.sameAs, WD.Q29))

# --- Ciudades -----------------------------------------------------------------------------------
ciudades = {}
for r in leer("dim_ciudad.csv"):
    ine = r["codigo_ine"].zfill(5)
    c = EX[f"ciudad/{ine}"]
    ciudades[ine] = c
    g.add((c, RDF.type, SDO.City))
    g.add((c, SDO.name, Literal(r["nombre_ciudad"], lang="es")))
    g.add((c, SDO.identifier, Literal(ine)))                      # código INE
    g.add((c, SDO.containedInPlace, espana))
    g.add((c, OWL.sameAs, WD[r["wikidata_id"]]))                  # enlace a Wikidata

    geo = EX[f"ciudad/{ine}/geo"]
    g.add((c, SDO.geo, geo))
    g.add((geo, RDF.type, SDO.GeoCoordinates))
    g.add((geo, SDO.latitude, Literal(r["latitud"], datatype=XSD.decimal)))
    g.add((geo, SDO.longitude, Literal(r["longitud"], datatype=XSD.decimal)))

# --- Fiestas y ediciones ------------------------------------------------------------------------
ESTADO = {"N": SDO.EventCancelled, "S": SDO.EventScheduled}

for r in leer("dim_evento.csv"):
    slug = r["nombre_evento"].lower().replace(" ", "-")
    sede = ciudades[r["codigo_ine_sede"].zfill(5)]

    fiesta = EX[f"fiesta/{slug}"]                                  # la fiesta (se repite, no importa)
    g.add((fiesta, RDF.type, SDO.Festival))
    g.add((fiesta, SDO.name, Literal(r["nombre_evento"], lang="es")))
    g.add((fiesta, SDO.location, sede))
    g.add((fiesta, OWL.sameAs, WD[r["wikidata_id"]]))

    ed = EX[f"fiesta/{slug}/{r['anio']}"]                          # cada edición anual
    g.add((ed, RDF.type, SDO.Festival))
    g.add((ed, SDO.name, Literal(f"{r['nombre_evento']} {r['anio']}", lang="es")))
    g.add((ed, SDO.superEvent, fiesta))
    g.add((ed, SDO.location, sede))
    estado = SDO.EventRescheduled if r["traslado_fecha"] == "S" else ESTADO[r["celebrado"]]
    g.add((ed, SDO.eventStatus, estado))
    if hay(r["fecha_inicio"]):
        g.add((ed, SDO.startDate, Literal(r["fecha_inicio"], datatype=XSD.date)))
        g.add((ed, SDO.endDate, Literal(r["fecha_fin"], datatype=XSD.date)))

# --- Incidencias --------------------------------------------------------------------------------
for r in leer("dim_incidencia.csv"):
    inc = EX[f"incidencia/{r['id_incidencia']}"]
    g.add((inc, RDF.type, SDO.Event))
    g.add((inc, SDO.name, Literal(r["descripcion"], lang="es")))
    g.add((inc, SDO.keywords, Literal(r["tipo"], lang="es")))
    g.add((inc, SDO.startDate, Literal(r["fecha_inicio"], datatype=XSD.date)))
    g.add((inc, SDO.endDate, Literal(r["fecha_fin"], datatype=XSD.date)))

# --- Observaciones mensuales --------------------------------------------------------------------
# Una schema:Observation por cada valor: (fichero, columna de categoría, {columna: unidad UN/CEFACT})
categorias = {
    "id_procedencia": {r["id_procedencia"]: r["procedencia"] for r in leer("dim_procedencia.csv")},
    "id_tipo_alojamiento": {r["id_tipo_alojamiento"]: r["tipo_alojamiento"] for r in leer("dim_tipo_alojamiento.csv")},
    "id_medio_transporte": {r["id_medio_transporte"]: r["medio_transporte"] for r in leer("dim_medio_transporte.csv")},
}
HECHOS = [
    ("hecho_demanda_hotelera.csv", "id_procedencia",
     {"viajeros": "IE", "pernoctaciones": "C62", "estancia_media": "DAY"}),
    ("hecho_oferta_alojamiento.csv", "id_tipo_alojamiento",
     {"establecimientos": "C62", "plazas": "C62", "grado_ocupacion": "P1", "altas_registro": "C62"}),
    ("hecho_movilidad.csv", "id_medio_transporte", {"pasajeros": "IE"}),
]

for fichero, col_cat, medidas in HECHOS:
    for r in leer(fichero):
        ine, mes = r["codigo_ine"].zfill(5), r["id_tiempo"]        # id_tiempo = AAAAMM
        categoria = categorias[col_cat][r[col_cat]]
        for medida, unidad in medidas.items():
            if not hay(r[medida]):
                continue                                         # valor ausente: no se crea
            variable = f"{medida}_{categoria}"                   # p. ej. pernoctaciones_extranjeros
            o = EX[f"observacion/{variable}/{ine}/{mes}"]
            g.add((o, RDF.type, SDO.Observation))
            g.add((o, SDO.variableMeasured, Literal(variable)))
            g.add((o, SDO.observationAbout, ciudades[ine]))
            g.add((o, SDO.observationDate, Literal(f"{mes[:4]}-{mes[4:]}-01", datatype=XSD.date)))
            g.add((o, SDO.value, Literal(r[medida], datatype=XSD.decimal)))
            g.add((o, SDO.unitCode, Literal(unidad)))

SALIDA.mkdir(parents=True, exist_ok=True)
g.serialize(SALIDA / "fiestas.ttl", format="turtle")
print(f"{len(g)} tripletas escritas en {SALIDA / 'fiestas.ttl'}")
