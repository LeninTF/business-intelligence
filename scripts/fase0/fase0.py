#!/usr/bin/env python3
"""Fase 0 — inspección de los CSV del MEF (F1 gasto, F2 ingreso, F3 proyectos) para la Región Ica.

Uso (desde la raíz del repositorio):
    python scripts/fase0/fase0.py                    # escaneo completo + análisis (borra la caché al final)
    python scripts/fase0/fase0.py --reusar-cache     # reutiliza fase0/_cache si existe y la conserva
    python scripts/fase0/fase0.py --verificar-config # comprueba que fase0/config_propuesta.pq solo use columnas reales

Lee datos/ en SOLO LECTURA y en streaming (DuckDB). Escribe únicamente en fase0/.
"""
import argparse
import csv
import datetime as dt
import difflib
import json
import re
import shutil
import sys
import time
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[2]
DATOS = RAIZ / "datos"
SALIDA = RAIZ / "fase0"
CACHE_DIR = SALIDA / "_cache"
CACHE_DB = CACHE_DIR / "ica.duckdb"
CACHE_JSON = CACHE_DIR / "escaneo.json"

FUENTES = {"F1": "F1_Gasto", "F2": "F2_Ingreso", "F3": "F3_Proyectos"}
ANIO_INI, ANIO_FIN = 2021, 2026
COD_ICA = "11"                       # pCodigoDepartamento
FILAS_MUESTRA = 2000                 # pFilasMuestra
FILAS_PII_NAC = 200_000              # muestra nacional para el escaneo de PII
NIVELES = ("R", "M")                 # pNivelesGobierno
PREFIJO_MES = {"F1": "MONTO_DEVENGADO", "F2": "MONTO_RECAUDADO"}
PREFIJO_MONTOS = "MONTO_"            # pPrefijoMontos
PATRONES_PII = ["DNI", "DOC_IDENT", "NRO_DOC", "APELLIDO", "NOMBRES", "TELEFONO", "CELULAR",
                "CORREO", "EMAIL", "DIRECCION", "DOMICILIO", "FECHA_NAC"]   # mismos que qa_PII
GRUPO_RUBRO_SPEC = {"00": "Recursos ordinarios", "07": "FONCOMUN", "08": "Impuestos municipales",
                    "09": "Recursos directamente recaudados",
                    "18": "Canon, sobrecanon, regalías y participaciones"}   # SWITCH de Dim_FuenteRubro
FUNCIONES_SOCIALES_SPEC = {"18", "20", "22", "23"}                          # EsFuncionSocial

# ----------------------------------------------------------------------------------------------
# Copias en Python de las funciones M de la especificación (§2.2–2.3)
# ----------------------------------------------------------------------------------------------
_PARES = [("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U"), ("Ü", "U"), ("Ñ", "N"),
          (" ", "_"), ("-", "_"), (".", "_"), ("/", "_")]
_MESES = [("ENERO", 1), ("FEBRERO", 2), ("MARZO", 3), ("ABRIL", 4), ("MAYO", 5), ("JUNIO", 6),
          ("JULIO", 7), ("AGOSTO", 8), ("SETIEMBRE", 9), ("SEPTIEMBRE", 9), ("OCTUBRE", 10),
          ("NOVIEMBRE", 11), ("DICIEMBRE", 12)]
_RE_NUM = re.compile(r"^[+-]?(\d{1,3}(,\d{3})+|\d+)?(\.\d+)?([eE][+-]?\d+)?$")
_RE_FECHA = re.compile(r"^(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})([ T].*)?$")


def normalizar(nombre: str) -> str:
    """fnNormalizarNombre."""
    s = nombre.replace("﻿", "").replace("ï»¿", "").strip().upper()
    for a, b in _PARES:
        s = s.replace(a, b)
    for _ in range(3):
        s = s.replace("__", "_")
    return s


def mes_desde_nombre(columna: str, prefijo):
    """fnMesDesdeNombre: 1..12 si la columna es mensual con ese prefijo; si no, None."""
    n = columna.upper()
    if prefijo is None or not n.startswith(prefijo.upper()):
        return None
    por_nombre = next((m for t, m in _MESES if t in n), None)
    if por_nombre is not None:
        return por_nombre
    try:
        por_numero = int(n[-2:])
    except ValueError:
        por_numero = None
    separador = len(n) > 3 and n[-3] in ("_", "M")
    return por_numero if separador and por_numero is not None and 1 <= por_numero <= 12 else None


def es_ica(codigo, nombre) -> bool:
    """fnEsIca."""
    c = (codigo or "").strip().upper()
    n = (nombre or "").strip().upper()
    digitos = "".join(ch for ch in c if ch in "0123456789")
    por_codigo = digitos != "" and digitos[:2].rjust(2, "0") == COD_ICA
    return por_codigo or c == "ICA" or n == "ICA"


def tipo_inferido(valores) -> str:
    """fnTipoInferido. shortcut: número y fecha con regex (no con la cultura es-PE de M); basta para Fase 0."""
    no_vacio = [v.strip() for v in valores if v is not None and v.strip() != ""]
    if not no_vacio:
        return "vacía en la muestra"
    es_num = all(_RE_NUM.match(v) and any(ch.isdigit() for ch in v) for v in no_vacio)
    cero_izq = any(len(v) > 1 and v.startswith("0") and not v.startswith("0.") for v in no_vacio)
    if es_num and cero_izq:
        return "texto (código con ceros a la izquierda)"
    if es_num:
        return "número decimal"
    if all(_RE_FECHA.match(v) for v in no_vacio):
        return "fecha"
    return "texto"


def autoprueba():
    assert normalizar("﻿Año Ejé") == "ANO_EJE"
    assert normalizar(" fuente-financ.  nombre/x ") == "FUENTE_FINANC_NOMBRE_X"
    assert mes_desde_nombre("MONTO_DEVENGADO_SEPTIEMBRE", "MONTO_DEVENGADO") == 9
    assert mes_desde_nombre("MONTO_DEVENGADO_SETIEMBRE", "MONTO_DEVENGADO") == 9
    assert mes_desde_nombre("MONTO_DEVENGADO_ANUAL", "MONTO_DEVENGADO") is None
    assert mes_desde_nombre("MONTO_RECAUDADO_03", "MONTO_RECAUDADO") == 3
    assert mes_desde_nombre("MONTO_PIM", "MONTO_DEVENGADO") is None
    assert es_ica("11", None) and es_ica("110101", "") and es_ica("", "ica ") and not es_ica("15", "LIMA")
    assert not es_ica("0", " ") and not es_ica("1", None)
    assert tipo_inferido(["0001", "12"]) == "texto (código con ceros a la izquierda)"
    assert tipo_inferido(["2145.60", "0", "0.5"]) == "número decimal"
    assert tipo_inferido(["LIMA", "ICA"]) == "texto"
    assert tipo_inferido(["", None]) == "vacía en la muestra"
    assert len([c for c in [f"MONTO_DEVENGADO_{m}" for m, _ in _MESES if m != "SETIEMBRE"] + ["MONTO_DEVENGADO_ANUAL"]
                if mes_desde_nombre(c, "MONTO_DEVENGADO")]) == 12


