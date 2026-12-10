#!/usr/bin/env python3
"""Escribe TODO el modelo semántico del .pbip a partir de archivos fuente versionados (un solo comando).

Fuentes:
  scripts/fase1/etl.pq          consultas M (Iteración 2)
  modelo/tablas_calculadas.dax  hechos y dimensiones en DAX (Iteración 3)
  modelo/relaciones.txt         relaciones 1 → * (Iteración 3)
  modelo/medidas.dax            medidas, en la tabla _Medidas (Iteración 3)
  fase4/*.csv                   Tab_Coeficientes, Tab_Metricas y Tab_Backtest_ETS (Iteración 5, ver TABLAS_CSV)
Genera (y sobrescribe) en project/TF_BI.SemanticModel/:
  definition/expressions.tmdl   parámetros, funciones y consultas sin carga (expresiones compartidas)
  definition/tables/<t>.tmdl    brz_* y qa_* (partición M) + tablas calculadas (partición DAX) + medidas
  definition/relationships.tmdl relaciones
  definition/model.tmdl         grupos de consultas, orden de consultas, refs de tablas
  .pbi/editorSettings.json      typeDetectionEnabled = false (§2.0: sin detección automática de tipos)
Las columnas de las tablas M salen de la lista "Tipos" de su consulta; las de las tablas DAX, de sus líneas
"-- @col". Así nombre, tipo y sourceColumn coinciden con lo que devuelve cada expresión.
Power BI Desktop debe estar CERRADO.

Uso: python scripts/fase1/generar_tmdl.py
"""
import csv
import json
import re
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FUENTE = RAIZ / "scripts" / "fase1" / "etl.pq"
MODELO = RAIZ / "project" / "TF_BI.SemanticModel"
DEF = MODELO / "definition"
MODELO_DAX = RAIZ / "modelo"
GRUPOS = ["00_Parametros", "01_Funciones", "02_Procesamiento", "03_Bronce", "04_Calidad"]
TIPOS_M = {"type text": "string", "type number": "double", "type date": "dateTime", "Int64.Type": "int64"}
TIPOS_DAX = {"texto": "string", "decimal": "double", "fecha": "dateTime", "entero": "int64", "logico": "boolean"}
SIN_SUMA = {"Anio", "Orden", "Año", "MesNum", "AñoMes", "AnioUltimoReporte", "Medidas"}
SEPARADOR = re.compile(r"^-- =+$")
# Iteración 5: tablas estáticas (DATATABLE) escritas desde los CSV de fase4/; así se regeneran con un comando.
# (tabla, csv, descripción, [(columna, tipo, formato)])
TABLAS_CSV = [
    ("Tab_Coeficientes", "coeficientes_regresion.csv",
     "Coeficientes de la regresión (scripts/fase4/regresion_devengado.py). Y y montos en log(1+x); numéricas estandarizadas; "
     "CambioPct = % de cambio del devengado por +1 desviación estándar o frente a la categoría base.",
     [("Variable", "texto", None), ("Tipo", "texto", None), ("Coeficiente", "decimal", "0.000"),
      ("CambioPct", "decimal", "0.0 %"), ("Magnitud", "decimal", "0.000"), ("Efecto", "texto", None)]),
    ("Tab_Metricas", "metricas_regresion.csv",
     "Métricas de la regresión en entrenamiento y prueba (últimos 12 meses: 2025-10 a 2026-09). R2, MAE, RMSE y WAPE en soles.",
     [("Metrica", "texto", None), ("Conjunto", "texto", None), ("Valor", "decimal", None)]),
    ("Tab_Backtest_ETS", "backtest_ets.csv",
     "Prueba del pronóstico ETS (visual V1): los 3 meses ocultos y el valor pronosticado que el equipo copia de la descripción "
     "emergente de V1 en fase4/backtest_ets.csv. El real lo da la medida Real Backtest ETS.",
     [("FechaMes", "fecha", "yyyy-mm"), ("Pronostico", "decimal", r"\S\/\ #,##0")]),
]
TIPO_DATATABLE = {"texto": "STRING", "decimal": "DOUBLE", "fecha": "DATETIME"}


