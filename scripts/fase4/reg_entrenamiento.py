#!/usr/bin/env python3
"""Iteración 5 · B1 — Réplica de la tabla calculada Reg_Entrenamiento (modelo/tablas_calculadas.dax) con DuckDB.

Reconstruye brz_Gasto_Ica (bg) y brz_Ingreso_Ica (bi) desde datos_ica/ con la misma réplica del ETL de las fases 1 y 2,
y aplica las reglas de la tabla DAX:
  grano       UE × mes, solo hasta el corte; filas con Devengado > 0 y PIM no vacío
  Devengado   devengado de la UE en el mes                                       (Y)
  Recaudado   recaudado de la UE en el mes (0 si no hay)
  Recaudado_t1 recaudado del mes anterior (0 si no hay)
  PIM, PIA    marco anual de la UE en el año (semiaditivo: el mismo en los 12 meses)
  RatioInversion PIM de proyectos (CUI_KEY <> SIN_CUI) / PIM (0 si no hay)
  FuncionPrincipal / FuentePrincipal  nombre (de la dimensión) con mayor PIM de la UE en el año; empate → el mayor
  NivelGobierno  R / M (Dim_Entidad_UE)       Mes  "01"…"12"
Escribe fase4/reg_entrenamiento.csv (las filas) y fase4/totales_esperados_pred.csv (filas, sumas y conteos que
compara fase4/consultas_validacion_pred.dax). Además fase4/serie_mensual.csv: [Devengado Total] de Ica por mes, la
misma serie que pronostican los visuales V1 y V2 sin filtros (la usa el contraste ETS de regresion_devengado.py).

Uso: powershell -ExecutionPolicy Bypass -File scripts\\fase4\\run.ps1 reg_entrenamiento.py
"""
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "fase2"))
import totales_esperados_modelo as tm  # noqa: E402

RAIZ = tm.RAIZ
SALIDA = RAIZ / "fase4" / "reg_entrenamiento.csv"
TOTALES = RAIZ / "fase4" / "totales_esperados_pred.csv"
SERIE = RAIZ / "fase4" / "serie_mensual.csv"      # devengado total de Ica por mes = la serie de V1 y V2 sin filtros
COLUMNAS = ["SEC_EJEC", "NivelGobierno", "FechaMes", "Devengado", "Recaudado", "Recaudado_t1", "PIM", "PIA",
            "RatioInversion", "FuncionPrincipal", "FuentePrincipal", "Mes"]

SQL = """
WITH
-- Atributos de las dimensiones: el valor del año más reciente de cada llave (TOPN 1 por Anio + MAXX)
ult_cf AS (SELECT cf, max(anio) AS a FROM bg GROUP BY 1),
dim_funcion AS (SELECT bg.cf, max(bg.funcion_nombre) AS funcion_nombre
                FROM bg JOIN ult_cf u ON bg.cf = u.cf AND bg.anio = u.a GROUP BY 1),
ult_fr AS (SELECT fr, max(anio) AS a FROM bg GROUP BY 1),
dim_fuente AS (SELECT bg.fr, max(bg.fuente_nombre) AS fuente_nombre
               FROM bg JOIN ult_fr u ON bg.fr = u.fr AND bg.anio = u.a GROUP BY 1),
ult_ue AS (SELECT sec, max(anio) AS a FROM bg GROUP BY 1),
dim_ue AS (SELECT bg.sec, left(max(bg.nivel), 1) AS nivel FROM bg JOIN ult_ue u ON bg.sec = u.sec AND bg.anio = u.a GROUP BY 1),
-- Y: devengado por UE y mes
dev AS (SELECT sec, anio, mes, sum(dev) AS devengado FROM bg WHERE tipo = 'Ejecución' GROUP BY ALL),
-- Marco anual por UE y año
marco AS (SELECT sec, anio, sum(pim) AS pim, sum(pia) AS pia,
                 sum(pim) FILTER (WHERE cui_key <> 'SIN_CUI') AS pim_proy
          FROM bg WHERE tipo = 'Marco anual' GROUP BY ALL),
-- Función y fuente con mayor PIM de la UE en el año
pim_f AS (SELECT bg.sec, bg.anio, d.funcion_nombre AS nom, sum(bg.pim) AS v
          FROM bg JOIN dim_funcion d USING (cf) WHERE tipo = 'Marco anual' GROUP BY ALL),
top_f AS (SELECT sec, anio, max(nom) AS nom FROM (
              SELECT *, rank() OVER (PARTITION BY sec, anio ORDER BY v DESC) AS r FROM pim_f) WHERE r = 1 GROUP BY ALL),
pim_s AS (SELECT bg.sec, bg.anio, d.fuente_nombre AS nom, sum(bg.pim) AS v
          FROM bg JOIN dim_fuente d USING (fr) WHERE tipo = 'Marco anual' GROUP BY ALL),
top_s AS (SELECT sec, anio, max(nom) AS nom FROM (
              SELECT *, rank() OVER (PARTITION BY sec, anio ORDER BY v DESC) AS r FROM pim_s) WHERE r = 1 GROUP BY ALL),
rec AS (SELECT sec, anio, mes, sum(rec) AS rec FROM bi GROUP BY ALL)
SELECT d.sec AS SEC_EJEC, ue.nivel AS NivelGobierno, make_date(d.anio, d.mes, 1) AS FechaMes,
       d.devengado AS Devengado,
       coalesce(r0.rec, 0) AS Recaudado,
       coalesce(r1.rec, 0) AS Recaudado_t1,
       m.pim AS PIM, m.pia AS PIA,
       CASE WHEN m.pim = 0 OR m.pim IS NULL THEN 0 ELSE coalesce(m.pim_proy, 0) / m.pim END AS RatioInversion,
       tf.nom AS FuncionPrincipal, ts.nom AS FuentePrincipal,
       lpad(d.mes::VARCHAR, 2, '0') AS Mes
FROM dev d
JOIN dim_ue ue USING (sec)
LEFT JOIN marco m ON m.sec = d.sec AND m.anio = d.anio
LEFT JOIN rec r0 ON r0.sec = d.sec AND r0.anio = d.anio AND r0.mes = d.mes
LEFT JOIN rec r1 ON r1.sec = d.sec
                AND r1.anio = (CASE WHEN d.mes = 1 THEN d.anio - 1 ELSE d.anio END)
                AND r1.mes = (CASE WHEN d.mes = 1 THEN 12 ELSE d.mes - 1 END)
LEFT JOIN top_f tf ON tf.sec = d.sec AND tf.anio = d.anio
LEFT JOIN top_s ts ON ts.sec = d.sec AND ts.anio = d.anio
WHERE d.devengado > 0 AND m.pim IS NOT NULL
ORDER BY FechaMes, SEC_EJEC
"""