# ----------------------------------------------------------------------------------------------
# Utilidades SQL
# ----------------------------------------------------------------------------------------------
def q(c):  # identificador
    return '"' + c.replace('"', '""') + '"'


def lit(s):  # literal de texto
    return "'" + str(s).replace("'", "''") + "'"


def num(c):
    return f"TRY_CAST({q(c)} AS DOUBLE)"


def sql_cod_ica(c):
    d = f"regexp_replace(coalesce({q(c)}, ''), '[^0-9]', '', 'g')"
    return f"(({d} <> '' AND lpad(left({d}, 2), 2, '0') = '{COD_ICA}') OR upper(trim(coalesce({q(c)}, ''))) = 'ICA')"


def sql_nom_ica(c):
    return f"(upper(trim(coalesce({q(c)}, ''))) = 'ICA')"


def fuente_csv(ruta: Path, dial: dict, encoding: str, ignorar=False):
    opts = ["header=true", "all_varchar=true", f"encoding={lit(encoding)}",
            f"delim={lit(dial['delim'])}", f"quote={lit(dial['quote'])}"]
    if dial.get("escape"):
        opts.append(f"escape={lit(dial['escape'])}")
    if dial.get("skip"):
        opts.append(f"skip={int(dial['skip'])}")
    if ignorar:
        opts += ["ignore_errors=true", "store_rejects=true"]
    return f"read_csv({lit(ruta.as_posix())}, {', '.join(opts)})"


def escribir_csv(nombre, filas, columnas):
    ruta = SALIDA / nombre
    with ruta.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=columnas, extrasaction="ignore")
        w.writeheader()
        for fila in filas:
            w.writerow({k: ("" if v is None else v) for k, v in fila.items()})
    print(f"  -> {ruta.relative_to(RAIZ)} ({len(filas)} filas)")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ----------------------------------------------------------------------------------------------
# Etapa 1: escaneo de archivos nacionales (T1, T2, T3 base, extracción Ica, muestra PII)
# ----------------------------------------------------------------------------------------------
def info_nombre(nombre):
    m = re.match(r"^(\d{4})", nombre)
    anio = int(m.group(1)) if m else None
    low = nombre.lower()
    variante = "Diario" if "-diario" in low else "Mensual" if "-mensual" in low else "anual (sin sufijo)"
    return anio, variante


def sniff(con, ruta: Path):
    for enc in ("utf-8", "latin-1"):
        try:
            cur = con.execute(f"SELECT * FROM sniff_csv({lit(ruta.as_posix())}, sample_size=20000, encoding={lit(enc)})")
            fila = dict(zip([d[0].lower() for d in cur.description], cur.fetchone()))
            return {"delim": fila.get("delimiter"), "quote": fila.get("quote"), "escape": fila.get("escape"),
                    "skip": fila.get("skiprows") or 0, "header": fila.get("hasheader"),
                    "tipos": {c["name"]: c["type"] for c in (fila.get("columns") or [])}}
        except duckdb.Error:
            continue
    raise RuntimeError("sniff_csv no pudo detectar el formato")


def sql_pii(columnas, desde):
    """Una consulta con 4 conteos por columna (DNI, correo, teléfono, palabra clave de persona)."""
    partes = ["count(*)"]
    for c in columnas:
        v = f"coalesce({q(c)}, '')"
        partes += [
            f"count(*) FILTER (WHERE trim({v}) <> '')",
            f"count(*) FILTER (WHERE regexp_full_match(trim({v}), '[0-9]{{8}}'))",
            f"count(*) FILTER (WHERE regexp_matches({v}, '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{{2,}}'))",
            f"count(*) FILTER (WHERE regexp_full_match(regexp_replace(trim({v}), '[ ()-]', '', 'g'), '(\\+?51)?9[0-9]{{8}}') "
            f"OR regexp_matches(upper({v}), '\\b(TELF?|TELEFONO|TELÉFONO|CELULAR|CEL)\\b'))",
            f"count(*) FILTER (WHERE regexp_matches(upper({v}), '\\b(SR|SRA|SRTA|DON|DOÑA|DNI|APELLIDOS?)\\b'))",
        ]
    return f"SELECT {', '.join(partes)} FROM {desde}"


def columnas_pii_escaneables(cols):
    # Los montos (MONTO_*, COSTO_*) no se escanean: un importe entero de 8 cifras sería un falso "DNI".
    return [c for c in cols if not c.startswith(PREFIJO_MONTOS) and not c.startswith("COSTO_")
            and c not in ("archivo", "anio_archivo")]


def pii_a_filas(columnas, fila):
    out, i = {}, 1
    for c in columnas:
        out[c] = dict(zip(["valores", "dni_8_digitos", "correo", "telefono", "palabra_persona"], fila[i:i + 5]))
        i += 5
    return out


