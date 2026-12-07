#!/usr/bin/env python3
"""Iteración 2 · T1 — Pre-extracción de Ica (fuera de Power Query).

Lee cada CSV nacional de datos/ en streaming (DuckDB) y escribe en datos_ica/<misma carpeta>/<mismo nombre>
solo las filas que pasan EXACTAMENTE el filtro que aplica Power Query:
  · F1 y F2 (fnStgMef):       fnEsIca(DEPARTAMENTO_EJECUTORA, DEPARTAMENTO_EJECUTORA_NOMBRE) y nivel R/M
  · F3 (prc_Proyectos):       fnEsIca(DEPARTAMENTO_EJECUTORA, null)   — la especificación no filtra nivel en F3
Copia fiel: todo como texto, mismas columnas y orden, UTF-8 sin BOM, coma, comillas dobles, encabezado en fila 1.
Escribe datos_ica/manifiesto.csv con filas y sumas de control (Power Query lo lee para el cuadro de calidad).

Uso (desde la raíz del repo):  powershell -ExecutionPolicy Bypass -File scripts\\fase1\\run.ps1
"""
import csv
import shutil
import sys
import time
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts" / "fase0"))
from fase0 import normalizar  # noqa: E402  (misma regla que fnNormalizarNombre)

DATOS = RAIZ / "datos"
SALIDA = RAIZ / "datos_ica"
COD_ICA = "11"          # pCodigoDepartamento
NIVELES = ("R", "M")    # pNivelesGobierno
# carpeta -> (dataset, ¿filtra nivel?, columna de monto anual para el control)
DATASETS = {
    "F1_Gasto": ("F1", True, "MONTO_DEVENGADO_ANUAL"),
    "F2_Ingreso": ("F2", True, "MONTO_RECAUDADO_ANUAL"),
    "F3_Proyectos": ("F3", False, "MONTO_DEVENGADO_ANO_EJE"),
}


def q(c):
    return '"' + c.replace('"', '""') + '"'


def lit(s):
    return "'" + str(s).replace("'", "''") + "'"


def leer(ruta: Path):
    # allow_quoted_nulls=false: un "" del archivo sigue siendo texto vacío (no NULL) y se escribe igual.
    return (f"read_csv({lit(ruta.as_posix())}, header=true, all_varchar=true, delim=',', quote='\"', "
            f"escape='\"', allow_quoted_nulls=false, encoding='utf-8')")


def sql_es_ica(codigo, nombre=None):
    """Copia de fnEsIca: dígitos del código empiezan en '11', o código/nombre = 'ICA'."""
    d = f"regexp_replace(upper(trim(coalesce({q(codigo)}, ''))), '[^0-9]', '', 'g')"
    partes = [f"({d} <> '' AND lpad(left({d}, 2), 2, '0') = '{COD_ICA}')",
              f"upper(trim(coalesce({q(codigo)}, ''))) = 'ICA'"]
    if nombre:
        partes.append(f"upper(trim(coalesce({q(nombre)}, ''))) = 'ICA'")
    return "(" + " OR ".join(partes) + ")"


def sql_nivel(col):
    """Copia de EnNivel en fnStgMef: primera letra de NIVEL_GOBIERNO en pNivelesGobierno."""
    return f"(left(upper(trim(coalesce({q(col)}, ''))), 1) IN {NIVELES})"


def condiciones(columnas, filtra_nivel):
    """Devuelve (condición UE en Ica, condición final) usando los nombres crudos del encabezado."""
    fis = {normalizar(c): c for c in columnas}
    ue = sql_es_ica(fis["DEPARTAMENTO_EJECUTORA"], fis.get("DEPARTAMENTO_EJECUTORA_NOMBRE") if filtra_nivel else None)
    final = f"({ue} AND {sql_nivel(fis['NIVEL_GOBIERNO'])})" if filtra_nivel else ue
    return ue, final


def num(c):
    return f"TRY_CAST({q(c)} AS DECIMAL(38, 6))"


