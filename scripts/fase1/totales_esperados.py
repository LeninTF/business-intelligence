#!/usr/bin/env python3
"""Iteración 2 · T5 — Totales que Power BI debería mostrar, calculados con DuckDB desde los CSV NACIONALES.

Replica en SQL la lógica de scripts/fase1/etl.pq (mismo filtro de Ica, mismos mapas, unpivot, marco anual
con fnUltimoNoCero y el mismo corte pCorteManual) y escribe fase1/totales_esperados.csv.
También comprueba que datos_ica/manifiesto.csv cuadra con los CSV nacionales.
Las consultas fase1/consultas_validacion.dax devuelven los mismos indicadores dentro de Power BI.

Uso: powershell -ExecutionPolicy Bypass -File scripts\\fase1\\run.ps1 totales_esperados.py
"""
import csv
import re
import sys
from decimal import Decimal
from pathlib import Path

import duckdb

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from extraer_ica import DATOS, RAIZ, SALIDA as DATOS_ICA, condiciones, leer, lit, q  # noqa: E402
from fase0 import mes_desde_nombre  # noqa: E402  (extraer_ica ya agregó scripts/fase0 al path)

ETL = (AQUI / "etl.pq").read_text(encoding="utf-8")
SALIDA = RAIZ / "fase1" / "totales_esperados.csv"


def bloque(nombre):
    m = re.search(rf"shared {nombre} =(.*?);\n", ETL, re.S)
    assert m, f"no encuentro {nombre} en etl.pq"
    return m.group(1)


def claves(mapa):
    """Nombres FÍSICOS de las claves del mapa, en el mismo orden que en etl.pq."""
    cuerpo = re.search(r"Claves\s*=\s*\[(.*?)\]", bloque(mapa), re.S).group(1)
    return re.findall(r'\w+\s*=\s*"([A-Z0-9_]+)"', cuerpo)


def valor(mapa, clave):
    m = re.search(rf'\b{clave}\s*=\s*"([^"]*)"', bloque(mapa))
    return m.group(1) if m else None


CORTE = valor("pCorteManual", "pCorteManual") or re.search(r'pCorteManual = "([^"]*)"', ETL).group(1)
ANIO_CORTE, MES_CORTE = int(CORTE[:4]), int(CORTE[5:7])
PREFIJO_MONTOS = re.search(r'pPrefijoMontos = "([^"]*)"', ETL).group(1)


def nnum(expr):
    """fnANumero: texto → número (punto decimal); vacío o no numérico → NULL."""
    return f"TRY_CAST(NULLIF(trim({expr}), '') AS DOUBLE)"


def guardar(con, origen, destino, anio, where="true"):
    """Acumula una tabla temporal del año en una tabla persistente (la usa scripts/fase2)."""
    con.execute(f"CREATE TABLE IF NOT EXISTS {destino} AS SELECT {anio} AS anio, * FROM {origen} WHERE false")
    con.execute(f"INSERT INTO {destino} SELECT {anio}, * FROM {origen} WHERE {where}")