def escanear(con):
    inventario, esquema, pii_nac = [], [], []
    archivos = []
    for ds, carpeta in FUENTES.items():
        d = DATOS / carpeta
        archivos += [(ds, p) for p in sorted(d.glob("*.csv"))] if d.exists() else []
    if not archivos:
        sys.exit("ERROR: no se encontró ningún CSV en datos/. Se detiene la Fase 0.")

    for ds, ruta in archivos:
        anio, variante = info_nombre(ruta.name)
        inv = {"dataset": ds, "archivo": ruta.name, "tamano_mb": round(ruta.stat().st_size / 1048576, 1),
               "anio_nombre": anio, "variante": variante, "estado": "OK", "errores": ""}
        inventario.append(inv)
        log(f"{ds} {ruta.name} ({inv['tamano_mb']} MB)")
        with ruta.open("rb") as f:
            inv["bom"] = "sí" if f.read(3) == b"\xef\xbb\xbf" else "no"
        try:
            dial = sniff(con, ruta)
        except Exception as e:  # noqa: BLE001 — se anota y se sigue (regla 6)
            inv.update(estado="FALLA", errores=f"sniff: {e}")
            continue
        inv.update(delimitador=dial["delim"], comilla=dial["quote"],
                   fila_encabezado=(int(dial["skip"]) + 1) if dial["header"] else "sin encabezado")

        errores = []
        for enc, ignorar in (("utf-8", False), ("latin-1", False), ("utf-8", True)):
            src = fuente_csv(ruta, dial, enc, ignorar)
            try:
                cur = con.execute(f"SELECT * FROM {src} LIMIT {FILAS_MUESTRA}")
                cabeceras = [x[0] for x in cur.description]
                muestra = cur.fetchall()
                agg = ["count(*)"]
                for h in cabeceras:
                    agg += [f"count(*) FILTER (WHERE {q(h)} IS NULL OR trim({q(h)}) = '')", f"approx_count_distinct({q(h)})"]
                col_anio = next((h for h in cabeceras if normalizar(h) in ("ANO_EJE", "ANO_DOC")), None)
                if col_anio:
                    agg += [f"min({q(col_anio)})", f"max({q(col_anio)})", f"count(DISTINCT {q(col_anio)})",
                            f"count(*) FILTER (WHERE {q(col_anio)} = {lit(anio)})"]
                t0 = time.time()
                perfil = con.execute(f"SELECT {', '.join(agg)} FROM {src}").fetchone()
                rechazadas = con.execute("SELECT count(*) FROM reject_errors").fetchone()[0] if ignorar else 0
                inv["codificacion"] = ("UTF-8" if enc == "utf-8" else "Latin-1 (ISO-8859-1)") + \
                                      (f" con {rechazadas} filas ilegibles ignoradas" if ignorar else "")
                log(f"   perfil OK ({enc}) en {time.time() - t0:.0f} s, {perfil[0]:,} filas")
                break
            except duckdb.Error as e:
                errores.append(f"{enc}{'+ignore' if ignorar else ''}: {str(e).splitlines()[0][:300]}")
        else:
            inv.update(estado="FALLA", errores=" | ".join(errores))
            continue
        if errores:
            inv["errores"] = " | ".join(errores)

        n = perfil[0]
        inv.update(num_columnas=len(cabeceras), num_filas=n)
        if col_anio:
            mn, mx, nd, igual = perfil[1 + 2 * len(cabeceras):]
            inv.update(col_anio=normalizar(col_anio), anio_col_min=mn, anio_col_max=mx, anio_col_distintos=nd,
                       filas_anio_igual_nombre=igual)
        for i, h in enumerate(cabeceras):
            vals = [r[i] for r in muestra]
            ejemplos = list(dict.fromkeys(v.strip() for v in vals if v is not None and v.strip() != ""))[:3]
            esquema.append({
                "dataset": ds, "archivo": ruta.name, "anio": anio, "posicion": i + 1,
                "nombre_original": h, "nombre_normalizado": normalizar(h),
                "tipo_inferido": tipo_inferido(vals), "tipo_duckdb": dial["tipos"].get(h, ""),
                "pct_nulos": round(100 * perfil[1 + 2 * i] / n, 2) if n else None,
                "distintos_aprox": perfil[2 + 2 * i],
                "_ejemplos": ejemplos,
                "mes_detectado": mes_desde_nombre(normalizar(h), PREFIJO_MES.get(ds)),
            })

        # Extracción de filas de Ica (por UE o por meta), con nombres normalizados
        norm = {h: normalizar(h) for h in cabeceras}
        inv_norm = {v: k for k, v in norm.items()}
        cond = []
        for c, f in (("DEPARTAMENTO_EJECUTORA", sql_cod_ica), ("DEPARTAMENTO_EJECUTORA_NOMBRE", sql_nom_ica),
                     ("DEPARTAMENTO_META", sql_cod_ica), ("DEPARTAMENTO_META_NOMBRE", sql_nom_ica)):
            if c in inv_norm:
                cond.append(f(inv_norm[c]))
        if not cond:
            inv["errores"] += " | sin columnas de departamento: no se extrae Ica"
        else:
            sel = ", ".join(f"{q(h)} AS {q(norm[h])}" for h in cabeceras)
            sel += f", {lit(ruta.name)} AS archivo, {anio} AS anio_archivo"
            tabla = f"ica_{ds}"
            existe = con.execute("SELECT count(*) FROM duckdb_tables() WHERE table_name = ?", [tabla]).fetchone()[0]
            cuerpo = f"SELECT {sel} FROM {src} WHERE {' OR '.join(cond)}"
            try:
                con.execute(f"INSERT INTO {tabla} BY NAME {cuerpo}" if existe else f"CREATE TABLE {tabla} AS {cuerpo}")
                inv["filas_extraidas_ica"] = con.execute(
                    f"SELECT count(*) FROM {tabla} WHERE archivo = ?", [ruta.name]).fetchone()[0]
            except duckdb.Error as e:
                inv["errores"] += f" | extracción Ica: {str(e).splitlines()[0][:300]}"

        # PII en una muestra nacional (primeras filas)
        cols_pii = columnas_pii_escaneables([norm[h] for h in cabeceras])
        sub = f"(SELECT {', '.join(f'{q(h)} AS {q(norm[h])}' for h in cabeceras)} FROM {src} LIMIT {FILAS_PII_NAC})"
        try:
            fila = con.execute(sql_pii(cols_pii, sub)).fetchone()
            for c, r in pii_a_filas(cols_pii, fila).items():
                pii_nac.append({"dataset": ds, "archivo": ruta.name, "columna": c, **r})
        except duckdb.Error as e:
            inv["errores"] += f" | PII: {str(e).splitlines()[0][:300]}"

    CACHE_JSON.write_text(json.dumps({"inventario": inventario, "esquema": esquema, "pii_nac": pii_nac},
                                     ensure_ascii=False, default=str), encoding="utf-8")


# ----------------------------------------------------------------------------------------------
# Etapa 2: análisis sobre la caché de Ica (T1–T10)
# ----------------------------------------------------------------------------------------------
def cols_tabla(con, tabla):
    return [r[0] for r in con.execute(f"SELECT column_name FROM (DESCRIBE {tabla})").fetchall()]


def crear_vistas(con):
    """v_Fx = caché + banderas de Ica por UE/meta, nivel y monto del mes."""
    meses = {}
    for ds in FUENTES:
        t = f"ica_{ds}"
        if not con.execute("SELECT count(*) FROM duckdb_tables() WHERE table_name = ?", [t]).fetchone()[0]:
            continue
        cols = cols_tabla(con, t)
        f = lambda expr, c: expr(c) if c in cols else "false"  # noqa: E731
        meses[ds] = sorted([(mes_desde_nombre(c, PREFIJO_MES[ds]), c) for c in cols
                            if ds in PREFIJO_MES and mes_desde_nombre(c, PREFIJO_MES[ds])])
        if ds in PREFIJO_MES:
            monto = " + ".join(f"coalesce({num(c)}, 0)" for _, c in meses[ds])
        else:
            monto = f"coalesce({num('MONTO_DEVENGADO_ANO_EJE')}, 0)" if "MONTO_DEVENGADO_ANO_EJE" in cols else "0"
        con.execute(f"""CREATE OR REPLACE TEMP VIEW v_{ds} AS SELECT rowid AS rid, *,
            {f(sql_cod_ica, 'DEPARTAMENTO_EJECUTORA')} AS ue_cod,
            {f(sql_nom_ica, 'DEPARTAMENTO_EJECUTORA_NOMBRE')} AS ue_nom,
            {f(sql_cod_ica, 'DEPARTAMENTO_META')} AS meta_cod,
            {f(sql_nom_ica, 'DEPARTAMENTO_META_NOMBRE')} AS meta_nom,
            left(upper(trim(coalesce("NIVEL_GOBIERNO", ''))), 1) AS nivel,
            ({monto}) AS monto
            FROM {t}""")
        # base = filtro de la especificación: fnEsIca(UE) y nivel R/M
        con.execute(f"""CREATE OR REPLACE TEMP VIEW b_{ds} AS SELECT * FROM v_{ds}
            WHERE (ue_cod OR ue_nom) AND nivel IN {NIVELES}""")
    return meses


