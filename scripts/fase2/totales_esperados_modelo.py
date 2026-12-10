#!/usr/bin/env python3
"""Iteración 3 · T5 — Valores que deben dar las medidas del modelo, calculados con DuckDB desde datos_ica/.

Reutiliza la réplica del ETL de scripts/fase1/totales_esperados.py (mismo filtro, unpivot, marco anual y corte
pCorteManual) para reconstruir brz_Gasto_Ica, brz_Ingreso_Ica y brz_Proyectos_PI, y sobre ellas aplica las reglas
de modelo/tablas_calculadas.dax y modelo/medidas.dax. Escribe fase2/totales_esperados_modelo.csv.
Cada fila tiene el número de prueba de fase2/consultas_validacion_modelo.dax.

Uso: powershell -ExecutionPolicy Bypass -File scripts\\fase2\\run.ps1
"""
import csv
import sys
from datetime import date
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fase1"))
import totales_esperados as te  # noqa: E402

RAIZ = te.RAIZ
SALIDA = RAIZ / "fase2" / "totales_esperados_modelo.csv"
SOCIALES = ("18", "20", "22", "23")                           # Dim_ClasificadorFuncional[EsFuncionSocial]
GRUPOS_P5 = {"FONCOMUN": "07", "FONCOR": "15", "Canon, sobrecanon, regalías y participaciones": "18"}
META_K4, BANDA = 0.45, 0.05


def dos(c):
    """fnUbigeo: solo dígitos, a 2 posiciones (se queda con las 2 últimas); vacío → se omite."""
    d = f"regexp_replace(coalesce({c}, ''), '[^0-9]', '', 'g')"
    return f"(CASE WHEN {d} = '' THEN '' ELSE right('00' || {d}, 2) END)"


def llaves(dep="DEPARTAMENTO_EJECUTORA", prov="PROVINCIA_EJECUTORA", dist="DISTRITO_EJECUTORA"):
    return f"{dos(dep)} || {dos(prov)} || {dos(dist)} AS ubigeo, FUENTE_FINANCIAMIENTO || '|' || RUBRO AS fr"


def construir():
    """Reconstruye brz_Gasto_Ica (tabla bg) y brz_Ingreso_Ica (tabla bi) en DuckDB desde datos_ica/.
    La reutiliza scripts/fase4/reg_entrenamiento.py."""
    te.DATOS = te.DATOS_ICA          # misma lógica, pero leyendo la copia filtrada de Ica
    con = duckdb.connect()
    res, ue, control = {}, {"F1": set(), "F2": set()}, {}
    print("Reconstruyendo las brz_* desde datos_ica…", flush=True)
    te.procesar_mef(con, "F1", "F1_Gasto", "pMapaGasto", True, res, ue, control, acumular=True)
    te.procesar_mef(con, "F2", "F2_Ingreso", "pMapaIngreso", False, res, ue, control, acumular=True)
    te.procesar_f3(con, control)

    # brz_Gasto_Ica: filas de ejecución (devengado) + filas de marco anual (PIA/PIM), con las llaves del modelo
    cui = ("CASE WHEN TIPO_ACT_PROY = 'PROYECTO' AND PRODUCTO_PROYECTO <> '' THEN "
           "(CASE WHEN length(PRODUCTO_PROYECTO) < 7 THEN lpad(PRODUCTO_PROYECTO, 7, '0') ELSE PRODUCTO_PROYECTO END) "
           "ELSE 'SIN_CUI' END AS cui_key")
    # nivel, funcion_nombre y fuente_nombre: atributos de las dimensiones (los usa la fase 4)
    comunes = (f"anio, SEC_EJEC AS sec, {llaves()}, FUNCION AS funcion, RUBRO AS rubro, "
               f"FUNCION || '|' || DIVISION_FUNCIONAL || '|' || GRUPO_FUNCIONAL AS cf, {cui}, "
               "NIVEL_GOBIERNO AS nivel, FUNCION_NOMBRE AS funcion_nombre, FUENTE_FINANCIAMIENTO_NOMBRE AS fuente_nombre")
    con.execute(f"""CREATE TABLE bg AS
        SELECT {comunes}, mes, monto AS dev, NULL::DOUBLE AS pia, NULL::DOUBLE AS pim, 'Ejecución' AS tipo FROM F1_ejec
        UNION ALL
        SELECT {comunes}, NULL AS mes, NULL AS dev, pia, pim, 'Marco anual' FROM F1_marco""")
    con.execute(f"CREATE TABLE bi AS SELECT anio, mes, SEC_EJEC AS sec, {llaves()}, RUBRO AS rubro, monto AS rec FROM F2_ejec")
    return con, res, ue, control


