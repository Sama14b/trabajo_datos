#!/usr/bin/env python3
"""
ETL de REFERENCIA (Python/pandas) - Apartado 4.

Implementa exactamente la misma lógica que las transformaciones de Pentaho
(etl/pentaho/*.ktr). Sirve para:
  1) generar las salidas esperadas (datos/clean/) y poder comparar con lo que
     produce Spoon/Kitchen,
  2) tener las cifras del informe de calidad para la memoria.

Uso:
    python3 etl_referencia.py <dir_raw> <dir_clean>
    (por defecto: ../../datos/raw  y  ../../datos/clean_python)
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "datos" / "raw"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parents[1] / "datos" / "clean_python"
OUT.mkdir(parents=True, exist_ok=True)
STG = OUT / "intermedios"      # series limpias por fuente (paso previo a los hechos)
VAL = OUT / "validacion"       # informes de validación
STG.mkdir(exist_ok=True)
VAL.mkdir(exist_ok=True)

CIUDADES = {"46250": "València", "03014": "Alicante"}
ANIO_MIN = 2015
FECHA_REFERENCIA = pd.Timestamp("2026-11-05")  # fecha de descarga de los datos
CALIDAD = []  # (fuente, comprobacion, resultado, filas_afectadas)


def q(fuente, comprobacion, resultado, n=""):
    CALIDAD.append({"fuente": fuente, "comprobacion": comprobacion,
                    "resultado": resultado, "filas_afectadas": n})


def ine_num(s: pd.Series) -> pd.Series:
    """'19.522' -> 19522 ; '71,92' -> 71.92 ; '.' o '' -> NaN (dato no disponible INE)."""
    s = s.astype(str).str.strip()
    s = s.where(~s.isin([".", "", "..", "nan"]), None)
    return pd.to_numeric(s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
                         errors="coerce")


def split_periodo_ine(df, col="Periodo"):
    """Splitting: '2026M08' -> anio=2026, mes=8."""
    p = df[col].str.extract(r"^(\d{4})M(\d{2})$")
    df["anio"] = p[0].astype(int)
    df["mes"] = p[1].astype(int)
    return df


def flag_outlier_estacional(df, valor, claves=("codigo_ine",), umbral_bajo=0.5, umbral_alto=2.0):
    """Outliers en series mensuales: ratio frente a la MEDIANA del mismo mes
    natural (todos los años) de la misma serie. ratio<0.5 o >2 -> outlier.
    En Pentaho: Group by (MEDIAN) + Stream lookup + Calculator + Formula."""
    k = list(claves) + ["mes"]
    med = df.groupby(k)[valor].median().rename(f"{valor}_mediana_mes")
    df = df.merge(med, left_on=k, right_index=True, how="left")
    ratio = df[valor] / df[f"{valor}_mediana_mes"]
    df[f"{valor}_ratio_mediana"] = ratio.round(3)
    df[f"{valor}_outlier"] = np.where(ratio.isna(), "", np.where((ratio < umbral_bajo) | (ratio > umbral_alto), "S", "N"))
    return df


# ---------------------------------------------------------------- 1. CIUDADES (Wikidata)
def t_ciudades():
    w = pd.read_csv(RAW / "wikidata" / "wikidata_ciudades.csv", dtype=str)
    w["wikidata_id"] = w["ciudad"].str.extract(r"(Q\d+)$")
    xy = w["coord"].str.extract(r"Point\(([-\d\.]+) ([-\d\.]+)\)")          # splitting
    w["longitud"] = xy[0].astype(float).round(6)
    w["latitud"] = xy[1].astype(float).round(6)
    w["poblacion"] = w["poblacion"].astype(float).astype(int)  # Wikidata puede devolver "840792.0"
    w["superficie_km2"] = w["superficie"].astype(float)
    w["densidad_hab_km2"] = (w["poblacion"] / w["superficie_km2"]).round(1)  # feature
    w["codigo_ine"] = w["codigo_ine"].str.zfill(5)
    nombre_oficial = {"46250": "València", "03014": "Alacant/Alicante"}
    aeropuerto = {"46250": "VALENCIA airport", "03014": "ALICANTE airport"}
    w["nombre_oficial"] = w["codigo_ine"].map(nombre_oficial)
    w["aeropuerto_eurostat"] = w["codigo_ine"].map(aeropuerto)
    w["provincia"] = w["codigo_ine"].str[:2].map({"46": "Valencia/València", "03": "Alicante/Alacant"})
    w["comunidad_autonoma"] = "Comunitat Valenciana"                          # jerarquía ciudad -> provincia -> CA
    w["operador_transporte"] = w["codigo_ine"].map({"46250": "Metrovalencia", "03014": "TRAM d'Alacant"})
    w["codigo_aeropuerto"] = w["codigo_ine"].map({"46250": "ES_LEVC", "03014": "ES_LEAL"})
    w["anio_poblacion"] = 2025        # cifra oficial del INE a 1/1/2025 (RD 1117/2025), la que publica Wikidata
    d = w[["codigo_ine", "nombre", "nombre_oficial", "provincia", "comunidad_autonoma", "poblacion", "anio_poblacion",
           "latitud", "longitud", "superficie_km2", "densidad_hab_km2", "wikidata_id", "codigo_aeropuerto", "operador_transporte"]]
    d = d.rename(columns={"nombre": "nombre_ciudad"}).sort_values("codigo_ine")
    q("wikidata", "2 ciudades con coordenadas, población y superficie", "OK" if d.notna().all().all() else "FALTAN", len(d))
    d.to_csv(OUT / "dim_ciudad.csv", index=False, sep=";")
    return d


# ---------------------------------------------------------------- 2. EVENTOS
def t_eventos():
    e = pd.read_csv(RAW / "eventos" / "eventos.csv", sep=";", dtype=str, keep_default_na=False)
    e["codigo_ine"] = e["codigo_ine"].str.zfill(5)
    e["edicion_anio"] = e["edicion_anio"].astype(int)
    e["fecha_inicio"] = pd.to_datetime(e["fecha_inicio"].replace("", None), format="%Y-%m-%d")
    e["fecha_fin"] = pd.to_datetime(e["fecha_fin"].replace("", None), format="%Y-%m-%d")
    # Valores que faltan: ediciones no celebradas -> mes habitual (marzo / junio)
    mes_habitual = {"Fallas": 3, "Hogueras de San Juan": 6}
    e["mes_evento"] = e["fecha_inicio"].dt.month
    e["mes_evento"] = e["mes_evento"].fillna(e["nombre_evento"].map(mes_habitual)).astype(int)
    e["mes_imputado"] = np.where(e["fecha_inicio"].isna(), "S", "N")
    e["duracion_dias"] = ((e["fecha_fin"] - e["fecha_inicio"]).dt.days + 1).astype("Int64")
    e["celebrado"] = e["celebrado"].str.upper().str.strip()
    e["traslado_fecha"] = np.where((e["celebrado"] == "S") & (e["mes_evento"] != e["nombre_evento"].map(mes_habitual)), "S", "N")
    e["periodo_anomalo"] = np.where(e["edicion_anio"].isin([2020, 2021]), "S", "N")  # COVID
    # validación
    bad = e[(e["celebrado"] == "S") & (e["duracion_dias"].isna() | (e["duracion_dias"] <= 0))]
    q("eventos", "Ediciones celebradas con fechas válidas (fin >= inicio)", "OK" if bad.empty else "ERROR", len(bad))
    q("eventos", "Ediciones no celebradas (fechas nulas -> mes habitual imputado)", "INFO", int((e["mes_imputado"] == "S").sum()))
    d = e[["id_evento", "nombre_evento", "wikidata_id", "codigo_ine", "edicion_anio", "fecha_inicio", "fecha_fin",
           "duracion_dias", "mes_evento", "celebrado", "traslado_fecha", "observaciones", "fuente"]].rename(columns={"codigo_ine": "codigo_ine_sede", "edicion_anio": "anio"})
    d.to_csv(OUT / "dim_evento.csv", index=False, sep=";", date_format="%Y-%m-%d")
    return d


# ---------------------------------------------------------------- 3. AEROPUERTOS (Eurostat)
def t_aeropuertos(ciudades):
    a = pd.read_csv(RAW / "aeropuertos" / "avia_paoa__custom_24067233_linear.csv", dtype=str)
    constantes = [c for c in a.columns if a[c].nunique(dropna=False) == 1]
    q("aeropuertos", "Columnas constantes eliminadas (redundancia): " + ", ".join(constantes), "INFO", len(constantes))
    a = a[["rep_airp", "TIME_PERIOD", "OBS_VALUE"]]
    a["codigo_ine"] = a["rep_airp"].map({"ALICANTE airport": "03014", "VALENCIA airport": "46250"})   # Value mapper
    p = a["TIME_PERIOD"].str.extract(r"^(\d{4})-(\d{2})$")
    a["anio"], a["mes"] = p[0].astype(int), p[1].astype(int)
    a["pasajeros"] = pd.to_numeric(a["OBS_VALUE"], errors="coerce")
    sin = a["pasajeros"].isna()
    q("aeropuertos", "Meses sin publicar (OBS_VALUE vacío) eliminados", "INFO", int(sin.sum()))
    a = a[~sin & (a["anio"] >= ANIO_MIN)]
    # huecos en la serie
    for cod, g in a.groupby("codigo_ine"):
        idx = pd.period_range(f"{g.anio.min()}-{g.mes[g.anio == g.anio.min()].min():02d}",
                              f"{g.anio.max()}-{g.mes[g.anio == g.anio.max()].max():02d}", freq="M")
        have = set(pd.PeriodIndex([f"{y}-{m:02d}" for y, m in zip(g.anio, g.mes)], freq="M"))
        gaps = [str(x) for x in idx if x not in have]
        q("aeropuertos", f"Huecos en la serie {cod}: {', '.join(gaps) or 'ninguno'}", "AVISO" if gaps else "OK", len(gaps))
    a = a.sort_values(["codigo_ine", "anio", "mes"])
    idx = a["anio"] * 12 + a["mes"]
    prev = idx.groupby(a["codigo_ine"]).shift(1)
    a["hueco_previo"] = np.where(prev.notna() & (idx - prev > 1), "S", "N")   # Analytic query (LAG) en Pentaho
    a = flag_outlier_estacional(a, "pasajeros")
    q("aeropuertos", "Outliers estacionales (ratio vs mediana del mes <0.5 o >2)", "INFO", int((a["pasajeros_outlier"] == "S").sum()))
    d = a[["codigo_ine", "anio", "mes", "pasajeros", "hueco_previo", "pasajeros_mediana_mes", "pasajeros_ratio_mediana", "pasajeros_outlier"]]
    d = d.sort_values(["codigo_ine", "anio", "mes"])
    d.to_csv(STG / "stg_aeropuerto_mensual.csv", index=False, sep=";")
    return d


# ---------------------------------------------------------------- 4. HOTELES demanda (INE 2078)
def t_hotel_demanda():
    h = pd.read_csv(RAW / "hoteles_ine" / "ine_2078_viajeros_pernoctaciones.csv", sep=";", encoding="utf-8-sig",
                    dtype=str, keep_default_na=False)
    h.columns = ["punto", "variable", "residencia", "Periodo", "Total"]
    n0 = len(h)
    h["codigo_ine"] = h["punto"].str[:5]
    h = h[h["codigo_ine"].isin(CIUDADES)]
    h = split_periodo_ine(h)
    h = h[h["anio"] >= ANIO_MIN]
    q("hoteles_2078", f"Filtrado puntos turísticos 46250/03014 y años >= {ANIO_MIN}", "INFO", f"{n0} -> {len(h)}")
    h["sin_dato"] = h["Total"].str.strip().isin([".", ""])
    q("hoteles_2078", "Valores '.' (sin dato INE, cierre hotelero COVID) -> NULL", "INFO", int(h["sin_dato"].sum()))
    h["valor"] = ine_num(h["Total"])
    h["col"] = (h["variable"].map({"Viajero": "viajeros", "Pernoctaciones": "pernoctaciones"}) + "_" +
                h["residencia"].map({"Residentes en España": "residentes", "Residentes en el Extranjero": "extranjeros"}))
    w = h.pivot_table(index=["codigo_ine", "anio", "mes"], columns="col", values="valor", aggfunc="first", dropna=False).reset_index()
    w.columns.name = None
    w = w.merge(h[["codigo_ine", "anio", "mes"]].drop_duplicates(), on=["codigo_ine", "anio", "mes"])  # solo meses existentes
    w["viajeros_total"] = w["viajeros_residentes"] + w["viajeros_extranjeros"]
    w["pernoctaciones_total"] = w["pernoctaciones_residentes"] + w["pernoctaciones_extranjeros"]
    w["estancia_media"] = (w["pernoctaciones_total"] / w["viajeros_total"]).round(2)          # feature
    w["pct_extranjeros"] = (100 * w["viajeros_extranjeros"] / w["viajeros_total"]).round(1)   # feature
    w["dato_disponible"] = np.where(w["viajeros_total"].isna(), "N", "S")
    w = flag_outlier_estacional(w, "viajeros_total")
    bad = w[(w["pernoctaciones_total"] < w["viajeros_total"])]
    q("hoteles_2078", "Validación: pernoctaciones >= viajeros", "OK" if bad.empty else "ERROR", len(bad))
    q("hoteles_2078", "Outliers estacionales viajeros_total", "INFO", int((w["viajeros_total_outlier"] == "S").sum()))
    w = w.sort_values(["codigo_ine", "anio", "mes"])
    w.to_csv(STG / "stg_hotel_demanda_mensual.csv", index=False, sep=";")
    return w


# ---------------------------------------------------------------- 5. HOTELES oferta (INE 2076)
def t_hotel_oferta():
    p = pd.read_csv(RAW / "hoteles_ine" / "ine_2076_plazas_ocupacion.csv", sep=";", encoding="utf-8-sig",
                    dtype=str, keep_default_na=False)
    p.columns = ["punto", "variable", "Periodo", "Total"]
    p["codigo_ine"] = p["punto"].str[:5]
    p = p[p["codigo_ine"].isin(CIUDADES)]
    p = split_periodo_ine(p)
    p = p[p["anio"] >= ANIO_MIN]
    mapa = {"Número de establecimientos abiertos estimados": "establecimientos_abiertos",
            "Número de habitaciones estimadas": "habitaciones_estimadas",
            "Número de plazas estimadas": "plazas_estimadas",
            "Grado de ocupación por plazas": "grado_ocupacion_plazas",
            "Grado de ocupación por plazas en fin de semana": "grado_ocupacion_plazas_finde",
            "Grado de ocupación por habitaciones": "grado_ocupacion_habitaciones",
            "Personal empleado": "personal_empleado"}
    p["col"] = p["variable"].map(mapa)
    p["valor"] = ine_num(p["Total"])
    q("hoteles_2076", "Valores '.' / vacíos -> NULL", "INFO", int(p["valor"].isna().sum()))
    w = p.pivot_table(index=["codigo_ine", "anio", "mes"], columns="col", values="valor", aggfunc="first", dropna=False).reset_index()
    w.columns.name = None
    w = w.merge(p[["codigo_ine", "anio", "mes"]].drop_duplicates(), on=["codigo_ine", "anio", "mes"])  # solo meses existentes
    # binning
    w["nivel_ocupacion"] = pd.cut(w["grado_ocupacion_plazas"], [0, 50, 75, 100.01], labels=["baja", "media", "alta"],
                                  right=False).astype(str).replace("nan", "desconocido")
    bad = w[(w["grado_ocupacion_plazas"] < 0) | (w["grado_ocupacion_plazas"] > 100)]
    q("hoteles_2076", "Validación: grado de ocupación en [0,100]", "OK" if bad.empty else "ERROR", len(bad))
    bad = w[w["habitaciones_estimadas"] > w["plazas_estimadas"]]
    q("hoteles_2076", "Validación: habitaciones <= plazas", "OK" if bad.empty else "ERROR", len(bad))
    w = flag_outlier_estacional(w, "plazas_estimadas")
    q("hoteles_2076", "Outliers estacionales plazas_estimadas", "INFO", int((w["plazas_estimadas_outlier"] == "S").sum()))
    w = w.sort_values(["codigo_ine", "anio", "mes"])
    w.to_csv(STG / "stg_hotel_oferta_mensual.csv", index=False, sep=";")
    return w


# ---------------------------------------------------------------- 6. TRANSPORTE (INE 20193)
def t_transporte():
    t = pd.read_csv(RAW / "transp_publico_ine" / "ine_20193_metro_bus.csv", sep=";", encoding="ISO-8859-1",
                    dtype=str, keep_default_na=False)
    t.columns = ["tipo", "ciudad", "variable", "Periodo", "Total"]
    t["codigo_ine"] = t["ciudad"].str[:5]
    t = split_periodo_ine(t)
    t = t[t["anio"] >= ANIO_MIN]
    t["modo"] = t["tipo"].map({"Transporte urbano regular por autobús": "viajeros_bus", "Urbano por metro": "viajeros_metro"})
    q("transporte", "Encoding ISO-8859-1 corregido (autobús / València)", "OK" if t["modo"].notna().all() else "ERROR", int(t["modo"].isna().sum()))
    t["valor"] = ine_num(t["Total"]) * 1000          # la tabla viene en MILES de viajeros
    w = t.pivot_table(index=["codigo_ine", "anio", "mes"], columns="modo", values="valor", aggfunc="first").reset_index()
    w.columns.name = None
    w["viajeros_transporte"] = w["viajeros_bus"] + w["viajeros_metro"]
    w["pct_metro"] = (100 * w["viajeros_metro"] / w["viajeros_transporte"]).round(1)
    w = flag_outlier_estacional(w, "viajeros_transporte")
    q("transporte", "Unidades: miles -> viajeros (x1000)", "INFO", len(w))
    q("transporte", "Alicante no disponible en la tabla 20193 (medida NULL para 03014)", "AVISO", 0)
    q("transporte", "Outliers estacionales viajeros_transporte", "INFO", int((w["viajeros_transporte_outlier"] == "S").sum()))
    w = w.sort_values(["codigo_ine", "anio", "mes"])
    w.to_csv(STG / "stg_transporte_mensual.csv", index=False, sep=";")
    return w


# ---------------------------------------------------------------- 7. VIVIENDA TURÍSTICA INE (experimental)
def t_vivienda_ine():
    v = pd.read_csv(RAW / "vivienda_ine" / "ine_viviendas_turisticas_municipios.csv", sep=";", encoding="utf-8-sig",
                    dtype=str, keep_default_na=False)
    v.columns = ["nacional", "ccaa", "provincia", "municipio", "variable", "Periodo", "Total"]
    v["codigo_ine"] = v["municipio"].str[:5]
    v = v[v["codigo_ine"].isin(CIUDADES)]
    v = split_periodo_ine(v)
    v["col"] = v["variable"].map({"Viviendas turísticas": "viviendas_turisticas", "Plazas": "plazas",
                                  "Plazas por vivienda turística": "plazas_por_vivienda_ine"})
    v["valor"] = ine_num(v["Total"])
    w = v.pivot_table(index=["codigo_ine", "anio", "mes"], columns="col", values="valor", aggfunc="first").reset_index()
    w.columns.name = None
    # redundancia: plazas_por_vivienda es derivable -> se recalcula y se valida contra la del INE
    w["plazas_por_vivienda"] = (w["plazas"] / w["viviendas_turisticas"]).round(2)
    dif = (w["plazas_por_vivienda"] - w["plazas_por_vivienda_ine"]).abs()
    q("vivienda_ine", "Validación: plazas/viviendas coincide con el ratio publicado (±0.01)", "OK" if (dif <= 0.011).all() else "ERROR", int((dif > 0.011).sum()))
    w = w.drop(columns="plazas_por_vivienda_ine")
    w["periodo"] = w["anio"].astype(str) + "-" + w["mes"].astype(str).str.zfill(2)
    q("vivienda_ine", "Mediciones irregulares (no mensuales): 13 cortes 2020M08-2026M05", "INFO", len(w))
    w = w.sort_values(["codigo_ine", "anio", "mes"])
    w.to_csv(STG / "stg_vivienda_ine.csv", index=False, sep=";")
    return w


# ---------------------------------------------------------------- 8. REGISTRO VUT GVA
NORM_VIA = {"C": "CL", "CALLE": "CL", "CL": "CL", "AVENIDA": "AV", "AVDA": "AV", "AV": "AV",
            "PL": "PZ", "PLAZA": "PZ", "PZ": "PZ", "PASEO": "PS", "PS": "PS", "GV": "GV", "CM": "CM",
            "PJ": "PJ", "PASAJE": "PJ", "CR": "CR", "CTRA": "CR", "RB": "RB", "RAMBLA": "RB"}
# MISMA expresión que el paso "Regex evaluation" de T08_vut_gva.ktr (probada en Java)
RE_DIRECCION = (r"^(\S+)\s+(.+?)[,\s]+(\d+[A-Z]?)?[,\s]*(?:B(?:LOQUE|L):(\S+)\s*)?(?:ES:(\S+)\s*)?"
                r"(?:PL:(\S+)\s*)?(?:PT:([^\s-]+))?(?:[\s-].*)?$")


def split_direccion(s: pd.Series) -> pd.DataFrame:
    """Splitting: 'CL ARRABAL, 11, Es:T Pl:OD Pt:OS' -> tipo_via, nombre_via, numero, bloque, escalera, planta, puerta."""
    s = s.str.upper().str.replace(r"\s+", " ", regex=True).str.strip()
    d = s.str.extract(RE_DIRECCION)
    d.columns = ["tipo_via", "nombre_via", "numero", "bloque", "escalera", "planta", "puerta"]
    return d


def t_vut_gva(ciudades):
    v = pd.read_csv(RAW / "vut_gva" / "gva_registro_viviendas_turisticas.csv", sep=";", dtype=str, keep_default_na=False)
    n0 = len(v)
    for c in v.columns:
        v[c] = v[c].str.strip()
    # Filtrado por CÓDIGO (no por texto: 'ALICANTE' también aparece en "SANT JOAN D'ALACANT", y en provincia)
    v["codigo_ine"] = v["cod_provincia"].str.zfill(2) + v["cod_municipio"].str.zfill(3)
    v = v[v["codigo_ine"].isin(CIUDADES)].copy()
    q("vut_gva", "Filtrado por cod_provincia+cod_municipio (03014, 46250)", "INFO", f"{n0} -> {len(v)}")
    # Redundancia
    n1 = len(v)
    v = v.drop_duplicates(subset="signatura")
    q("vut_gva", "Duplicados por signatura eliminados", "OK", n1 - len(v))
    ref_dup = v[(v["ref_catastral"] != "") & v["ref_catastral"].duplicated(keep=False)]
    q("vut_gva", "ref_catastral repetida (edificio completo, distintas signaturas: NO son duplicados)", "INFO", len(ref_dup))
    nombre_derivado = v["nombre"].str.match(r"^Vivienda \d+-[AVC]$")
    q("vut_gva", "Columna 'nombre' redundante ('Vivienda NNNNNN-X' derivado de signatura) o vacía", "INFO",
      int((nombre_derivado | (v["nombre"] == "")).sum()))

    # ---- corregir errores / tipos
    num = lambda c: pd.to_numeric(v[c].replace("", None), errors="coerce")
    for c in ["dormit_totales", "habdoble", "habindi", "numplazasdoble", "numplazasindi", "plazas_totales"]:
        v[c] = num(c)
    # superficie: '5.369.00' (punto de miles + punto decimal) -> '5369.00' ; '.00' -> NULL
    mal = v["superficie"].str.count(r"\.") > 1
    q("vut_gva", "Superficie con separador de miles erróneo ('5.369.00' -> 5369.00)", "CORREGIDO", int(mal.sum()))
    v["superficie"] = v["superficie"].str.replace(r"\.(?=.*\.)", "", regex=True)
    v["superficie"] = pd.to_numeric(v["superficie"].replace({"": None, ".00": None}), errors="coerce")
    v["fecha_alta"] = pd.to_datetime(v["fecha_alta"], format="%d/%m/%Y", errors="coerce")
    v["estudio"] = v["estudio"].replace("", "N")
    v["fecha_alta_dudosa"] = np.where(v["fecha_alta"] == pd.Timestamp("1993-11-16"), "S", "N")
    q("vut_gva", "fecha_alta 16/11/1993 (fecha por defecto de migración) marcada como dudosa", "AVISO",
      int((v["fecha_alta_dudosa"] == "S").sum()))

    # ---- valores que faltan (imputación)
    v["imputado"] = ""
    m = v["habdoble"].isna()
    v.loc[m, "habdoble"] = (v.loc[m, "numplazasdoble"] / 2).round()
    m2 = v["habindi"].isna()
    v.loc[m2, "habindi"] = v.loc[m2, "numplazasindi"]
    v.loc[m | m2, "imputado"] += "habitaciones;"
    m = v["dormit_totales"].isna()
    v.loc[m, "dormit_totales"] = v.loc[m, "habdoble"] + v.loc[m, "habindi"]
    v.loc[m, "imputado"] += "dormitorios;"
    # plazas_totales = 0 con dormitorios > 0 -> 2 plazas por dormitorio (mediana observada)
    ratio = (v.loc[v.plazas_totales > 0, "plazas_totales"] / v.loc[v.plazas_totales > 0, "dormit_totales"].replace(0, np.nan)).median()
    m = (v["plazas_totales"] == 0) & (v["dormit_totales"] > 0)
    v.loc[m, "plazas_totales"] = (v.loc[m, "dormit_totales"] * ratio).round()
    v.loc[m, "imputado"] += "plazas;"
    q("vut_gva", f"plazas_totales=0 con dormitorios>0 -> dormitorios x {ratio:g}", "CORREGIDO", int(m.sum()))
    q("vut_gva", "habdoble/habindi/dormit vacíos imputados desde número de plazas", "CORREGIDO",
      int(v["imputado"].str.contains("habitaciones|dormitorios").sum()))

    # ---- splitting de la dirección
    d = split_direccion(v["direccion"])
    d["tipo_via"] = d["tipo_via"].map(NORM_VIA).fillna("OTRO")
    d["nombre_via"] = d["nombre_via"].str.strip(" ,")
    v = pd.concat([v, d], axis=1)
    q("vut_gva", "Tipo de vía normalizado (C/CALLE->CL, AVENIDA->AV, PL->PZ...)", "CORREGIDO", int(d["tipo_via"].ne(v["direccion"].str.split().str[0]).sum()))
    q("vut_gva", "Direcciones sin número de portal (',,')", "AVISO", int(d["numero"].isna().sum()))

    # ---- CP vacío: lookup por la misma vía en otros registros
    cp_via = (v[v["cp"] != ""].groupby(["codigo_ine", "tipo_via", "nombre_via"])["cp"]
              .agg(lambda s: s.value_counts().index[0]).rename("cp_lookup"))
    v = v.merge(cp_via, left_on=["codigo_ine", "tipo_via", "nombre_via"], right_index=True, how="left")
    m = v["cp"] == ""
    v.loc[m, "cp"] = v.loc[m, "cp_lookup"].fillna("")
    v.loc[m & (v["cp"] != ""), "imputado"] += "cp;"
    q("vut_gva", "CP vacío imputado por lookup de la misma vía", "CORREGIDO", f"{int((m & (v['cp'] != '')).sum())} de {int(m.sum())}")
    v = v.drop(columns="cp_lookup")

    # ---- outliers: superficie
    v.loc[v["superficie"] <= 0, "superficie"] = np.nan
    stats = v.groupby("codigo_ine")["superficie"].quantile([.25, .75]).unstack()
    stats.columns = ["q1", "q3"]
    v = v.merge(stats, left_on="codigo_ine", right_index=True)
    iqr = v["q3"] - v["q1"]
    v["lim_sup"] = v["q3"] + 3 * iqr
    v["m2_por_plaza"] = v["superficie"] / v["plazas_totales"].replace(0, np.nan)
    out = (v["superficie"] > v["lim_sup"]) | (v["superficie"] < 15)
    v["superficie_outlier"] = np.where(v["superficie"].isna(), "", np.where(out, "S", "N"))
    v["superficie_limpia"] = v["superficie"].where(~out)
    q("vut_gva", "Outliers de superficie (> Q3+3·IQR por ciudad o < 15 m²) -> superficie_limpia NULL", "CORREGIDO", int(out.sum()))
    q("vut_gva", "Superficie vacía / 0", "AVISO", int(v["superficie"].isna().sum()))

    # ---- ingeniería de características
    v["anio_alta"] = v["fecha_alta"].dt.year
    v["mes_alta"] = v["fecha_alta"].dt.month
    v["antiguedad_anios"] = ((FECHA_REFERENCIA - v["fecha_alta"]).dt.days / 365.25).round(1)
    # Binning con intervalos [a, b) igual que el paso "Number range" de Pentaho
    v["rango_plazas"] = pd.cut(v["plazas_totales"], [1, 3, 5, 7, 1000], labels=["1-2", "3-4", "5-6", "7+"],
                               right=False).astype(object).fillna("fuera_rango").astype(str)
    v["rango_superficie"] = pd.cut(v["superficie_limpia"], [0, 50, 80, 120, 100000], right=False,
                                   labels=["<50", "50-80", "80-120", ">120"]).astype(object).fillna("desconocido").astype(str)
    for lab, col in [("1-2", "plazas_1_2"), ("3-4", "plazas_3_4"), ("5-6", "plazas_5_6"), ("7+", "plazas_7_mas")]:
        v[col] = (v["rango_plazas"] == lab).astype(int)                                 # one-hot
    v["es_estudio"] = (v["estudio"] == "S").astype(int)
    v["edificio_completo"] = np.where(v["direccion"].str.upper().str.contains("ES:T PL:OD PT:OS", regex=False), "S", "N")
    v["tiene_web"] = np.where(v["web"] != "", "S", "N")

    # ---- validación
    v["error_validacion"] = ""
    reglas = [
        (~v["signatura"].str.match(r"^CV-VUT\d{7}-[AV]$"), "signatura formato;"),
        (~v["cp"].str.match(r"^(03|46)\d{3}$") | (v["cp"].str[:2] != v["codigo_ine"].str[:2]), "cp invalido;"),
        (~v["plazas_totales"].between(1, 30), "plazas fuera de rango;"),
        (v["fecha_alta"].isna() | (v["fecha_alta"] > FECHA_REFERENCIA), "fecha_alta invalida;"),
        ((v["es_estudio"] == 0) & (v["dormit_totales"] == 0), "0 dormitorios sin ser estudio;"),
    ]
    for cond, msg in reglas:
        v.loc[cond, "error_validacion"] += msg
        q("vut_gva", "Validación: " + msg.rstrip(";"), "OK" if cond.sum() == 0 else "RECHAZADAS", int(cond.sum()))
    rech = v[v["error_validacion"] != ""]
    ok = v[v["error_validacion"] == ""]
    cols = ["signatura", "codigo_ine", "cp", "tipo_via", "nombre_via", "numero", "bloque", "escalera", "planta", "puerta",
            "ref_catastral", "edificio_completo", "fecha_alta", "fecha_alta_dudosa", "anio_alta", "mes_alta", "antiguedad_anios",
            "estudio", "es_estudio", "rural", "dormit_totales", "habdoble", "habindi", "numplazasdoble", "numplazasindi",
            "plazas_totales", "rango_plazas", "plazas_1_2", "plazas_3_4", "plazas_5_6", "plazas_7_mas",
            "superficie", "superficie_limpia", "superficie_outlier", "rango_superficie", "m2_por_plaza", "tiene_web", "imputado"]
    for c in ["dormit_totales", "habdoble", "habindi", "numplazasdoble", "numplazasindi", "plazas_totales"]:
        ok[c] = ok[c].astype("Int64")
    ok[cols].sort_values(["codigo_ine", "signatura"]).to_csv(OUT / "stg_vut_gva.csv", index=False, sep=";", date_format="%Y-%m-%d")
    rech[cols + ["error_validacion"]].to_csv(VAL / "rechazados_vut_gva.csv", index=False, sep=";", date_format="%Y-%m-%d")
    q("vut_gva", "Filas válidas / rechazadas", "INFO", f"{len(ok)} / {len(rech)}")

    # ---- agregado mensual (stock acumulado de viviendas registradas)
    ok = ok.copy()
    meses = pd.period_range(f"{ANIO_MIN}-01", "2026-10", freq="M")
    filas = []
    for cod, g in ok.groupby("codigo_ine"):
        alta = g["fecha_alta"].dt.to_period("M")
        for p in meses:
            filas.append({"codigo_ine": cod, "anio": p.year, "mes": p.month,
                          "altas_mes": int((alta == p).sum()),
                          "viviendas_registradas_acum": int((alta <= p).sum()),
                          "plazas_registradas_acum": int(g.loc[alta <= p, "plazas_totales"].sum())})
    agg = pd.DataFrame(filas)
    agg.to_csv(OUT / "stg_vut_gva_mensual.csv", index=False, sep=";")
    return ok, agg


# ================================================================ MODELO DEL ALMACÉN (constelación)
NOMBRE_MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
              "noviembre", "diciembre"]
# Binning de temporada turística: baja nov-feb, media mar-may y oct, alta jun-sep
TEMPORADA = [(1, 3, "baja"), (3, 6, "media"), (6, 10, "alta"), (10, 11, "media"), (11, 13, "baja")]
ANIO_MAX = 2026


def id_tiempo(anio, mes):
    return anio * 100 + mes


def m_dim_tiempo(eventos):
    meses = pd.period_range(f"{ANIO_MIN}-01", f"{ANIO_MAX}-12", freq="M")
    t = pd.DataFrame({"anio": meses.year, "mes": meses.month})
    t.insert(0, "id_tiempo", id_tiempo(t.anio, t.mes))
    t["trimestre"] = (t.mes - 1) // 3 + 1
    t["nombre_mes"] = t.mes.map(lambda m: NOMBRE_MES[m - 1])
    t["dias_mes"] = meses.days_in_month
    t["temporada"] = t.mes.map(lambda m: next(v for lo, hi, v in TEMPORADA if lo <= m < hi))
    q("dim_tiempo", f"Meses generados {ANIO_MIN}-01 a {ANIO_MAX}-12", "OK" if len(t) == 12 * (ANIO_MAX - ANIO_MIN + 1) else "ERROR", len(t))
    t.to_csv(OUT / "dim_tiempo.csv", index=False, sep=";")
    return t


def m_dims_categoricas():
    pd.DataFrame({"id_procedencia": [1, 2], "procedencia": ["residentes", "extranjeros"],
                  "descripcion": ["Residentes en España", "Residentes en el extranjero"]}
                 ).to_csv(OUT / "dim_procedencia.csv", index=False, sep=";")
    pd.DataFrame({"id_tipo_alojamiento": [1, 2], "tipo_alojamiento": ["hotel", "vivienda_turistica"],
                  "descripcion": ["Establecimiento hotelero (INE EOH)", "Vivienda de uso turístico (GVA + INE experimental)"]}
                 ).to_csv(OUT / "dim_tipo_alojamiento.csv", index=False, sep=";")
    pd.DataFrame({"id_medio_transporte": [1, 2, 3], "medio_transporte": ["avion", "metro", "autobus"],
                  "ambito": ["interurbano", "urbano", "urbano"],
                  "operador": ["Aena", "FGV (Metrovalencia)", "EMT València"]}
                 ).to_csv(OUT / "dim_medio_transporte.csv", index=False, sep=";")


def m_incidencias(tiempo):
    i = pd.read_csv(RAW / "incidencias" / "incidencias.csv", sep=";", dtype=str, keep_default_na=False)
    i["fecha_inicio"] = pd.to_datetime(i["fecha_inicio"], format="%Y-%m-%d")
    i["fecha_fin"] = pd.to_datetime(i["fecha_fin"], format="%Y-%m-%d")
    bad = i[i.fecha_fin < i.fecha_inicio]
    q("incidencias", "Validación: fecha_fin >= fecha_inicio", "OK" if bad.empty else "ERROR", len(bad))
    i["duracion_dias"] = (i.fecha_fin - i.fecha_inicio).dt.days + 1
    i[["id_incidencia", "tipo", "descripcion", "ambito_ciudad", "afecta_a", "fecha_inicio", "fecha_fin", "duracion_dias",
       "afecta_analisis", "fuente"]].to_csv(OUT / "dim_incidencia.csv", index=False, sep=";", date_format="%Y-%m-%d")
    # AFECTACION_INCIDENCIA: incidencia x ciudad x mes (cada mes tocado por el intervalo)
    i["t_ini"] = id_tiempo(i.fecha_inicio.dt.year, i.fecha_inicio.dt.month)
    i["t_fin"] = id_tiempo(i.fecha_fin.dt.year, i.fecha_fin.dt.month)
    filas = []
    for _, r in i.iterrows():
        ciudades = sorted(CIUDADES) if r["ambito_ciudad"] == "TODAS" else [r["ambito_ciudad"]]
        for cod in ciudades:
            for t in tiempo.loc[tiempo.id_tiempo.between(r.t_ini, r.t_fin), "id_tiempo"]:
                filas.append({"id_incidencia": r["id_incidencia"], "codigo_ine": cod, "id_tiempo": t})
    a = pd.DataFrame(filas)
    q("incidencias", "Filas de AFECTACION_INCIDENCIA (incidencia x ciudad x mes)", "INFO", len(a))
    a.to_csv(OUT / "afectacion_incidencia.csv", index=False, sep=";")
    return a


def m_observacion_evento(eventos):
    """OBSERVACION_EVENTO: edición x ciudad x mes. Mes de fiesta y mes de referencia (el ANTERIOR:
    febrero para Fallas, mayo para Hogueras, agosto para Fallas 2021). Rol sede / control."""
    filas = []
    for _, e in eventos.iterrows():
        p = pd.Period(year=int(e.anio), month=int(e.mes_evento), freq="M")
        for cod in CIUDADES:
            rol = "sede" if cod == e.codigo_ine_sede else "control"
            for periodo, pp in (("fiesta", p), ("referencia", p - 1)):
                filas.append({"id_evento": e.id_evento, "codigo_ine": cod, "id_tiempo": id_tiempo(pp.year, pp.month),
                              "rol_ciudad": rol, "periodo": periodo})
    o = pd.DataFrame(filas)
    ok = (o.groupby("id_evento").size() == 4).all() and (o[o.rol_ciudad == "sede"].groupby("id_evento").size() == 2).all()
    q("observacion_evento", "4 filas por edición (2 ciudades x fiesta/referencia) y 1 sede", "OK" if ok else "ERROR", len(o))
    o.to_csv(OUT / "observacion_evento.csv", index=False, sep=";")
    return o


def m_hecho_demanda(hdem):
    """HECHO_DEMANDA_HOTELERA: mes x ciudad x procedencia (Row normaliser de las columnas de staging)."""
    filas = []
    for proc, pid in (("residentes", 1), ("extranjeros", 2)):
        d = hdem[["codigo_ine", "anio", "mes", f"viajeros_{proc}", f"pernoctaciones_{proc}"]].copy()
        d.columns = ["codigo_ine", "anio", "mes", "viajeros", "pernoctaciones"]
        d["id_procedencia"] = pid
        filas.append(d)
    h = pd.concat(filas)
    h.insert(0, "id_tiempo", id_tiempo(h.anio, h.mes))
    h["estancia_media"] = (h.pernoctaciones / h.viajeros).round(2)
    h = h[["id_tiempo", "codigo_ine", "id_procedencia", "viajeros", "pernoctaciones", "estancia_media"]]
    for c in ["viajeros", "pernoctaciones"]:
        h[c] = h[c].round().astype("Int64")
    h = h.sort_values(["id_tiempo", "codigo_ine", "id_procedencia"])
    q("hecho_demanda", "Filas = meses x ciudades x 2 procedencias", "OK" if len(h) == 2 * len(hdem) else "ERROR", len(h))
    h.to_csv(OUT / "hecho_demanda_hotelera.csv", index=False, sep=";")
    return h


def m_hecho_oferta(hof, vutm, vivine, hdem):
    """HECHO_OFERTA_ALOJAMIENTO: mes x ciudad x tipo (1 hotel, 2 vivienda turística), según el diseño físico (diseno_fisico.sql).
    Tipo 1 (INE 2076): establecimientos abiertos, plazas estimadas y grado de ocupación por plazas.
    Tipo 2: establecimientos y plazas = viviendas y plazas del INE experimental (solo los 13 meses que mide el INE)
            + altas_registro = altas del registro GVA (T06)."""
    ho = hof[["codigo_ine", "anio", "mes", "establecimientos_abiertos", "plazas_estimadas", "grado_ocupacion_plazas"]].copy()
    ho.columns = ["codigo_ine", "anio", "mes", "establecimientos", "plazas", "grado_ocupacion"]
    ho["id_tipo_alojamiento"] = 1
    vt = vutm[["codigo_ine", "anio", "mes", "altas_mes"]].rename(columns={"altas_mes": "altas_registro"}).copy()
    vt = vt.merge(vivine[["codigo_ine", "anio", "mes", "viviendas_turisticas", "plazas"]].rename(
                      columns={"viviendas_turisticas": "establecimientos"}),
                  on=["codigo_ine", "anio", "mes"], how="left")       # solo en los meses que mide el INE
    vt["id_tipo_alojamiento"] = 2
    h = pd.concat([ho, vt], ignore_index=True)
    h.insert(0, "id_tiempo", id_tiempo(h.anio, h.mes))
    cols = ["id_tiempo", "codigo_ine", "id_tipo_alojamiento", "establecimientos", "plazas", "grado_ocupacion", "altas_registro"]
    h = h[cols].sort_values(["id_tiempo", "codigo_ine", "id_tipo_alojamiento"])
    for c in ["establecimientos", "plazas", "altas_registro"]:
        h[c] = h[c].round().astype("Int64")
    q("hecho_oferta", "Viviendas y plazas del INE (tipo 2) solo en meses medidos", "INFO",
      int(h[h.id_tipo_alojamiento == 2].establecimientos.notna().sum()))
    h.to_csv(OUT / "hecho_oferta_alojamiento.csv", index=False, sep=";")

    # Validación: grado de ocupación calculado = pernoctaciones / (plazas x días) frente al publicado por el INE
    v = hdem[["codigo_ine", "anio", "mes", "pernoctaciones_total"]].merge(
        hof[["codigo_ine", "anio", "mes", "plazas_estimadas", "grado_ocupacion_plazas"]], on=["codigo_ine", "anio", "mes"])
    v["dias_mes"] = pd.to_datetime(dict(year=v.anio, month=v.mes, day=1)).dt.days_in_month
    v["grado_calculado"] = (100 * v.pernoctaciones_total / (v.plazas_estimadas.replace(0, np.nan) * v.dias_mes)).round(2)
    v["diferencia"] = (v.grado_calculado - v.grado_ocupacion_plazas).round(2)
    v["estado"] = np.where(v.diferencia.isna(), "SIN_DATO", np.where(v.diferencia.abs() <= 3, "OK", "REVISAR"))
    v.insert(0, "id_tiempo", id_tiempo(v.anio, v.mes))
    q("validacion", f"Grado de ocupación calculado vs INE (±3 pp; dif. mediana {v.diferencia.abs().median():.2f} pp)",
      "OK" if (v.estado != "REVISAR").all() else "AVISO", int((v.estado == "REVISAR").sum()))
    v[["id_tiempo", "codigo_ine", "pernoctaciones_total", "plazas_estimadas", "dias_mes", "grado_calculado",
       "grado_ocupacion_plazas", "diferencia", "estado"]].rename(columns={"grado_ocupacion_plazas": "grado_ine"}).to_csv(
        VAL / "validacion_grado_ocupacion.csv", index=False, sep=";")
    return h


def m_hecho_movilidad(aero, transp):
    """HECHO_MOVILIDAD: mes x ciudad x medio (1 avión, 2 metro, 3 autobús). Viajeros INE ya en unidades."""
    a = aero[["codigo_ine", "anio", "mes", "pasajeros"]].copy()
    a["id_medio_transporte"] = 1
    partes = [a]
    for col, mid in (("viajeros_metro", 2), ("viajeros_bus", 3)):
        t = transp[["codigo_ine", "anio", "mes", col]].copy()
        t.columns = ["codigo_ine", "anio", "mes", "pasajeros"]
        t["id_medio_transporte"] = mid
        partes.append(t)
    h = pd.concat(partes, ignore_index=True)
    h.insert(0, "id_tiempo", id_tiempo(h.anio, h.mes))
    h["pasajeros"] = h.pasajeros.round().astype("Int64")
    h = h[["id_tiempo", "codigo_ine", "id_medio_transporte", "pasajeros"]].sort_values(
        ["id_tiempo", "codigo_ine", "id_medio_transporte"])
    q("hecho_movilidad", "Metro/autobús solo València (Alicante sin dato en INE 20193)", "AVISO", 0)
    h.to_csv(OUT / "hecho_movilidad.csv", index=False, sep=";")
    return h


def validar(tiempo, af, hd, ho, hm, ob):
    """T09 · Validación del modelo: integridad referencial, huecos en las series y outliers frente a incidencias."""
    ids = set(tiempo.id_tiempo)
    for nombre, df in {"hecho_demanda_hotelera": hd, "hecho_oferta_alojamiento": ho, "hecho_movilidad": hm,
                       "observacion_evento": ob, "afectacion_incidencia": af}.items():
        malos = int((~df.id_tiempo.isin(ids)).sum() + (~df.codigo_ine.isin(CIUDADES)).sum())
        q("validacion", f"Integridad referencial de {nombre} (id_tiempo y codigo_ine existen)", "OK" if malos == 0 else "ERROR", malos)

    # --- huecos: para cada serie (ciudad x categoría), meses que faltan entre su primer y último mes
    huecos = []
    for nombre, df, cat in (("hecho_demanda_hotelera", hd, "id_procedencia"), ("hecho_oferta_alojamiento", ho, "id_tipo_alojamiento"),
                            ("hecho_movilidad", hm, "id_medio_transporte")):
        for (cod, c), g in df.groupby(["codigo_ine", cat]):
            esperado = tiempo.id_tiempo[(tiempo.id_tiempo >= g.id_tiempo.min()) & (tiempo.id_tiempo <= g.id_tiempo.max())]
            for t in sorted(set(esperado) - set(g.id_tiempo)):
                huecos.append({"hecho": nombre, "codigo_ine": cod, "categoria": f"{cat}={c}", "id_tiempo": t, "estado": "FALTA"})
    hu = pd.DataFrame(huecos, columns=["hecho", "codigo_ine", "categoria", "id_tiempo", "estado"])
    q("validacion", "Huecos en las series mensuales: " + (", ".join(f"{r.hecho} {r.codigo_ine} {r.categoria} {r.id_tiempo}"
                                                                    for r in hu.itertuples()) or "ninguno"),
      "AVISO" if len(hu) else "OK", len(hu))
    hu.to_csv(VAL / "huecos_series.csv", index=False, sep=";")

    # --- outliers: valor / mediana del mismo mes natural en la serie; ¿lo explica una incidencia?
    inc = af.groupby(["codigo_ine", "id_tiempo"]).id_incidencia.apply(lambda x: ",".join(sorted(set(map(str, x))))).rename("incidencias")
    series = [("pernoctaciones", hd.groupby(["id_tiempo", "codigo_ine"], as_index=False).pernoctaciones.sum(min_count=1).assign(categoria="total")),
              ("pasajeros", hm.assign(categoria="medio=" + hm.id_medio_transporte.astype(str))[["id_tiempo", "codigo_ine", "pasajeros", "categoria"]])]
    filas = []
    for medida, df in series:
        df = df.rename(columns={medida: "valor"}).copy()
        df["mes"] = df.id_tiempo % 100
        df["mediana_mes"] = df.groupby(["codigo_ine", "categoria", "mes"]).valor.transform("median")
        df["ratio"] = (df.valor / df.mediana_mes).round(3)
        o = df[(df.ratio < 0.5) | (df.ratio > 2)].copy()
        o["medida"] = medida
        filas.append(o)
    o = pd.concat(filas).merge(inc, left_on=["codigo_ine", "id_tiempo"], right_index=True, how="left")
    o["incidencias"] = o.incidencias.fillna("")
    o["explicado"] = np.where(o.incidencias != "", "S", "N")
    o = o[["medida", "codigo_ine", "categoria", "id_tiempo", "valor", "mediana_mes", "ratio", "incidencias", "explicado"]].sort_values(
        ["medida", "codigo_ine", "categoria", "id_tiempo"])
    q("validacion", "Outliers (ratio vs mediana del mes <0.5 o >2) explicados por una incidencia", "INFO",
      f"{int((o.explicado == 'S').sum())} de {len(o)}")
    o.to_csv(VAL / "outliers_detectados.csv", index=False, sep=";")

    # --- recuento de filas por tabla
    for nombre, df in {"hecho_demanda_hotelera": hd, "hecho_oferta_alojamiento": ho, "hecho_movilidad": hm,
                       "observacion_evento": ob, "afectacion_incidencia": af}.items():
        q("recuento", nombre, "INFO", len(df))


if __name__ == "__main__":
    # --- limpieza de cada fuente (intermedios)
    ciu = t_ciudades()
    ev = t_eventos()
    aero = t_aeropuertos(ciu)
    hdem = t_hotel_demanda()
    hof = t_hotel_oferta()
    tr = t_transporte()
    vi = t_vivienda_ine()
    vut, vutm = t_vut_gva(ciu)
    # --- modelo del almacén (constelación de la memoria)
    ti = m_dim_tiempo(ev)
    m_dims_categoricas()
    af = m_incidencias(ti)
    ob = m_observacion_evento(ev)
    hd = m_hecho_demanda(hdem)
    ho = m_hecho_oferta(hof, vutm, vi, hdem)
    hm = m_hecho_movilidad(aero, tr)
    validar(ti, af, hd, ho, hm, ob)
    cal = pd.DataFrame(CALIDAD)
    cal.to_csv(VAL / "informe_calidad.csv", index=False, sep=";")
    pd.set_option("display.width", 220, "display.max_colwidth", 120, "display.max_rows", 200)
    print(cal.to_string(index=False))
    print("\nFicheros generados en", OUT)
    for p in sorted(OUT.rglob("*.csv")):
        print(f"  {str(p.relative_to(OUT)):45} {sum(1 for _ in open(p, encoding='utf-8')) - 1:6} filas")