def t1_inventario(inv):
    for ds in FUENTES:
        anios = {r["anio_nombre"] for r in inv if r["dataset"] == ds}
        for a in range(ANIO_INI, ANIO_FIN + 1):
            if a not in anios:
                inv.append({"dataset": ds, "archivo": "(FALTA)", "anio_nombre": a, "estado": "FALTA",
                            "alertas": f"No hay archivo de {a}"})
    for r in inv:
        alertas = [r.get("alertas", "")] if r.get("alertas") else []
        mismos = [x for x in inv if x["dataset"] == r["dataset"] and x["anio_nombre"] == r["anio_nombre"]
                  and x["archivo"] != r["archivo"] and x["archivo"] != "(FALTA)"]
        if mismos and r["archivo"] != "(FALTA)":
            alertas.append("Hay otro archivo del mismo año (" + ", ".join(x["archivo"] for x in mismos) +
                           "): riesgo de duplicar montos")
        if r.get("anio_col_distintos") not in (None, 1) or (r.get("anio_col_min") not in (None, str(r["anio_nombre"]))):
            alertas.append(f"{r.get('col_anio')} trae {r.get('anio_col_distintos')} valores ({r.get('anio_col_min')}–"
                           f"{r.get('anio_col_max')}); solo {r.get('filas_anio_igual_nombre')} filas son del año del nombre")
        r["alertas"] = " | ".join(alertas)
    cols = ["dataset", "archivo", "tamano_mb", "anio_nombre", "variante", "codificacion", "bom", "delimitador",
            "comilla", "fila_encabezado", "num_columnas", "num_filas", "col_anio", "anio_col_min", "anio_col_max",
            "anio_col_distintos", "filas_anio_igual_nombre", "filas_extraidas_ica", "estado", "errores", "alertas"]
    escribir_csv("inventario_archivos.csv", sorted(inv, key=lambda r: (r["dataset"], r["anio_nombre"] or 0)), cols)


def t4_matriz(esquema):
    filas = []
    for ds in FUENTES:
        anios_ds = sorted({e["anio"] for e in esquema if e["dataset"] == ds})
        presencia = {}
        for e in esquema:
            if e["dataset"] == ds:
                presencia.setdefault(e["nombre_normalizado"], set()).add(e["anio"])
        heter = {c for c, a in presencia.items() if len(a) < len(anios_ds)}
        for c, a in sorted(presencia.items()):
            alias = ""
            if c in heter:  # candidato: otra columna heterogénea en años complementarios y nombre parecido
                cands = [(difflib.SequenceMatcher(None, c, o).ratio(), o) for o in heter
                         if o != c and not (presencia[o] & a)]
                cands = [x for x in cands if x[0] >= 0.6]
                if cands:
                    alias = max(cands)[1]
            fila = {"dataset": ds, "nombre_normalizado": c, "anios_presente": len(a),
                    "heterogenea": c in heter, "alias_propuesto": alias}
            fila.update({str(y): ("✓" if y in a else "") for y in range(ANIO_INI, ANIO_FIN + 1)})
            filas.append(fila)
    escribir_csv("matriz_columnas.csv", filas, ["dataset", "nombre_normalizado"] +
                 [str(y) for y in range(ANIO_INI, ANIO_FIN + 1)] + ["anios_presente", "heterogenea", "alias_propuesto"])


def t5_filtro_ica(con):
    filas = []
    candidatas = {
        "UE codigo (DEPARTAMENTO_EJECUTORA)": "ue_cod",
        "UE nombre (DEPARTAMENTO_EJECUTORA_NOMBRE)": "ue_nom",
        "UE fnEsIca (codigo o nombre) [especificacion]": "(ue_cod OR ue_nom)",
        "META codigo (DEPARTAMENTO_META)": "meta_cod",
        "META nombre (DEPARTAMENTO_META_NOMBRE)": "meta_nom",
        "META codigo o nombre": "(meta_cod OR meta_nom)",
        "UE y META a la vez": "((ue_cod OR ue_nom) AND (meta_cod OR meta_nom))",
        "Solo UE (meta fuera de Ica)": "((ue_cod OR ue_nom) AND NOT (meta_cod OR meta_nom))",
        "Solo META (UE fuera de Ica)": "((meta_cod OR meta_nom) AND NOT (ue_cod OR ue_nom))",
        "Incoherente: codigo UE Ica pero nombre no": "(ue_cod AND NOT ue_nom)",
    }
    for ds in FUENTES:
        if not con.execute("SELECT count(*) FROM duckdb_views() WHERE view_name = ?", [f"v_{ds}"]).fetchone()[0]:
            continue
        cols = cols_tabla(con, f"ica_{ds}")
        tiene_meta = "DEPARTAMENTO_META" in cols
        partes = []
        for etq, expr in candidatas.items():
            if "meta" in expr and not tiene_meta:
                continue
            partes.append(f"count(*) FILTER (WHERE {expr}), sum(monto) FILTER (WHERE {expr})")
        val_ue = "string_agg(DISTINCT DEPARTAMENTO_EJECUTORA || '=' || DEPARTAMENTO_EJECUTORA_NOMBRE, '; ') FILTER (WHERE ue_cod OR ue_nom)"
        val_me = ("string_agg(DISTINCT DEPARTAMENTO_META || '=' || DEPARTAMENTO_META_NOMBRE, '; ') FILTER (WHERE meta_cod OR meta_nom)"
                  if tiene_meta else "NULL")
        res = con.execute(f"""SELECT archivo, anio_archivo, nivel, {val_ue}, {val_me}, {', '.join(partes)}
            FROM v_{ds} GROUP BY ALL ORDER BY anio_archivo, nivel""").fetchall()
        etqs = [e for e, x in candidatas.items() if tiene_meta or "meta" not in x]
        for r in res:
            for i, etq in enumerate(etqs):
                filas.append({"dataset": ds, "archivo": r[0], "anio": r[1], "nivel_gobierno": r[2], "candidata": etq,
                              "filas": r[5 + 2 * i], "monto": round(r[6 + 2 * i] or 0, 2),
                              "valores_ica_ue": r[3], "valores_ica_meta": r[4]})
    # Totales R/M por dataset y candidata (para la recomendación)
    tot = {}
    for f in filas:
        if f["nivel_gobierno"] in NIVELES:
            k = (f["dataset"], f["candidata"])
            tot.setdefault(k, [0, 0.0])
            tot[k][0] += f["filas"]
            tot[k][1] += f["monto"]
    for (ds, cand), (n, m) in sorted(tot.items()):
        filas.append({"dataset": ds, "archivo": "TOTAL 2021-2026", "anio": "", "nivel_gobierno": "R+M",
                      "candidata": cand, "filas": n, "monto": round(m, 2),
                      "valores_ica_ue": "cumple minimo 10 000" if n >= 10000 else "NO cumple minimo 10 000"})
    escribir_csv("filtro_ica.csv", filas, ["dataset", "archivo", "anio", "nivel_gobierno", "candidata", "filas", "monto",
                                           "valores_ica_ue", "valores_ica_meta"])
    return tot


