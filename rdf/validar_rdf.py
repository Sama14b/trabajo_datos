"""
Apartado 5. Comprueba que las tripletas generadas son correctas.

    python rdf/validar_rdf.py      ->  rdf/salida/informe_validacion.md

1. El número de recursos de cada tipo coincide con el número de filas de los CSV.
2. Lista de clases y propiedades usadas.
3. Consultas SPARQL de ejemplo.
"""

import csv
from pathlib import Path

from rdflib import Graph

RAIZ = Path(__file__).resolve().parent.parent
CLEAN = RAIZ / "datos" / "clean"
SALIDA = RAIZ / "rdf" / "salida"
PREFIJOS = "PREFIX schema: <https://schema.org/>\nPREFIX owl: <http://www.w3.org/2002/07/owl#>\n"


def leer(nombre):
    with open(CLEAN / nombre, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def valores(nombre, columnas):
    return sum(1 for r in leer(nombre) for c in columnas if r[c] not in ("", "."))


def contar(clase):
    q = PREFIJOS + f"SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE {{ ?s a schema:{clase} }}"
    return int(next(iter(g.query(q)))[0])


def tabla(consulta):
    res = g.query(PREFIJOS + consulta)
    cab = [str(v) for v in res.vars]
    filas = ["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)]
    for fila in res:
        filas.append("| " + " | ".join(g.namespace_manager.normalizeUri(x) if hasattr(x, "n3") and
                                         not hasattr(x, "datatype") else str(x) for x in fila) + " |")
    return filas


g = Graph().parse(SALIDA / "fiestas.ttl")
informe = ["# Validación de las tripletas", "", f"Tripletas: **{len(g)}**", ""]

# 1. Recuentos frente a los CSV
eventos = leer("dim_evento.csv")
comprobaciones = [
    ("Ciudades", len(leer("dim_ciudad.csv")), contar("City")),
    ("Fiestas + ediciones", len({e["nombre_evento"] for e in eventos}) + len(eventos), contar("Festival")),
    ("Incidencias", len(leer("dim_incidencia.csv")), contar("Event")),
    ("Observaciones", valores("hecho_demanda_hotelera.csv", ["viajeros", "pernoctaciones", "estancia_media"])
     + valores("hecho_oferta_alojamiento.csv", ["establecimientos", "plazas", "grado_ocupacion", "altas_registro"])
     + valores("hecho_movilidad.csv", ["pasajeros"]), contar("Observation")),
]
informe += ["## 1. Recuentos", "", "| Recurso | Filas CSV | Recursos RDF | |", "|---|--:|--:|:-:|"]
errores = 0
for nombre, csv_n, rdf_n in comprobaciones:
    errores += csv_n != rdf_n
    informe.append(f"| {nombre} | {csv_n} | {rdf_n} | {'✔' if csv_n == rdf_n else '✘'} |")

# 2. Clases y propiedades
informe += ["", "## 2. Clases usadas", ""]
informe += tabla("SELECT ?clase (COUNT(?s) AS ?recursos) WHERE { ?s a ?clase } GROUP BY ?clase ORDER BY DESC(?recursos)")
informe += ["", "## 3. Propiedades usadas", ""]
informe += tabla("SELECT ?propiedad (COUNT(*) AS ?usos) WHERE { ?s ?propiedad ?o } GROUP BY ?propiedad ORDER BY DESC(?usos)")

# 3. Consultas de ejemplo
informe += ["", "## 4. Ediciones de cada fiesta y su estado", ""]
informe += tabla("""
SELECT ?edicion ?inicio ?fin ?estado WHERE {
  ?e schema:superEvent ?f ; schema:name ?edicion ; schema:eventStatus ?estado .
  OPTIONAL { ?e schema:startDate ?inicio ; schema:endDate ?fin }
} ORDER BY ?edicion""")

informe += ["", "## 5. Ediciones con fechas incoherentes (debe salir vacía)", ""]
incoherentes = tabla("""
SELECT ?edicion WHERE { ?e schema:name ?edicion ; schema:startDate ?i ; schema:endDate ?f . FILTER(?f < ?i) }""")
errores += len(incoherentes) > 2
informe += incoherentes

informe += ["", "## 6. Pernoctaciones en la ciudad sede durante el mes de cada fiesta", ""]
informe += tabla("""
SELECT ?edicion ?ciudad (SUM(?v) AS ?pernoctaciones) WHERE {
  ?e schema:superEvent ?f ; schema:name ?edicion ; schema:startDate ?inicio ; schema:location ?c .
  ?c schema:name ?ciudad .
  ?o schema:observationAbout ?c ; schema:observationDate ?d ; schema:value ?v ;
     schema:variableMeasured ?var .
  FILTER(STRSTARTS(?var, "pernoctaciones") && YEAR(?d) = YEAR(?inicio) && MONTH(?d) = MONTH(?inicio))
} GROUP BY ?edicion ?ciudad ORDER BY ?edicion""")

informe += ["", f"**Resultado: {'todo correcto' if errores == 0 else f'{errores} errores'}**"]
(SALIDA / "informe_validacion.md").write_text("\n".join(informe) + "\n", encoding="utf-8")
print("\n".join(informe[:12]))
print(informe[-1])