def totales(df, serie):
    """Lo mismo que calcula fase4/consultas_validacion_pred.dax. prueba = número de la consulta; indicador = columna."""
    filas = []

    def add(prueba, indicador, valor, detalle=""):
        filas.append({"prueba": prueba, "detalle": detalle, "indicador": indicador,
                      "valor": round(float(valor), 4) if isinstance(valor, float) else valor})
    # 1. Resumen de la tabla
    add(1, "Filas", len(df))
    add(1, "UE distintas", df["SEC_EJEC"].nunique())
    add(1, "Meses distintos", df["FechaMes"].nunique())
    add(1, "Primer mes", df["FechaMes"].min())
    add(1, "Último mes", df["FechaMes"].max())
    for c in ("Devengado", "Recaudado", "Recaudado_t1", "PIM", "PIA", "RatioInversion"):
        add(1, f"Suma {c}", float(df[c].sum()))
    for c in ("NivelGobierno", "FuncionPrincipal", "FuentePrincipal", "Mes"):
        add(1, f"Distintos {c}", df[c].nunique())
        add(1, f"Vacíos {c}", int(df[c].isna().sum()))
    # 2. Filas por categoría (detecta diferencias en la función o fuente principal)
    for c in ("NivelGobierno", "FuncionPrincipal", "FuentePrincipal"):
        for v, n in sorted(df[c].value_counts().items()):
            add(2, "Filas", int(n), f"{c} = {v}")
    # 3. Por año
    anio = df["FechaMes"].str[:4]
    for a, g in df.groupby(anio):
        for c in ("Devengado", "Recaudado", "Recaudado_t1", "PIM", "RatioInversion"):
            add(3, f"Suma {c}", float(g[c].sum()), a)
        add(3, "Filas", len(g), a)
    # 4. Real de los 3 meses de la prueba del ETS (medida Real Backtest ETS)
    for _, r in serie.tail(3).iterrows():
        add(4, "Real Backtest ETS", float(r["Devengado"]), r["FechaMes"])
    return pd.DataFrame(filas)


def main():
    if not (tm.te.DATOS_ICA / "manifiesto.csv").exists():
        print("Falta datos_ica/ (corra primero scripts\\fase1\\run.ps1)")
        return 1
    con, *_ = tm.construir()
    df = con.execute(SQL).df()
    assert list(df.columns) == COLUMNAS, df.columns
    assert not df.duplicated(["SEC_EJEC", "FechaMes"]).any(), "grano UE × mes repetido"
    assert df["FechaMes"].max() <= pd.Timestamp(tm.te.ANIO_CORTE, tm.te.MES_CORTE, 1), "hay meses después del corte"
    # Control: el devengado de la tabla no puede pasar del devengado total del modelo
    total = con.execute("SELECT sum(dev) FROM bg").fetchone()[0]
    neg, n_neg = con.execute("""SELECT sum(d), count(*) FROM (SELECT sec, anio, mes, sum(dev) AS d FROM bg
                                WHERE tipo = 'Ejecución' GROUP BY ALL) WHERE d <= 0""").fetchone()
    print(f"Devengado en Reg_Entrenamiento: {df['Devengado'].sum():,.2f} de {total:,.2f} del modelo "
          f"({df['Devengado'].sum() / total:.4%}). Puede pasar de 100 %: quedan fuera {n_neg} UE-mes con devengado "
          f"<= 0 (reversiones, suman {neg or 0:,.2f}) y los UE-mes sin PIM.")
    df["FechaMes"] = df["FechaMes"].dt.strftime("%Y-%m-%d")
    SALIDA.parent.mkdir(exist_ok=True)
    df.to_csv(SALIDA, index=False, encoding="utf-8")
    serie = con.execute("""SELECT make_date(anio, mes, 1) AS FechaMes, sum(dev) AS Devengado FROM bg
                           WHERE tipo = 'Ejecución' GROUP BY ALL ORDER BY 1""").df()
    serie["FechaMes"] = serie["FechaMes"].dt.strftime("%Y-%m-%d")
    serie.to_csv(SERIE, index=False, encoding="utf-8")
    t = totales(df, serie)
    t.to_csv(TOTALES, index=False, encoding="utf-8")
    print(t.to_string(index=False))
    print(f"-> {SALIDA.relative_to(RAIZ)} ({len(df):,} filas), {TOTALES.relative_to(RAIZ)} y "
          f"{SERIE.relative_to(RAIZ)} ({len(serie)} meses)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