def procesar_mef(con, ds, carpeta, mapa, con_marco, res, ue_sets, control, acumular=False):
    keys = claves(mapa)
    prefijo = valor(mapa, "PrefijoMensual")
    for ruta in sorted((DATOS / carpeta).glob("*.csv")):
        anio = int(ruta.name[:4])
        src = leer(ruta)
        cols = [d[0] for d in con.execute(f"SELECT * FROM {src} LIMIT 0").description]
        _, final = condiciones(cols, True)
        print(f"  {ds} {ruta.name}", flush=True)
        con.execute(f"CREATE OR REPLACE TEMP TABLE f AS SELECT row_number() OVER () AS rn, * FROM {src} WHERE {final}")
        anual = f"{prefijo}_ANUAL"
        control[ruta.name] = con.execute(
            f"SELECT count(*), sum(TRY_CAST({q('MONTO_PIM')} AS DECIMAL(38,6))), sum(TRY_CAST({q(anual)} AS DECIMAL(38,6))) FROM f").fetchone()
        # Table.Distinct (fnStgMef): duplicados exactos
        dups = con.execute("SELECT count(*) - (SELECT count(*) FROM (SELECT DISTINCT * EXCLUDE rn FROM f)) FROM f").fetchone()[0]
        if dups:
            con.execute("CREATE OR REPLACE TEMP TABLE f AS SELECT row_number() OVER () AS rn, * FROM (SELECT DISTINCT * EXCLUDE rn FROM f)")
        # Limpio: llaves sin espacios
        con.execute("CREATE OR REPLACE TEMP TABLE g AS SELECT * REPLACE ("
                    + ", ".join(f"trim(coalesce({q(k)}, '')) AS {q(k)}" for k in keys) + ") FROM f")
        meses = {c: mes_desde_nombre(c, prefijo) for c in cols if mes_desde_nombre(c, prefijo)}
        assert len(meses) == 12, f"{ruta.name}: {len(meses)} columnas mensuales"
        kl = ", ".join(q(k) for k in keys)
        caso = "CASE col " + " ".join(f"WHEN {lit(c)} THEN {m}" for c, m in meses.items()) + " END"
        # Ejecución: unpivot de 12 columnas, sin ceros/nulos, agregada por claves × mes, cortada en pCorteManual
        con.execute(f"""CREATE OR REPLACE TEMP TABLE e AS
            SELECT {kl}, mes, sum(m) AS monto FROM (
                SELECT {kl}, {caso} AS mes, {nnum('v')} AS m
                FROM (UNPIVOT (SELECT {kl}, {', '.join(q(c) for c in meses)} FROM g) ON {', '.join(q(c) for c in meses)}
                      INTO NAME col VALUE v))
            WHERE m IS NOT NULL AND m <> 0 GROUP BY ALL""")
        cond_corte = f"(mes <= {MES_CORTE})" if anio == ANIO_CORTE else ("false" if anio > ANIO_CORTE else "true")
        n_ejec, monto = con.execute(f"SELECT count(*), sum(monto) FROM e WHERE {cond_corte}").fetchone()
        r = res.setdefault((ds, anio), {})
        r.update(filas_ejecucion=n_ejec, monto=monto or 0.0)
        if acumular:
            guardar(con, "e", f"{ds}_ejec", anio, cond_corte)
        if ds == "F2":
            for mes, tot in con.execute(f"SELECT mes, sum(monto) FROM e WHERE {cond_corte} GROUP BY 1 ORDER BY 1").fetchall():
                r[f"mes_{mes:02d}"] = tot
        ue_sets[ds] |= set(con.execute(f"SELECT DISTINCT NIVEL_GOBIERNO, SEC_EJEC FROM e WHERE {cond_corte}").fetchall())
        if con_marco and anio <= ANIO_CORTE:
            # Marco anual: valor no cero por línea (todas las columnas que no son montos) y suma por claves
            det = ", ".join(q(c) for c in cols if not c.startswith(PREFIJO_MONTOS))
            pia, pim = valor(mapa, "PIA"), valor(mapa, "PIM")
            con.execute(f"""CREATE OR REPLACE TEMP TABLE mk AS
                SELECT {kl}, sum(coalesce(pia, 0)) AS pia, sum(coalesce(pim, 0)) AS pim FROM (
                    SELECT {det},
                        arg_min(pia_n, rn) FILTER (WHERE pia_n <> 0) AS pia,
                        arg_min(pim_n, rn) FILTER (WHERE pim_n <> 0) AS pim
                    FROM (SELECT *, {nnum(q(pia))} AS pia_n, {nnum(q(pim))} AS pim_n FROM g) GROUP BY ALL)
                GROUP BY ALL HAVING sum(coalesce(pia, 0)) <> 0 OR sum(coalesce(pim, 0)) <> 0""")
            r.update(zip(["filas_marco", "pia", "pim"], con.execute("SELECT count(*), sum(pia), sum(pim) FROM mk").fetchone()))
            if acumular:
                guardar(con, "mk", f"{ds}_marco", anio)
            ue_sets[ds] |= set(con.execute("SELECT DISTINCT NIVEL_GOBIERNO, SEC_EJEC FROM mk").fetchall())