def main():
    archivos = [(carpeta, p) for carpeta in DATASETS for p in sorted((DATOS / carpeta).glob("*.csv"))]
    if not archivos:
        sys.exit("ERROR: no hay CSV en datos/.")
    if SALIDA.exists():
        shutil.rmtree(SALIDA)
    con = duckdb.connect()
    con.execute("SET memory_limit = '4GB'")
    manifiesto = []
    t0 = time.time()
    for carpeta, ruta in archivos:
        ds, filtra_nivel, col_anual = DATASETS[carpeta]
        destino = SALIDA / carpeta / ruta.name
        destino.parent.mkdir(parents=True, exist_ok=True)
        fila = {"dataset": ds, "archivo": ruta.name, "columna_monto_anual": col_anual, "estado": "OK"}
        print(f"[{time.strftime('%H:%M:%S')}] {ds} {ruta.name}", flush=True)
        try:
            src = leer(ruta)
            columnas = [d[0] for d in con.execute(f"SELECT * FROM {src} LIMIT 0").description]
            ue, final = condiciones(columnas, filtra_nivel)
            # 1) Control sobre el CSV nacional
            fila["filas_origen"], fila["filas_ue_ica"], fila["filas_extraidas"], fila["suma_pim_origen"], \
                fila["suma_monto_anual_origen"] = con.execute(f"""SELECT count(*), count(*) FILTER (WHERE {ue}),
                    count(*) FILTER (WHERE {final}), sum({num('MONTO_PIM')}) FILTER (WHERE {final}),
                    sum({num(col_anual)}) FILTER (WHERE {final}) FROM {src}""").fetchone()
            # 2) Copia fiel de las filas de Ica (mismo orden de filas y columnas)
            tmp = destino.with_suffix(".tmp")
            con.execute(f"COPY (SELECT * FROM {src} WHERE {final}) TO {lit(tmp.as_posix())} "
                        f"(FORMAT csv, HEADER true, DELIMITER ',', QUOTE '\"', ESCAPE '\"', FORCE_QUOTE *)")
            tmp.replace(destino)
            # 3) Relectura del archivo escrito
            dst = leer(destino)
            cols_dst = [d[0] for d in con.execute(f"SELECT * FROM {dst} LIMIT 0").description]
            fila["filas_releidas"], fila["suma_pim_extraida"], fila["suma_monto_anual_extraida"] = con.execute(
                f"SELECT count(*), sum({num('MONTO_PIM')}), sum({num(col_anual)}) FROM {dst}").fetchone()
            cuadra = (cols_dst == columnas and fila["filas_releidas"] == fila["filas_extraidas"]
                      and fila["suma_pim_extraida"] == fila["suma_pim_origen"]
                      and fila["suma_monto_anual_extraida"] == fila["suma_monto_anual_origen"])
            fila["cuadra"] = "sí" if cuadra else "NO"
            if cols_dst != columnas:
                fila["estado"] = "columnas distintas al original"
        except duckdb.Error as e:  # se anota y se sigue con el resto
            fila.update(estado=f"FALLA: {str(e).splitlines()[0][:300]}", cuadra="NO")
        manifiesto.append(fila)
        print(f"   {fila.get('filas_extraidas')} de {fila.get('filas_origen')} filas · cuadra: {fila['cuadra']}", flush=True)

    cols = ["dataset", "archivo", "filas_origen", "filas_ue_ica", "filas_extraidas", "filas_releidas",
            "suma_pim_origen", "suma_pim_extraida", "columna_monto_anual", "suma_monto_anual_origen",
            "suma_monto_anual_extraida", "cuadra", "estado"]
    with (SALIDA / "manifiesto.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(manifiesto)
    malos = [m["archivo"] for m in manifiesto if m["cuadra"] != "sí"]
    print(f"Listo en {time.time() - t0:.0f} s. {len(manifiesto)} archivos; "
          + ("todos cuadran." if not malos else f"NO cuadran: {', '.join(malos)}"))
    sys.exit(1 if malos else 0)


if __name__ == "__main__":
    main()