def nombre(n):
    """Nombre TMDL: entre comillas simples si tiene espacios o caracteres especiales."""
    return n if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", n) else "'" + n.replace("'", "''") + "'"


def tag(tipo, n):
    """lineageTag estable: el mismo objeto conserva su GUID cada vez que se regenera."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"TF_BI/{tipo}/{n}"))


def leer_bloques():
    """Parte etl.pq en bloques 'shared X = …;' con su grupo y sus comentarios previos."""
    lineas = FUENTE.read_text(encoding="utf-8").splitlines()
    bloques, grupo, comentarios, i = [], None, [], 0
    while i < len(lineas):
        ln = lineas[i]
        m_grupo = re.match(r"//\s*@grupo\s+(\S+)", ln)
        m_shared = re.match(r"shared\s+(\w+)\s*=\s*(.*)$", ln)
        if m_grupo:
            grupo, comentarios = m_grupo.group(1), []
        elif m_shared:
            n, resto = m_shared.groups()
            cuerpo = [resto] if resto.strip() else []
            while not (cuerpo and cuerpo[-1].rstrip().endswith(";")):
                i += 1
                cuerpo.append(lineas[i])
            cuerpo[-1] = cuerpo[-1].rstrip()[:-1]                       # quita el ";" final del miembro
            cuerpo = [c[4:] if c.startswith("    ") else c for c in cuerpo]  # quita la sangría de la sección
            cuerpo = [c.rstrip() for c in cuerpo if c.strip()]           # sin líneas vacías dentro del TMDL
            assert grupo in GRUPOS, f"{n}: grupo desconocido {grupo}"
            bloques.append({"nombre": n, "grupo": grupo, "comentarios": comentarios, "cuerpo": cuerpo})
            comentarios = []
        elif ln.startswith("//"):
            comentarios.append(ln)
        else:
            comentarios = []
        i += 1
    return bloques


def tipo_resultado(b):
    texto = "\n".join(b["cuerpo"]).lstrip()
    m = re.search(r'IsParameterQuery\s*=\s*true.*?Type\s*=\s*"(\w+)"', texto)
    if m:
        return m.group(1)
    if texto.startswith("("):
        return "Function"
    if texto.startswith("{"):
        return "List"
    if texto.startswith("["):
        return "Record"
    if b["nombre"].startswith("pRuta"):
        return "Text"
    return "Table"


def se_carga(n):
    return n.startswith("brz_") or n.startswith("qa_")


def columnas(b):
    """Lee la lista 'Tipos = { {"col", tipo}, … }' del final de la consulta."""
    texto = "\n".join(b["cuerpo"])
    m = re.search(r"\bTipos\s*=\s*\{(.*?)\n\s*\},", texto, re.S)
    assert m, f"{b['nombre']}: falta la lista Tipos"
    cols = re.findall(r'\{"([^"]+)",\s*(type text|type number|type date|Int64\.Type)\}', m.group(1))
    assert cols and len({c for c, _ in cols}) == len(cols), f"{b['nombre']}: Tipos vacía o con nombres repetidos"
    return [(c, TIPOS_M[t]) for c, t in cols]


def expresion(b):
    out = []
    unica = len(b["cuerpo"]) == 1
    if unica:  # parámetros y rutas: una línea; el comentario va como descripción
        out += ["/// " + c.lstrip("/ ").rstrip() for c in b["comentarios"]]
        out.append(f"expression {nombre(b['nombre'])} = {b['cuerpo'][0].strip()}")
    else:
        out.append(f"expression {nombre(b['nombre'])} =")
        out += ["\t\t" + c for c in b["comentarios"]] + ["\t\t" + c for c in b["cuerpo"]]
    out += [f"\tlineageTag: {tag('expression', b['nombre'])}", f"\tqueryGroup: {nombre(b['grupo'])}", "",
            f"\tannotation PBI_ResultType = {tipo_resultado(b)}", ""]
    return out


def columna(tabla_n, c, dt, calculada=False, oculta=False, clave=False, ordenar=None, formato=None):
    out = [f"\tcolumn {nombre(c)}", f"\t\tdataType: {dt}"]
    if clave:
        out.append("\t\tisKey")
    if oculta:
        out.append("\t\tisHidden")
    if formato:  # -- @col … 'formato=…' (entre comillas simples si lleva espacios)
        out.append(f"\t\tformatString: {formato}")
    elif dt == "dateTime":
        out.append("\t\tformatString: Long Date")
    elif dt == "int64":
        # conteos de las tablas de calidad con separador de miles (A13); años y códigos, sin separador
        out.append("\t\tformatString: " + ("#,##0" if tabla_n.startswith("qa_") else "0"))
    out.append(f"\t\tlineageTag: {tag('column', tabla_n + '/' + c)}")
    out.append(f"\t\tsummarizeBy: {'sum' if dt in ('double', 'int64') and c not in SIN_SUMA else 'none'}")
    # En tablas calculadas la columna se toma del resultado DAX por nombre: [Columna]
    out += ["\t\tisNameInferred", f"\t\tsourceColumn: [{c}]"] if calculada else [f"\t\tsourceColumn: {c}"]
    if ordenar:
        out.append(f"\t\tsortByColumn: {nombre(ordenar)}")
    out += ["", "\t\tannotation SummarizationSetBy = Automatic"]
    if dt == "dateTime":
        out += ["", "\t\tannotation UnderlyingDateTimeDataType = Date"]
    if dt == "double" and not formato:   # con formato propio no es "número general"
        out += ["", '\t\tannotation PBI_FormatHint = {"isGeneralNumber":true}']
    return out + [""]


def tabla(b):
    n = b["nombre"]
    out = [f"table {nombre(n)}"]
    if n.startswith("brz_"):
        out.append("\tisHidden")   # staging: oculta en la vista de informe (§2.0)
    out += [f"\tlineageTag: {tag('table', n)}", ""]
    for c, dt in columnas(b):
        out += columna(n, c, dt)
    out += [f"\tpartition {nombre(n)} = m", "\t\tmode: import", f"\t\tqueryGroup: {nombre(b['grupo'])}", "\t\tsource ="]
    out += ["\t\t\t\t" + c for c in b["comentarios"]] + ["\t\t\t\t" + c for c in b["cuerpo"]]
    out += ["", "\tannotation PBI_ResultType = Table", ""]
    return out


# ------------------------------------------------------------------ DAX (Iteración 3)
def leer_dax(ruta: Path):
    """Parte un archivo de modelo/ en bloques separados por '-- =====': descripción (///), directivas (-- @),
    línea 'Nombre =' y cuerpo DAX. Se ignoran los bloques sin 'Nombre =' (encabezados)."""
    bloques, actual = [], []
    for ln in ruta.read_text(encoding="utf-8").splitlines() + ["-- ="]:
        if SEPARADOR.match(ln):
            desc = [l[3:].strip() for l in actual if l.startswith("///")]
            # 'nombre con espacios' entre comillas simples cuenta como una sola palabra
            dirs = [[p.strip("'") for p in re.findall(r"'[^']*'|\S+", l[4:])] for l in actual if l.startswith("-- @")]
            i = next((k for k, l in enumerate(actual) if re.match(r"^[^\s\-/].* =\s*$", l)), None)
            if i is not None:
                cuerpo = [l.rstrip() for l in actual[i + 1:] if l.strip()]
                while cuerpo and cuerpo[-1].lstrip().startswith("--"):   # títulos de sección que siguen al bloque
                    cuerpo.pop()
                assert cuerpo, f"{ruta.name}: '{actual[i]}' sin expresión"
                bloques.append({"nombre": actual[i].rsplit("=", 1)[0].strip(), "desc": desc, "dirs": dirs, "cuerpo": cuerpo})
            actual = []
        else:
            actual.append(ln)
    nombres = [b["nombre"] for b in bloques]
    assert len(set(nombres)) == len(nombres), f"{ruta.name}: nombres repetidos"
    return bloques


def tablas_csv():
    """Bloques de tabla calculada (como los de leer_dax) con un DATATABLE por cada CSV de fase4/."""
    bloques = []
    for n, archivo, desc, cols in TABLAS_CSV:
        ruta = RAIZ / "fase4" / archivo
        assert ruta.exists(), f"falta {ruta.relative_to(RAIZ)}: corra scripts/fase4/run.ps1"
        with ruta.open(encoding="utf-8-sig", newline="") as fh:
            filas = list(csv.DictReader(fh))
        assert filas, f"{archivo} está vacío"

        def valor(v, tipo):
            v = (v or "").strip()
            if v == "":
                return "BLANK ()"
            if tipo == "texto":
                return '"' + v.replace('"', '""') + '"'
            if tipo == "fecha":
                return f'"{v}"'
            if re.fullmatch(r"-?\d+(\.\d+)?", v):            # tal como viene del CSV (sin ruido de coma flotante)
                return v
            return f"{float(v):.10f}".rstrip("0").rstrip(".")   # notación científica → decimal fijo
        enc = ", ".join(f'"{c}", {TIPO_DATATABLE[t]}' for c, t, _ in cols)
        datos = [", ".join(valor(f[c], t) for c, t, _ in cols) for f in filas]
        cuerpo = [f"-- generado desde fase4/{archivo}; no editar aquí", f"DATATABLE ( {enc},", "    {"]
        cuerpo += [f"        {{ {d} }}" + ("," if i < len(datos) - 1 else "") for i, d in enumerate(datos)]
        cuerpo += ["    }", ")"]
        dirs = [["col", c, t] + ([f"formato={f}"] if f else []) for c, t, f in cols]
        bloques.append({"nombre": n, "desc": [desc], "dirs": dirs, "cuerpo": cuerpo})
    return bloques


def tabla_calculada(b, medidas):
    n = b["nombre"]
    out = [f"/// {' '.join(b['desc'])}"] if b["desc"] else []
    out.append(f"table {nombre(n)}")
    if ["oculta"] in b["dirs"]:
        out.append("\tisHidden")
    if ["tabla_fechas"] in b["dirs"]:
        out.append("\tdataCategory: Time")   # junto con la columna "clave" = Marcar como tabla de fechas
    out += [f"\tlineageTag: {tag('table', n)}", ""]
    for m in medidas:
        out += medida(m)
    cols = [d[1:] for d in b["dirs"] if d[0] == "col"]
    assert cols, f"{n}: faltan las líneas -- @col"
    for c, tipo, *flags in cols:
        orden = next((f.split("=", 1)[1] for f in flags if f.startswith("ordenar=")), None)
        fmt = next((f.split("=", 1)[1] for f in flags if f.startswith("formato=")), None)
        out += columna(n, c, TIPOS_DAX[tipo], calculada=True, oculta="oculta" in flags, clave="clave" in flags,
                       ordenar=orden, formato=fmt)
    for _, jer, *niveles in (d for d in b["dirs"] if d[0] == "jerarquia"):
        out += jerarquia(n, jer, niveles, {c[0] for c in cols})
    out += [f"\tpartition {nombre(n)} = calculated", "\t\tmode: import", "\t\tsource ="]
    out += ["\t\t\t\t" + c for c in b["cuerpo"]]
    return out + [""]


def jerarquia(tabla_n, jer, niveles, cols):
    """-- @jerarquia 'Nombre' Nivel=Columna Nivel=Columna … (de arriba hacia abajo)."""
    out = [f"\thierarchy {nombre(jer)}", f"\t\tlineageTag: {tag('hierarchy', tabla_n + '/' + jer)}", ""]
    for nv in niveles:
        lv, c = nv.split("=", 1)
        assert c in cols, f"{tabla_n}: la jerarquía {jer} usa la columna {c}, que no existe"
        out += [f"\t\tlevel {nombre(lv)}", f"\t\t\tlineageTag: {tag('level', tabla_n + '/' + jer + '/' + lv)}",
                f"\t\t\tcolumn: {nombre(c)}", ""]
    return out


def medida(m):
    d = {x[0]: " ".join(x[1:]) for x in m["dirs"]}
    out = [f"\t/// {' '.join(m['desc'])}"] if m["desc"] else []
    out.append(f"\tmeasure {nombre(m['nombre'])} =")
    out += ["\t\t\t" + c for c in m["cuerpo"]]
    if d.get("formato"):
        out.append(f"\t\tformatString: {d['formato']}")
    if d.get("carpeta"):
        out.append(f"\t\tdisplayFolder: {d['carpeta']}")
    if "oculta" in d:
        out.append("\t\tisHidden")
    out += [f"\t\tlineageTag: {tag('measure', m['nombre'])}", ""]
    return out


def verificar_referencias(textos, tablas_cols, medidas):
    """Cada Tabla[Columna] del DAX debe existir; en las medidas, cada [X] sin tabla debe ser una medida."""
    problemas = []
    nombres_medidas = {m["nombre"] for m in medidas}
    for origen, texto in textos:
        codigo = "\n".join(l.split("--", 1)[0].split("//", 1)[0] for l in texto.splitlines())
        for t, c in re.findall(r"\b(\w+)\[([^\]]+)\]", codigo):
            if t in tablas_cols and c not in tablas_cols[t]:
                problemas.append(f"{origen}: {t}[{c}] no existe")
            elif t not in tablas_cols and t not in ("VAR", "RETURN", "IN"):
                problemas.append(f"{origen}: tabla {t} no existe")
        if origen == "medidas.dax":
            for c in re.findall(r"(?<![\w\]'])\[([^\]]+)\]", codigo):
                if c not in nombres_medidas and not c.startswith("@"):   # [@X] = columna local de ADDCOLUMNS
                    problemas.append(f"{origen}: [{c}] no es una medida")
    assert not problemas, "Referencias DAX inválidas:\n  " + "\n  ".join(sorted(set(problemas)))


def relaciones(tablas_cols):
    """modelo/relaciones.txt → relationships.tmdl. fromColumn = lado muchos (hecho), toColumn = lado uno (dimensión)."""
    out = []
    for ln in (MODELO_DAX / "relaciones.txt").read_text(encoding="utf-8").splitlines():
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        m = re.fullmatch(r"\s*(\w+)\[(\w+)\]\s*->\s*(\w+)\[(\w+)\]\s*(inactiva)?\s*", ln)
        assert m, f"relaciones.txt: línea no válida: {ln}"
        dim, cdim, hecho, chec, inactiva = m.groups()
        for t, c in ((dim, cdim), (hecho, chec)):
            assert c in tablas_cols.get(t, ()), f"relaciones.txt: {t}[{c}] no existe en el modelo"
        out += [f"relationship {tag('relationship', f'{hecho}.{chec}->{dim}.{cdim}')}"]
        if inactiva:
            out.append("\tisActive: false")
        out += [f"\tfromColumn: {nombre(hecho)}.{nombre(chec)}", f"\ttoColumn: {nombre(dim)}.{nombre(cdim)}", ""]
    return out


def modelo(bloques, calculadas):
    orden = json.dumps([b["nombre"] for b in bloques], ensure_ascii=False)
    # fastCombine = "Ignorar los niveles de privacidad" (lo activó el equipo en Power BI; evita Formula.Firewall)
    out = ["model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
           "\tsourceQueryCulture: es-PE", "\tvalueFilterBehavior: independent", "\tdataAccessOptions",
           "\t\tfastCombine", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", ""]
    for i, g in enumerate(GRUPOS):
        out += [f"queryGroup {nombre(g)}", "", f"\tannotation PBI_QueryGroupOrder = {i}", ""]
    out += [f"annotation PBI_QueryOrder = {orden}", "",
            # §2.0: "Fecha/hora automática" desactivada; el modelo usa su propio calendario
            "annotation __PBI_TimeIntelligenceEnabled = 0", "",
            'annotation PBI_ProTooling = ["DevMode","DaxQueryView_Desktop"]', ""]
    out += [f"ref table {nombre(b['nombre'])}" for b in bloques if se_carga(b["nombre"])]
    out += [f"ref table {nombre(c['nombre'])}" for c in calculadas]
    out += ["", "ref cultureInfo en-US", ""]
    return out


def escribir(ruta: Path, lineas):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("\n".join(lineas), encoding="utf-8", newline="\n")
    print(f"  -> {ruta.relative_to(RAIZ)}")


def main():
    bloques = leer_bloques()
    nombres = [b["nombre"] for b in bloques]
    assert len(set(nombres)) == len(nombres), "consultas repetidas en etl.pq"
    expr = []
    for b in bloques:
        if not se_carga(b["nombre"]):
            expr += expresion(b)
    escribir(DEF / "expressions.tmdl", expr)
    carpeta = DEF / "tables"
    if carpeta.exists():
        for viejo in carpeta.glob("*.tmdl"):
            viejo.unlink()
    tablas_cols = {}
    for b in bloques:
        if se_carga(b["nombre"]):
            escribir(carpeta / f"{b['nombre']}.tmdl", tabla(b))
            tablas_cols[b["nombre"]] = {c for c, _ in columnas(b)}
    # Iteración 3: tablas calculadas, medidas (en _Medidas) y relaciones
    calculadas = leer_dax(MODELO_DAX / "tablas_calculadas.dax") + tablas_csv()
    medidas = leer_dax(MODELO_DAX / "medidas.dax")
    assert "_Medidas" in {c["nombre"] for c in calculadas}, "falta la tabla _Medidas"
    for c in calculadas:
        assert c["nombre"] not in tablas_cols, f"{c['nombre']} ya existe como consulta M"
        escribir(carpeta / f"{c['nombre']}.tmdl", tabla_calculada(c, medidas if c["nombre"] == "_Medidas" else []))
        tablas_cols[c["nombre"]] = {d[1] for d in c["dirs"] if d[0] == "col"}
    verificar_referencias([(p.name, p.read_text(encoding="utf-8")) for p in
                           (MODELO_DAX / "tablas_calculadas.dax", MODELO_DAX / "medidas.dax",
                            RAIZ / "fase2" / "consultas_validacion_modelo.dax",
                            RAIZ / "fase4" / "consultas_validacion_pred.dax") if p.exists()], tablas_cols, medidas)
    escribir(DEF / "relationships.tmdl", relaciones(tablas_cols))
    escribir(DEF / "model.tmdl", modelo(bloques, calculadas))
    ajustes = MODELO / ".pbi" / "editorSettings.json"
    cfg = json.loads(ajustes.read_text(encoding="utf-8"))
    cfg["typeDetectionEnabled"] = False
    ajustes.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print(f"  -> {ajustes.relative_to(RAIZ)} (typeDetectionEnabled = false)")
    cargadas = [n for n in nombres if se_carga(n)]
    print(f"{len(nombres)} consultas: {len(nombres) - len(cargadas)} expresiones sin carga, {len(cargadas)} tablas: {', '.join(cargadas)}")
    print(f"{len(calculadas)} tablas calculadas, {len(medidas)} medidas")


if __name__ == "__main__":
    main()