def procesar_f3(con, control):
    m = "pMapaPI"
    cui, sec, costo, pim, dev, ejec = (valor(m, k) for k in ("CUI", "SEC_EJEC", "COSTO_ACTUALIZADO", "PIM", "DEVENGADO_ANIO", "EJECUCION_TOTAL"))
    con.execute("CREATE OR REPLACE TEMP TABLE p (anio INT, cui VARCHAR, sec VARCHAR, costo DOUBLE, pim DOUBLE, dev DOUBLE, ejec DOUBLE)")
    for ruta in sorted((DATOS / "F3_Proyectos").glob("*.csv")):
        src = leer(ruta)
        cols = [d[0] for d in con.execute(f"SELECT * FROM {src} LIMIT 0").description]
        _, final = condiciones(cols, False)
        print(f"  F3 {ruta.name}", flush=True)
        control[ruta.name] = con.execute(
            f"SELECT count(*), sum(TRY_CAST({q('MONTO_PIM')} AS DECIMAL(38,6))), sum(TRY_CAST({q('MONTO_DEVENGADO_ANO_EJE')} AS DECIMAL(38,6))) "
            f"FROM {src} WHERE {final}").fetchone()
        c = f"trim(coalesce({q(cui)}, ''))"
        con.execute(f"""INSERT INTO p SELECT {int(ruta.name[:4])},
                CASE WHEN length({c}) < 7 THEN lpad({c}, 7, '0') ELSE {c} END,
                trim(coalesce({q(sec)}, '')), {nnum(q(costo))}, {nnum(q(pim))}, {nnum(q(dev))}, {nnum(q(ejec))}
            FROM {src} WHERE {final}""")
    con.execute("DELETE FROM p WHERE cui = '0000000'")