def t6_diagnostico(con, meses):
    filas = []

    def add(ds, archivo, anio, indicador, valor, nota=""):
        filas.append({"dataset": ds, "archivo": archivo, "anio": anio, "indicador": indicador, "valor": valor, "nota": nota})

    for ds in ("F1", "F2"):
        if ds not in meses:
            continue
        cols = cols_tabla(con, f"ica_{ds}")
        cols_mes = [c for _, c in meses[ds]]
        anual = f"{PREFIJO_MES[ds]}_ANUAL"
        tiene_pim = "MONTO_PIM" in cols
        detalle = [c for c in cols if not c.startswith(PREFIJO_MONTOS) and c not in ("archivo", "anio_archivo")]
        add(ds, "(todos)", "", "formato de meses",
            f"{len(cols_mes)} columnas, una por mes (meses en columnas)", ", ".join(cols_mes))
        add(ds, "(todos)", "", "columnas de monto", ", ".join(c for c in cols if c.startswith(PREFIJO_MONTOS)))
        add(ds, "(todos)", "", "columnas de detalle usadas para agrupar (ColsDetalle)", len(detalle), ", ".join(detalle))
        montos = [c for c in cols if c.startswith(PREFIJO_MONTOS)]
        no_num = " + ".join(f"count(*) FILTER (WHERE trim(coalesce({q(c)}, '')) <> '' AND {num(c)} IS NULL)" for c in montos)
        dif_anual = (f"count(*) FILTER (WHERE abs(monto - coalesce({num(anual)}, 0)) > 0.01), sum({num(anual)})"
                     if anual in cols else "NULL, NULL")
        pim = f"coalesce({num('MONTO_PIM')}, 0)" if tiene_pim else "0"
        pia = f"coalesce({num('MONTO_PIA')}, 0)" if "MONTO_PIA" in cols else "0"
        base = con.execute(f"""SELECT archivo, anio_archivo, count(*), sum(monto), {dif_anual}, {no_num},
                sum({pia}), sum({pim}), count(*) FILTER (WHERE {pim} = 0 AND monto > 0),
                count(*) FILTER (WHERE {pim} < 0)
            FROM b_{ds} GROUP BY ALL ORDER BY anio_archivo""").fetchall()
        dups = dict(con.execute(f"""SELECT archivo, count(*) FROM (SELECT DISTINCT * EXCLUDE (rid, ue_cod, ue_nom, meta_cod,
                meta_nom, nivel, monto) FROM b_{ds}) GROUP BY archivo""").fetchall())
        gdet = ", ".join(q(c) for c in detalle)
        lin = {r[0]: r[1:] for r in con.execute(f"""
            WITH g AS (SELECT archivo, {gdet}, count(*) AS n, count(*) FILTER (WHERE {pim} <> 0) AS nz,
                    sum({pim}) AS s, arg_min({pim}, rid) FILTER (WHERE {pim} <> 0) AS primero
                FROM b_{ds} GROUP BY archivo, {gdet})
            SELECT archivo, count(*), count(*) FILTER (WHERE n > 1), count(*) FILTER (WHERE nz > 1),
                   sum(s), sum(coalesce(primero, 0))
            FROM g GROUP BY archivo""").fetchall()}
        for archivo, anio, n, dev, n_dif, s_anual, n_nonum, s_pia, s_pim, n_pim0, n_pimneg in base:
            nl, nmulti, npimmult, pim_filas, pim_fn = lin[archivo]
            add(ds, archivo, anio, "filas Ica R/M (filtro de la especificacion)", n)
            add(ds, archivo, anio, "patron f0_DiagnosticoPIM", "P0 · meses en columnas: PIM una vez por línea",
                f"{nl} líneas (Mes = null en el mapa, así que todas las líneas son P0)")
            add(ds, archivo, anio, "lineas (grupos por ColsDetalle)", nl)
            add(ds, archivo, anio, "lineas con mas de una fila", nmulti,
                "Table.Group + fnUltimoNoCero las junta en una sola línea")
            add(ds, archivo, anio, "lineas con mas de un PIM distinto de cero", npimmult,
                "fnUltimoNoCero conservaría solo uno: se perdería PIM")
            add(ds, archivo, anio, "PIM suma de filas", round(pim_filas or 0, 2))
            add(ds, archivo, anio, "PIM tras fnUltimoNoCero por linea", round(pim_fn or 0, 2),
                f"diferencia = {round((pim_filas or 0) - (pim_fn or 0), 2)}")
            add(ds, archivo, anio, "duplicados exactos (Table.Distinct los borraria)", n - dups.get(archivo, n))
            add(ds, archivo, anio, "PIA suma", round(s_pia or 0, 2))
            add(ds, archivo, anio, "monto suma 12 meses", round(dev or 0, 2))
            add(ds, archivo, anio, f"{anual} suma", round(s_anual or 0, 2) if s_anual is not None else "no existe")
            add(ds, archivo, anio, "filas donde suma 12 meses <> ANUAL", n_dif)
            add(ds, archivo, anio, "valores de monto no numericos", n_nonum)
            if tiene_pim:
                add(ds, archivo, anio, "filas con PIM = 0 y monto > 0", n_pim0)
                add(ds, archivo, anio, "filas con PIM negativo", n_pimneg)
    escribir_csv("diagnostico_pim.csv", filas, ["dataset", "archivo", "anio", "indicador", "valor", "nota"])


def t7_corte(con, meses):
    filas, ultimo_completo = [], {}
    hoy = dt.date.today()
    mes_cerrado = (hoy.replace(day=1) - dt.timedelta(days=1))
    for ds, metrica in (("F1", "Devengado"), ("F2", "Recaudado")):
        if ds not in meses:
            continue
        sel = ", ".join(f"sum(coalesce({num(c)}, 0)), count(*) FILTER (WHERE coalesce({num(c)}, 0) <> 0)"
                        for _, c in meses[ds])
        res = {r[0]: r[1:] for r in con.execute(
            f"SELECT anio_archivo, {sel} FROM b_{ds} WHERE anio_archivo IN (2025, 2026) GROUP BY 1").fetchall()}
        r26, r25 = res.get(2026), res.get(2025)
        ult_no_cero, ult_comp = None, None
        for i, (m, _) in enumerate(meses[ds]):
            t26 = r26[2 * i] if r26 else 0
            t25 = r25[2 * i] if r25 else 0
            razon = (t26 / t25) if t25 else None
            # shortcut: "completo" = al menos 50 % del mismo mes de 2025; el equipo debe validarlo con el portal del MEF
            completo = bool(t26) and razon is not None and razon >= 0.5
            if t26:
                ult_no_cero = m
            if completo:
                ult_comp = m
            filas.append({"fuente": ds, "metrica": metrica, "mes": f"2026-{m:02d}", "total_2026": round(t26, 2),
                          "filas_no_cero_2026": r26[2 * i + 1] if r26 else 0, "total_2025_mismo_mes": round(t25, 2),
                          "razon_2026_vs_2025": round(razon, 3) if razon is not None else "",
                          "completo": "sí" if completo else "no"})
        ultimo_completo[ds] = ult_comp
        filas.append({"fuente": ds, "metrica": metrica, "mes": "RESUMEN",
                      "total_2026": f"último mes con monto <> 0: 2026-{ult_no_cero:02d}" if ult_no_cero else "sin datos",
                      "completo": f"último mes completo: 2026-{ult_comp:02d}" if ult_comp else "ninguno"})
    candidatos = [v for v in ultimo_completo.values() if v]
    if len(candidatos) == 2:
        m = min(candidatos)
        if (2026, m) > (mes_cerrado.year, mes_cerrado.month) and mes_cerrado.year == 2026:
            m = mes_cerrado.month
        propuesta = f"2026-{m:02d}"
    else:
        propuesta = "⚠️ POR CONFIRMAR"
    filas.append({"fuente": "F1+F2", "metrica": "pCorteManual propuesto", "mes": propuesta,
                  "completo": f"último mes completo común (mes cerrado según calendario: {mes_cerrado:%Y-%m})"})
    escribir_csv("corte_2026.csv", filas, ["fuente", "metrica", "mes", "total_2026", "filas_no_cero_2026",
                                           "total_2025_mismo_mes", "razon_2026_vs_2025", "completo"])
    return propuesta