def main():
    if not (te.DATOS_ICA / "manifiesto.csv").exists():
        print("Falta datos_ica/ (corra primero scripts\\fase1\\run.ps1)")
        return 1
    con, res, ue, control = construir()

    filas = []

    def add(prueba, indicador, valor, anio="", detalle=""):
        filas.append({"prueba": prueba, "anio": anio, "detalle": detalle, "indicador": indicador,
                      "valor": round(valor, 4) if isinstance(valor, float) else valor})

    def uno(sql):
        return con.execute(sql).fetchone()[0]

    anios = [a for (a,) in con.execute("SELECT DISTINCT anio FROM bg ORDER BY 1").fetchall()]
    dev = dict(con.execute("SELECT anio, sum(dev) FROM bg GROUP BY 1").fetchall())
    pim = dict(con.execute("SELECT anio, sum(pim) FROM bg GROUP BY 1").fetchall())
    rec = dict(con.execute("SELECT anio, sum(rec) FROM bi GROUP BY 1").fetchall())

    # 1 y 2. Devengado, PIM y avance por año (el PIM de cada mes = PIM del año: semiaditivo)
    for a in anios:
        add("1", "Devengado Total", dev[a], a)
        add("1", "PIM Vigente", pim[a], a)
        add("1", "% Avance Ejecución", dev[a] / pim[a], a)
        add("2", "PIM Vigente del año", pim[a], a)
        add("2", "PIM Vigente mínimo entre los 12 meses", pim[a], a)
        add("2", "PIM Vigente máximo entre los 12 meses", pim[a], a)

    # 3. Integridad referencial: ninguna fila de un hecho sin pareja (las dimensiones salen de las mismas brz_*)
    for hecho, dims in (("Fact_GastoDevengado", ("Dim_Calendario", "Dim_Entidad_UE", "Dim_Ubigeo", "Dim_FuenteRubro",
                                                 "Dim_ClasificadorFuncional", "Dim_Proyecto")),
                        ("Fact_IngresoRecaudado", ("Dim_Calendario", "Dim_Entidad_UE", "Dim_Ubigeo", "Dim_FuenteRubro"))):
        for d in dims:
            add("3", "filas sin pareja", 0, detalle=f"{hecho} → {d}")

    # 4. Filas de cada tabla del modelo
    add("4", "filas", uno("SELECT count(*) FROM bg"), detalle="Fact_GastoDevengado")
    add("4", "filas", uno("SELECT count(*) FROM bi"), detalle="Fact_IngresoRecaudado")
    add("4", "filas", (date(2027, 12, 31) - date(2021, 1, 1)).days + 1, detalle="Dim_Calendario")
    add("4", "filas", uno("SELECT count(*) FROM (SELECT sec FROM bg UNION SELECT sec FROM bi)"), detalle="Dim_Entidad_UE")
    add("4", "filas", uno("SELECT count(*) FROM (SELECT ubigeo FROM bg UNION SELECT ubigeo FROM bi)"), detalle="Dim_Ubigeo")
    add("4", "filas", uno("SELECT count(DISTINCT cf) FROM bg"), detalle="Dim_ClasificadorFuncional")
    add("4", "filas", uno("SELECT count(*) FROM (SELECT fr FROM bg UNION SELECT fr FROM bi)"), detalle="Dim_FuenteRubro")
    add("4", "filas", uno("SELECT count(DISTINCT cui_key) FROM bg"), detalle="Dim_Proyecto")

    # 5. Inteligencia de tiempo al corte
    a_c, m_c = te.ANIO_CORTE, te.MES_CORTE
    add("5", "Devengado YTD a set-2026 (año 2026)", dev[a_c], a_c)
    d25, d24 = dev[a_c - 1], dev[a_c - 2]
    add("5", "Variación Interanual % (YoY) 2025 vs 2024", (d25 - d24) / d24, a_c - 1)
    sply = uno(f"SELECT sum(dev) FROM bg WHERE anio = {a_c - 1} AND mes <= {m_c}")
    add("5", "Devengado SPLY YTD (2025 ene–set)", sply, a_c)
    add("5", "Variación Interanual % (YoY) 2026 vs 2025 (ene–set)", (dev[a_c] - sply) / sply, a_c)
    pm3 = uno(f"SELECT sum(dev) / 3 FROM bg WHERE anio = {a_c} AND mes BETWEEN {m_c - 2} AND {m_c}")
    add("5", "Promedio Móvil 3 Meses (último mes: set-2026)", pm3, a_c)

    # 6. Cobertura ingreso/gasto por año (los dos hechos ya están cortados en set-2026)
    for a in anios:
        add("6", "Recaudación Total", rec[a], a)
        add("6", "Ratio Cobertura Ingreso/Gasto", rec[a] / dev[a], a)

    # 7. Dim_Proyecto (D4): CUI del gasto, último archivo de F3 por CUI, costo = MAX, acumulado = SUMA de EJECUCION_TOTAL
    n_cui, costo, acum = con.execute("""
        WITH k AS (SELECT DISTINCT cui_key AS cui FROM bg WHERE cui_key <> 'SIN_CUI'),
             u AS (SELECT p.cui, max(p.anio) AS am FROM p JOIN k USING (cui) GROUP BY 1),
             f AS (SELECT u.cui, max(p.costo) AS c, sum(p.ejec) AS e FROM u JOIN p ON p.cui = u.cui AND p.anio = u.am GROUP BY 1)
        SELECT (SELECT count(*) FROM k), sum(c), sum(e) FROM f""").fetchone()
    add("7", "CUI (EsProyecto = verdadero)", n_cui)
    add("7", "Costo total: suma de CostoActualizado (MAX por CUI)", costo)
    add("7", "Devengado acumulado: suma de DevengadoAcumulado", acum)
    add("7", "CUI con datos en F3", uno("SELECT count(DISTINCT cui_key) FROM bg JOIN p ON p.cui = bg.cui_key"))
    for a, d, pm in con.execute("""SELECT anio, sum(dev), sum(pim) FROM bg WHERE cui_key <> 'SIN_CUI'
                                   GROUP BY 1 ORDER BY 1""").fetchall():
        add("7", "% Ejecución Proyectos de Inversión", d / pm, a)
    d_all, p_all = con.execute("SELECT sum(dev), sum(pim) FROM bg WHERE cui_key <> 'SIN_CUI'").fetchone()
    add("7", "% Ejecución Proyectos de Inversión (todos los años juntos)", d_all / p_all)

    # 8. K4 = gasto social / gasto total, por año, y su estado frente a la meta (45 %)
    soc = dict(con.execute(f"SELECT anio, sum(dev) FROM bg WHERE funcion IN {SOCIALES} GROUP BY 1").fetchall())
    for a in anios:
        k4 = soc[a] / dev[a]
        add("8", "% Gasto Social", k4, a)
        add("8", "Estado K4", 1 if k4 >= META_K4 else (0 if k4 >= META_K4 - BANDA else -1), a)

    # 9. P5: participación de las transferencias (D5) en el devengado
    tot = sum(dev.values())
    for grupo, rubro in GRUPOS_P5.items():
        g = dict(con.execute(f"SELECT anio, sum(dev) FROM bg WHERE rubro = '{rubro}' GROUP BY 1").fetchall())
        add("9", "participación en el devengado", sum(g.values()) / tot, detalle=grupo)
        for a in anios:
            add("9", "participación en el devengado", (g.get(a) or 0) / dev[a], a, grupo)

    # Control: el devengado por año debe ser el mismo que calculó la Iteración 2 desde los CSV nacionales
    previo = RAIZ / "fase1" / "totales_esperados.csv"
    with previo.open(encoding="utf-8-sig") as fh:
        f1 = {int(r["anio"]): float(r["valor"]) for r in csv.DictReader(fh)
              if r["indicador"] == "Devengado (suma, hasta el corte)"}
    malos = [a for a in anios if abs(f1[a] - dev[a]) > 0.01]
    print("Control contra fase1/totales_esperados.csv: " + ("cuadra." if not malos else f"NO cuadra en {malos}"))

    SALIDA.parent.mkdir(exist_ok=True)
    with SALIDA.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=["prueba", "anio", "detalle", "indicador", "valor"])
        w.writeheader()
        w.writerows(filas)
    print(f"-> {SALIDA.relative_to(RAIZ)} ({len(filas)} filas)")
    return 1 if malos else 0


if __name__ == "__main__":
    sys.exit(main())
