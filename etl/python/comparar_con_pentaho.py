#!/usr/bin/env python3
"""
Compara las salidas de Pentaho (datos/clean) con las de referencia en Python (datos/clean_python).
Uso:  python3 comparar_con_pentaho.py [dir_pentaho] [dir_python]
Para cada fichero: nº de filas, columnas y diferencias numéricas por columna (tolerancia 0.01).
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PDI = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "datos" / "clean"
PY = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parents[1] / "datos" / "clean_python"
CLAVES = {"dim_tiempo": ["id_tiempo"], "dim_ciudad": ["codigo_ine"], "dim_evento": ["id_evento"], "dim_incidencia": ["id_incidencia"],
          "dim_procedencia": ["id_procedencia"], "dim_tipo_alojamiento": ["id_tipo_alojamiento"],
          "dim_medio_transporte": ["id_medio_transporte"],
          "hecho_demanda_hotelera": ["id_tiempo", "codigo_ine", "id_procedencia"],
          "hecho_oferta_alojamiento": ["id_tiempo", "codigo_ine", "id_tipo_alojamiento"],
          "hecho_movilidad": ["id_tiempo", "codigo_ine", "id_medio_transporte"],
          "observacion_evento": ["id_evento", "codigo_ine", "periodo"],
          "afectacion_incidencia": ["id_incidencia", "codigo_ine", "id_tiempo"],
          "stg_vut_gva": ["signatura"], "stg_vut_gva_mensual": ["codigo_ine", "anio", "mes"],
          "validacion_grado_ocupacion": ["id_tiempo", "codigo_ine"],
          "huecos_series": ["hecho", "codigo_ine", "categoria", "id_tiempo"],
          "outliers_detectados": ["medida", "codigo_ine", "categoria", "id_tiempo"]}

ok = True
for f in sorted(list(PY.glob("*.csv")) + list((PY / "validacion").glob("*.csv"))):
    nombre = f.stem
    g = PDI / f.relative_to(PY)
    if nombre not in CLAVES:
        continue
    if not g.exists():
        print(f"[FALTA]  {f.name} no existe en {PDI}")
        ok = False
        continue
    a = pd.read_csv(f, sep=";", dtype=str, keep_default_na=False)
    b = pd.read_csv(g, sep=";", dtype=str, keep_default_na=False)
    msg = []
    if len(a) != len(b):
        msg.append(f"filas python={len(a)} pentaho={len(b)}")
    if list(a.columns) != list(b.columns):
        msg.append(f"columnas distintas: {set(a.columns) ^ set(b.columns)}")
    k = CLAVES[nombre]
    if not msg:
        m = a.merge(b, on=k, suffixes=("_py", "_pdi"))
        for c in a.columns:
            if c in k:
                continue
            x, y = m[f"{c}_py"], m[f"{c}_pdi"]
            xn, yn = pd.to_numeric(x, errors="coerce"), pd.to_numeric(y, errors="coerce")
            if xn.notna().any() or yn.notna().any():
                d = ((xn - yn).abs() > 0.01) | (xn.isna() != yn.isna())
            else:
                d = x.str.strip() != y.str.strip()
            if d.sum():
                msg.append(f"{c}: {int(d.sum())} filas distintas")
    print(f"[{'OK ' if not msg else 'DIF'}]   {f.name:32} " + ("; ".join(msg) if msg else f"{len(a)} filas idénticas"))
    ok &= not msg
print("\nResultado:", "las dos implementaciones coinciden" if ok else "hay diferencias (ver arriba; algunas son esperables, ver README)")