def main():
    con = duckdb.connect()
    con.execute("SET memory_limit = '4GB'")
    res, ue_sets, control = {}, {"F1": set(), "F2": set()}, {}
    print("Calculando desde los CSV nacionales…", flush=True)
    procesar_mef(con, "F1", "F1_Gasto", "pMapaGasto", True, res, ue_sets, control)
    procesar_mef(con, "F2", "F2_Ingreso", "pMapaIngreso", False, res, ue_sets, control)
    procesar_f3(con, control)

    filas = []

    def add(seccion, tabla, indicador, valor_, anio="", mes="", nivel=""):
        if isinstance(valor_, float):
            valor_ = round(valor_, 2)
        filas.append({"seccion": seccion, "tabla": tabla, "anio": anio, "mes": mes, "nivel": nivel,
                      "indicador": indicador, "valor": valor_})

    f1 = {a: r for (ds, a), r in res.items() if ds == "F1"}
    f2 = {a: r for (ds, a), r in res.items() if ds == "F2"}
    n_ejec = sum(r["filas_ejecucion"] for r in f1.values())
    n_marco = sum(r.get("filas_marco", 0) for r in f1.values())
    add("1 Filas por tabla", "brz_Gasto_Ica", "filas", n_ejec + n_marco)
    add("1 Filas por tabla", "brz_Gasto_Ica", "filas TipoRegistro = Ejecución", n_ejec)
    add("1 Filas por tabla", "brz_Gasto_Ica", "filas TipoRegistro = Marco anual", n_marco)
    add("1 Filas por tabla", "brz_Ingreso_Ica", "filas", sum(r["filas_ejecucion"] for r in f2.values()))
    n_p = con.execute("SELECT count(*) FROM p").fetchone()[0]
    add("1 Filas por tabla", "brz_Proyectos_PI", "filas", n_p)
    for a in sorted(f1):
        r = f1[a]
        add("2 Gasto por año", "brz_Gasto_Ica", "filas", r["filas_ejecucion"] + r.get("filas_marco", 0), anio=a)
        add("2 Gasto por año", "brz_Gasto_Ica", "PIA (suma PIA_Anual)", r.get("pia", 0.0), anio=a)
        add("2 Gasto por año", "brz_Gasto_Ica", "PIM (suma PIM_Anual)", r.get("pim", 0.0), anio=a)
        add("2 Gasto por año", "brz_Gasto_Ica", "Devengado (suma, hasta el corte)", r["monto"], anio=a)
    for a in sorted(f2):
        for mes in range(1, 13):
            if f"mes_{mes:02d}" in f2[a]:
                add("3 Recaudado por año-mes", "brz_Ingreso_Ica", "Recaudado", f2[a][f"mes_{mes:02d}"], anio=a, mes=mes)
        add("3 Recaudado por año-mes", "brz_Ingreso_Ica", "Recaudado total del año", f2[a]["monto"], anio=a)
    for ds, tabla in (("F1", "brz_Gasto_Ica"), ("F2", "brz_Ingreso_Ica")):
        for nivel in sorted({n for n, _ in ue_sets[ds]}):
            add("4 UE por nivel", tabla, "UE distintas (SEC_EJEC)", len({s for n, s in ue_sets[ds] if n == nivel}), nivel=nivel)
        add("4 UE por nivel", tabla, "UE distintas (SEC_EJEC)", len({s for _, s in ue_sets[ds]}), nivel="Total")
    n_cui, costo, ejec_acum = con.execute("""WITH u AS (SELECT cui, max(anio) AS am FROM p GROUP BY 1)
        SELECT count(*), sum(c), sum(e) FROM (
            SELECT u.cui, max(p.costo) AS c, sum(p.ejec) AS e FROM u JOIN p ON p.cui = u.cui AND p.anio = u.am GROUP BY 1)""").fetchone()
    add("5 Proyectos", "brz_Proyectos_PI", "CUI distintos", n_cui)
    add("5 Proyectos", "brz_Proyectos_PI", "Costo: suma por CUI de MAX(COSTO_ACTUALIZADO) en su último archivo", costo or 0.0)
    add("5 Proyectos", "brz_Proyectos_PI", "Ejecución acumulada: suma por CUI de EJECUCION_TOTAL en su último archivo", ejec_acum or 0.0)
    for a, n, c, e, pm, d in con.execute("""SELECT anio, count(*), count(DISTINCT cui), sum(ejec), sum(pim), sum(dev)
                                            FROM p GROUP BY 1 ORDER BY 1""").fetchall():
        add("5 Proyectos", "brz_Proyectos_PI", "filas", n, anio=a)
        add("5 Proyectos", "brz_Proyectos_PI", "CUI distintos", c, anio=a)
        add("5 Proyectos", "brz_Proyectos_PI", "Ejecución total (suma EJECUCION_TOTAL)", e or 0.0, anio=a)
        add("5 Proyectos", "brz_Proyectos_PI", "PIM (suma)", pm or 0.0, anio=a)
        add("5 Proyectos", "brz_Proyectos_PI", "Devengado del año (suma DEVENGADO_ANIO)", d or 0.0, anio=a)

    SALIDA.parent.mkdir(exist_ok=True)
    with SALIDA.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["seccion", "tabla", "anio", "mes", "nivel", "indicador", "valor"])
        w.writeheader()
        w.writerows(filas)
    print(f"-> {SALIDA.relative_to(RAIZ)} ({len(filas)} filas). Corte usado: {CORTE}")

    # Control: el manifiesto de datos_ica debe coincidir con lo calculado desde los nacionales
    manif = DATOS_ICA / "manifiesto.csv"
    if not manif.exists():
        print("AVISO: no existe datos_ica/manifiesto.csv (corra primero extraer_ica.py)")
        return 1
    errores = 0
    with manif.open(encoding="utf-8") as fh:
        for m in csv.DictReader(fh):
            esperado = control.get(m["archivo"])
            obtenido = (int(m["filas_extraidas"]), Decimal(m["suma_pim_extraida"] or 0), Decimal(m["suma_monto_anual_extraida"] or 0))
            ok = esperado is not None and esperado[0] == obtenido[0] and Decimal(esperado[1] or 0) == obtenido[1] \
                and Decimal(esperado[2] or 0) == obtenido[2] and m["cuadra"] == "sí"
            errores += not ok
            if not ok:
                print(f"  NO CUADRA {m['archivo']}: nacional {esperado} vs manifiesto {obtenido}")
    print("Manifiesto vs CSV nacionales: " + ("los 18 archivos cuadran." if not errores else f"{errores} archivo(s) NO cuadran."))
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