def t8_proyectos(con):
    filas = []

    def add(seccion, ambito, indicador, valor, nota=""):
        filas.append({"seccion": seccion, "ambito": ambito, "indicador": indicador, "valor": valor, "nota": nota})

    if "ica_F1" not in [r[0] for r in con.execute("SELECT table_name FROM duckdb_tables()").fetchall()] or \
       "ica_F3" not in [r[0] for r in con.execute("SELECT table_name FROM duckdb_tables()").fetchall()]:
        add("error", "", "faltan tablas F1 o F3 en la caché", "")
        escribir_csv("proyectos_f3.csv", filas, ["seccion", "ambito", "indicador", "valor", "nota"])
        return
    for r in con.execute("""SELECT anio_archivo, TIPO_ACT_PROY, count(*), count(DISTINCT PRODUCTO_PROYECTO), sum(monto)
                            FROM b_F1 GROUP BY ALL ORDER BY 1, 2""").fetchall():
        add("F1 TIPO_ACT_PROY (Ica R/M)", r[0], f"TIPO_ACT_PROY = {r[1]!r}", r[2],
            f"{r[3]} códigos PRODUCTO_PROYECTO distintos; devengado {round(r[4] or 0, 2)}")
    for r in con.execute("""SELECT TIPO_ACT_PROY, TIPO_ACT_PROY_NOMBRE, count(*) FROM v_F3 GROUP BY ALL ORDER BY 1""").fetchall():
        add("F3 TIPO_ACT_PROY (caché Ica)", "todos", f"{r[0]!r} = {r[1]!r}", r[2])
    for r in con.execute("""SELECT archivo, min(ANO_EJE), max(ANO_EJE), count(DISTINCT ANO_EJE), count(*),
                                count(*) FILTER (WHERE ANO_EJE = CAST(anio_archivo AS VARCHAR)),
                                count(*) FILTER (WHERE TRY_CAST(ANO_EJE AS INT) < anio_archivo)
                            FROM v_F3 WHERE ue_cod OR ue_nom GROUP BY 1 ORDER BY 1""").fetchall():
        add("F3 ANO_EJE dentro de cada archivo (UE Ica)", r[0], "ANO_EJE min–max (distintos)",
            f"{r[1]}–{r[2]} ({r[3]})", f"{r[4]} filas; {r[5]} del año del archivo; {r[6]} de años anteriores")
    for etq, vista, filtro in (("F1 proyectos Ica R/M", "b_F1", "upper(TIPO_ACT_PROY) LIKE '%PROYECTO%'"),
                               ("F3 (UE Ica)", "v_F3", "(ue_cod OR ue_nom)")):
        for r in con.execute(f"""SELECT length(trim(PRODUCTO_PROYECTO)) AS largo, count(DISTINCT PRODUCTO_PROYECTO)
                                 FROM {vista} WHERE {filtro} GROUP BY 1 ORDER BY 1""").fetchall():
            add("largo del código CUI", etq, f"largo {r[0]}", r[1], "códigos distintos")
    # Emparejamiento F1 -> F3 por CUI (lpad 7)
    con.execute("""CREATE OR REPLACE TEMP VIEW f1_cui AS SELECT DISTINCT anio_archivo AS anio,
                       lpad(trim(PRODUCTO_PROYECTO), 7, '0') AS cui, trim(SEC_EJEC) AS sec
                   FROM b_F1 WHERE upper(TIPO_ACT_PROY) LIKE '%PROYECTO%'""")
    con.execute("""CREATE OR REPLACE TEMP VIEW f3_cui AS SELECT DISTINCT anio_archivo AS anio,
                       lpad(trim(PRODUCTO_PROYECTO), 7, '0') AS cui, trim(SEC_EJEC) AS sec, ANO_EJE
                   FROM v_F3""")
    for r in con.execute("""SELECT a.anio, count(DISTINCT a.cui),
            count(DISTINCT a.cui) FILTER (WHERE EXISTS (SELECT 1 FROM f3_cui b WHERE b.cui = a.cui AND b.anio = a.anio)),
            count(DISTINCT a.cui) FILTER (WHERE EXISTS (SELECT 1 FROM f3_cui b WHERE b.cui = a.cui)),
            count(DISTINCT a.cui) FILTER (WHERE EXISTS (SELECT 1 FROM f3_cui b WHERE b.cui = a.cui AND b.anio = a.anio AND b.sec = a.sec)),
            count(DISTINCT a.cui) FILTER (WHERE EXISTS (SELECT 1 FROM f3_cui b WHERE b.cui = a.cui AND b.anio = a.anio
                                                         AND b.ANO_EJE = CAST(a.anio AS VARCHAR)))
        FROM f1_cui a GROUP BY 1 ORDER BY 1""").fetchall():
        anio, n, mismo, cualq, mismo_sec, mismo_ano_eje = r
        pct = lambda x: round(100 * x / n, 1) if n else None  # noqa: E731
        add("emparejamiento CUI F1 -> F3", anio, "CUI de proyectos Ica en F1", n)
        add("emparejamiento CUI F1 -> F3", anio, "% con pareja en F3 del mismo año (archivo)", pct(mismo), f"{mismo} CUI")
        add("emparejamiento CUI F1 -> F3", anio, "% con pareja en F3 de cualquier año", pct(cualq), f"{cualq} CUI")
        add("emparejamiento CUI F1 -> F3", anio, "% con pareja mismo año y mismo SEC_EJEC", pct(mismo_sec), f"{mismo_sec} CUI")
        add("emparejamiento CUI F1 -> F3", anio, "% con pareja mismo año y ANO_EJE = año", pct(mismo_ano_eje),
            f"{mismo_ano_eje} CUI")
    # Identidad de montos y grano de F3
    h2, ant, dev, tot, costo = (num(c) for c in ("MONTO_EJECUCION_HASTA_HACE_2_ANOS", "MONTO_EJECUCION_ANO_ANTERIOR",
                                                 "MONTO_DEVENGADO_ANO_EJE", "MONTO_EJECUCION_TOTAL", "COSTO_ACTUAL"))
    for r in con.execute(f"""SELECT archivo, count(*),
            count(*) FILTER (WHERE abs(coalesce({tot},0) - (coalesce({h2},0) + coalesce({ant},0) + coalesce({dev},0))) <= 1),
            sum({tot}), sum({h2}) + sum({ant}) + sum({dev})
        FROM v_F3 WHERE ue_cod OR ue_nom GROUP BY 1 ORDER BY 1""").fetchall():
        add("identidad EJECUCION_TOTAL = HACE_2_ANOS + ANO_ANTERIOR + DEVENGADO_ANO_EJE", r[0],
            "filas que cumplen / filas", f"{r[2]} / {r[1]}", f"sumas: total {round(r[3] or 0, 2)} vs partes {round(r[4] or 0, 2)}")
    for r in con.execute(f"""WITH g AS (SELECT archivo, ANO_EJE, PRODUCTO_PROYECTO, count(*) n,
                count(DISTINCT {costo}) FILTER (WHERE {costo} <> 0) AS nc, sum({costo}) AS sc, max({costo}) AS mc
            FROM v_F3 WHERE ue_cod OR ue_nom GROUP BY ALL)
        SELECT archivo, count(*), count(*) FILTER (WHERE n > 1), count(*) FILTER (WHERE nc > 1), sum(sc), sum(mc)
        FROM g GROUP BY 1 ORDER BY 1""").fetchall():
        add("grano F3 por (ANO_EJE, CUI)", r[0], "CUI-año / con varias filas / con varios COSTO_ACTUAL",
            f"{r[1]} / {r[2]} / {r[3]}",
            f"COSTO_ACTUAL sumando filas {round(r[4] or 0, 2)} vs una vez por CUI {round(r[5] or 0, 2)}")
    escribir_csv("proyectos_f3.csv", filas, ["seccion", "ambito", "indicador", "valor", "nota"])


def t9_codigos(con):
    f1 = con.execute("""SELECT FUENTE_FINANCIAMIENTO, RUBRO,
            string_agg(DISTINCT FUENTE_FINANCIAMIENTO_NOMBRE, ' | '), string_agg(DISTINCT RUBRO_NOMBRE, ' | '),
            string_agg(DISTINCT CAST(anio_archivo AS VARCHAR), ',' ORDER BY CAST(anio_archivo AS VARCHAR)), sum(monto)
        FROM b_F1 GROUP BY 1, 2""").fetchall()
    f2 = con.execute("""SELECT FUENTE_FINANCIAMIENTO, RUBRO,
            string_agg(DISTINCT FUENTE_FINANCIAMIENTO_NOMBRE, ' | '), string_agg(DISTINCT RUBRO_NOMBRE, ' | '),
            string_agg(DISTINCT CAST(anio_archivo AS VARCHAR), ',' ORDER BY CAST(anio_archivo AS VARCHAR)), sum(monto)
        FROM b_F2 GROUP BY 1, 2""").fetchall()
    d = {}
    for origen, res in (("F1", f1), ("F2", f2)):
        for fu, ru, fn, rn, anios, m in res:
            r = d.setdefault((fu, ru), {"fuente": fu, "rubro": ru, "fuente_nombre": fn, "rubro_nombre": rn,
                                        "grupo_segun_switch_spec": GRUPO_RUBRO_SPEC.get(ru, "Otros")})
            r[f"anios_{origen}"] = anios
            r[f"devengado_F1" if origen == "F1" else "recaudado_F2"] = round(m or 0, 2)
            for k, v in (("fuente_nombre", fn), ("rubro_nombre", rn)):
                if v and v not in (r[k] or ""):
                    r[k] = f"{r[k]} | {v}" if r[k] else v
    filas = sorted(d.values(), key=lambda r: (r["fuente"] or "", r["rubro"] or ""))
    escribir_csv("codigos_rubro.csv", filas, ["fuente", "fuente_nombre", "rubro", "rubro_nombre", "grupo_segun_switch_spec",
                                              "devengado_F1", "anios_F1", "recaudado_F2", "anios_F2"])
    res = con.execute("""SELECT FUNCION, string_agg(DISTINCT FUNCION_NOMBRE, ' | '),
            string_agg(DISTINCT CAST(anio_archivo AS VARCHAR), ',' ORDER BY CAST(anio_archivo AS VARCHAR)), sum(monto), count(*)
        FROM b_F1 GROUP BY 1 ORDER BY 1""").fetchall()
    total = sum(r[3] or 0 for r in res) or 1
    filas = [{"funcion": r[0], "funcion_nombre": r[1], "anios": r[2], "devengado_F1": round(r[3] or 0, 2),
              "pct_devengado": round(100 * (r[3] or 0) / total, 2), "filas": r[4],
              "es_social_segun_spec": r[0] in FUNCIONES_SOCIALES_SPEC} for r in res]
    escribir_csv("codigos_funcion.csv", filas, ["funcion", "funcion_nombre", "anios", "devengado_F1", "pct_devengado",
                                                "filas", "es_social_segun_spec"])


def t10_pii(con, pii_nac):
    filas, marcadas = [], set()
    nac = {}
    for r in pii_nac:
        k = (r["dataset"], r["columna"])
        acc = nac.setdefault(k, dict.fromkeys(["valores", "dni_8_digitos", "correo", "telefono", "palabra_persona"], 0))
        for c in acc:
            acc[c] += r[c] or 0
    for ds in FUENTES:
        t = f"ica_{ds}"
        if not con.execute("SELECT count(*) FROM duckdb_tables() WHERE table_name = ?", [t]).fetchone()[0]:
            continue
        cols = [c for c in cols_tabla(con, t) if c not in ("archivo", "anio_archivo")]
        esc = columnas_pii_escaneables(cols)
        ica = pii_a_filas(esc, con.execute(sql_pii(esc, t)).fetchone())
        for c in cols:
            nombre_sosp = [p for p in PATRONES_PII if p in c]
            fila = {"dataset": ds, "columna": c, "nombre_sospechoso": ", ".join(nombre_sosp)}
            if c not in esc:
                fila["revision"] = "no escaneada: columna de montos (un importe de 8 cifras daría falso DNI)"
            else:
                i, n = ica[c], nac.get((ds, c), {})
                for k in ("valores", "dni_8_digitos", "correo", "telefono", "palabra_persona"):
                    fila[f"ica_{k}"] = i[k]
                    fila[f"nac_{k}"] = n.get(k, "")
                hits = sum(i[k] + (n.get(k) or 0) for k in ("dni_8_digitos", "correo", "telefono", "palabra_persona"))
                fila["revision"] = "con coincidencias: revisar a mano" if hits else "sin coincidencias"
                if hits:
                    marcadas.add((ds, c))
            if nombre_sosp:
                marcadas.add((ds, c))
                fila["revision"] = (fila.get("revision", "") + " | nombre de columna sospechoso").strip(" |")
            filas.append(fila)
    cols_out = ["dataset", "columna", "nombre_sospechoso"] + \
               [f"{s}_{k}" for s in ("ica", "nac") for k in ("valores", "dni_8_digitos", "correo", "telefono", "palabra_persona")] + \
               ["revision"]
    escribir_csv("escaneo_pii.csv", filas, cols_out)
    return marcadas


def t3_esquema(esquema, marcadas):
    for e in esquema:
        omitir = (e["dataset"], e["nombre_normalizado"]) in marcadas
        ej = [] if omitir else e["_ejemplos"]
        for i in range(3):
            e[f"ejemplo_{i + 1}"] = ej[i] if i < len(ej) else ""
        e["ejemplos_omitidos"] = "sí (posible dato personal, ver escaneo_pii.csv)" if omitir else ""
    escribir_csv("esquema_por_archivo.csv", esquema,
                 ["dataset", "archivo", "anio", "posicion", "nombre_original", "nombre_normalizado", "tipo_inferido",
                  "tipo_duckdb", "pct_nulos", "distintos_aprox", "ejemplo_1", "ejemplo_2", "ejemplo_3",
                  "ejemplos_omitidos", "mes_detectado"])


# ----------------------------------------------------------------------------------------------
# Verificación de fase0/config_propuesta.pq contra los encabezados reales
# ----------------------------------------------------------------------------------------------
def verificar_un_pq(ruta):
    pq = ruta.read_text(encoding="utf-8")
    columnas = {}
    with (SALIDA / "esquema_por_archivo.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            columnas.setdefault(r["dataset"], {}).setdefault(r["nombre_normalizado"], set()).add(r["anio"])
    todas = set().union(*[set(c) for c in columnas.values()])
    ds_de = {"pMapaGasto": "F1", "pMapaIngreso": "F2", "pMapaPI": "F3"}
    problemas, revisados, bloque = [], 0, None
    for linea in pq.splitlines():
        codigo = linea.split("//", 1)[0]
        m = re.match(r"\s*shared\s+(\w+)\s*=", codigo)
        if m:
            bloque = m.group(1)
        if bloque in ds_de:
            for clave, valor in re.findall(r"(\w+)\s*=\s*\"([^\"]*)\"", codigo):
                if clave == "NombreMetrica":
                    continue
                revisados += 1
                ds = ds_de[bloque]
                if clave == "PrefijoMensual":
                    n = len([c for c in columnas[ds] if mes_desde_nombre(c, valor)])
                    if n != 12:
                        problemas.append(f"{bloque}.{clave}: '{valor}' detecta {n} columnas de mes (se esperan 12)")
                elif valor not in columnas[ds]:
                    problemas.append(f"{bloque}.{clave}: '{valor}' no existe en {ds}")
                elif len(columnas[ds][valor]) < len({a for c in columnas[ds].values() for a in c}):
                    problemas.append(f"{bloque}.{clave}: '{valor}' falta en algunos años de {ds}")
        elif bloque == "pAliasColumnas":
            for a, b in re.findall(r"\{\s*\"([^\"]+)\"\s*,\s*\"([^\"]+)\"\s*\}", codigo):
                revisados += 1
                if a not in todas:
                    problemas.append(f"pAliasColumnas: alias '{a}' no existe en ningún archivo")
                if b not in todas:
                    problemas.append(f"pAliasColumnas: estándar '{b}' no existe en ningún archivo")
        elif bloque == "pCorteManual":
            for v in re.findall(r"\"([^\"]*)\"", codigo.split(" meta ", 1)[0]):  # el meta trae Type = "Text"
                revisados += 1
                if v and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", v):
                    problemas.append(f"pCorteManual: '{v}' no tiene formato AAAA-MM")
    print(f"{ruta.relative_to(RAIZ)} — valores de mapas revisados: {revisados}")
    if ruta.name == "etl.pq":
        problemas += verificar_literales_etl(pq, columnas, todas)
    for p in problemas:
        print("  PROBLEMA:", p)
    print("OK: todos los nombres existen en los archivos." if not problemas else f"{len(problemas)} problema(s).")
    return 1 if problemas or not revisados else 0


# Literales en MAYÚSCULAS del ETL que NO son columnas de los CSV, con su motivo
NO_SON_COLUMNAS = {
    "ICA": "valor del filtro territorial (nombre de departamento)",
    "PROYECTO": "valor de TIPO_ACT_PROY (pValorTipoProyecto)",
    "SETIEMBRE": "variante de mes que acepta fnMesDesdeNombre",
    "COLUMNA_MES": "columna temporal del unpivot", "MES": "columna temporal del unpivot",
    "MONTO": "columna temporal del unpivot", "SIN_CUI": "valor de CUI_KEY para actividades",
    "UBIGEO": "columna calculada en brz_*", "CUI_KEY": "columna calculada en brz_Gasto_Ica",
    "COSTO_": "prefijo excluido del escaneo PII", "MONTO_": "prefijo de montos (pPrefijoMontos)",
}


def verificar_literales_etl(pq, columnas, todas):
    """Cada literal en MAYÚSCULAS del M debe ser columna real, clave canónica de un mapa, mes, patrón PII,
    prefijo mensual verificado o estar en NO_SON_COLUMNAS (con motivo)."""
    codigo = "\n".join(l.split("//", 1)[0] for l in pq.splitlines())
    canonicas = set()
    for m in re.finditer(r"shared pMapa\w+ =(.*?);\n", codigo, re.S):
        canonicas |= set(re.findall(r"(\w+)\s*=\s*(?:\"[^\"]*\"|null)", m.group(1)))
    prefijos = set(re.findall(r"PrefijoMensual\s*=\s*\"([^\"]+)\"", codigo))
    permitidos = canonicas | prefijos | {m for m, _ in _MESES} | set(PATRONES_PII) | set(NO_SON_COLUMNAS)
    literales = set(re.findall(r"\"([A-Z][A-Z0-9_]+)\"", codigo))
    sueltos = sorted(l for l in literales if l not in todas and l not in permitidos)
    print(f"  literales en MAYÚSCULAS revisados: {len(literales)} "
          f"({len(literales & todas)} columnas reales, {len(literales - todas)} claves/meses/patrones/internos)")
    return [f"etl.pq: literal '{l}' no es columna de ningún CSV ni nombre interno conocido" for l in sueltos]


def verificar_config():
    """Revisa la propuesta de la Fase 0 y el ETL de la Fase 1 (fuente única del TMDL del .pbip)."""
    return max(verificar_un_pq(SALIDA / "config_propuesta.pq"), verificar_un_pq(RAIZ / "scripts" / "fase1" / "etl.pq"))


# ----------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reusar-cache", action="store_true", help="reutiliza y conserva fase0/_cache")
    ap.add_argument("--verificar-config", action="store_true", help="solo verifica fase0/config_propuesta.pq")
    args = ap.parse_args()
    autoprueba()
    if args.verificar_config:
        sys.exit(verificar_config())

    SALIDA.mkdir(exist_ok=True)
    reusar = args.reusar_cache and CACHE_DB.exists() and CACHE_JSON.exists()
    if not reusar and CACHE_DIR.exists():
        shutil.rmtree(CACHE_DIR)
    CACHE_DIR.mkdir(exist_ok=True)
    con = duckdb.connect(str(CACHE_DB))
    con.execute("SET memory_limit = '4GB'")
    con.execute(f"SET temp_directory = {lit((CACHE_DIR / 'spill').as_posix())}")
    t0 = time.time()
    if reusar:
        log("Reutilizando la caché de un escaneo anterior")
    else:
        escanear(con)
    datos = json.loads(CACHE_JSON.read_text(encoding="utf-8"))
    log("Análisis sobre la caché de Ica")
    meses = crear_vistas(con)
    t1_inventario(datos["inventario"])
    t4_matriz(datos["esquema"])
    t5_filtro_ica(con)
    t6_diagnostico(con, meses)
    corte = t7_corte(con, meses)
    t8_proyectos(con)
    t9_codigos(con)
    marcadas = t10_pii(con, datos["pii_nac"])
    t3_esquema(datos["esquema"], marcadas)
    con.close()
    if not args.reusar_cache:
        shutil.rmtree(CACHE_DIR)
    log(f"Listo en {time.time() - t0:.0f} s. pCorteManual propuesto: {corte}")


if __name__ == "__main__":
    main()
