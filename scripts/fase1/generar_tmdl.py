#!/usr/bin/env python3
"""Iteración 2 · T4 — Escribe el ETL de scripts/fase1/etl.pq en el modelo semántico TMDL del .pbip.

Genera (y sobrescribe) en project/TF_BI.SemanticModel/:
  definition/expressions.tmdl   parámetros, funciones y consultas sin carga (expresiones compartidas)
  definition/tables/<t>.tmdl    brz_* y qa_*: partición M en modo import + columnas declaradas
  definition/model.tmdl         grupos de consultas, orden de consultas, refs de tablas
  .pbi/editorSettings.json      typeDetectionEnabled = false (§2.0: sin detección automática de tipos)
Las columnas de cada tabla salen de la lista "Tipos" de su consulta, así nombre, tipo y sourceColumn coinciden
exactamente con el resultado de la consulta. Power BI Desktop debe estar CERRADO.

Uso: python scripts/fase1/generar_tmdl.py
"""
import json
import re
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FUENTE = RAIZ / "scripts" / "fase1" / "etl.pq"
MODELO = RAIZ / "project" / "TF_BI.SemanticModel"
DEF = MODELO / "definition"
GRUPOS = ["00_Parametros", "01_Funciones", "02_Procesamiento", "03_Bronce", "04_Calidad"]
TIPOS_M = {"type text": "string", "type number": "double", "type date": "dateTime", "Int64.Type": "int64"}
SIN_SUMA = {"Anio", "Orden"}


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


def tabla(b):
    n = b["nombre"]
    out = [f"table {nombre(n)}"]
    if n.startswith("brz_"):
        out.append("\tisHidden")   # staging: oculta en la vista de informe (§2.0)
    out += [f"\tlineageTag: {tag('table', n)}", ""]
    for c, dt in columnas(b):
        out.append(f"\tcolumn {nombre(c)}")
        out.append(f"\t\tdataType: {dt}")
        if dt == "dateTime":
            out.append("\t\tformatString: Long Date")
        elif dt == "int64":
            out.append("\t\tformatString: 0")
        out.append(f"\t\tlineageTag: {tag('column', n + '/' + c)}")
        out.append(f"\t\tsummarizeBy: {'sum' if dt in ('double', 'int64') and c not in SIN_SUMA else 'none'}")
        out.append(f"\t\tsourceColumn: {c}")
        out += ["", "\t\tannotation SummarizationSetBy = Automatic"]
        if dt == "dateTime":
            out += ["", "\t\tannotation UnderlyingDateTimeDataType = Date"]
        if dt == "double":
            out += ["", '\t\tannotation PBI_FormatHint = {"isGeneralNumber":true}']
        out.append("")
    out += [f"\tpartition {nombre(n)} = m", "\t\tmode: import", f"\t\tqueryGroup: {nombre(b['grupo'])}", "\t\tsource ="]
    out += ["\t\t\t\t" + c for c in b["comentarios"]] + ["\t\t\t\t" + c for c in b["cuerpo"]]
    out += ["", "\tannotation PBI_ResultType = Table", ""]
    return out


def modelo(bloques):
    orden = json.dumps([b["nombre"] for b in bloques], ensure_ascii=False)
    out = ["model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
           "\tsourceQueryCulture: es-PE", "\tvalueFilterBehavior: independent", "\tdataAccessOptions",
           "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", ""]
    for i, g in enumerate(GRUPOS):
        out += [f"queryGroup {nombre(g)}", "", f"\tannotation PBI_QueryGroupOrder = {i}", ""]
    out += [f"annotation PBI_QueryOrder = {orden}", "",
            # §2.0: "Fecha/hora automática" desactivada; el modelo usa su propio calendario
            "annotation __PBI_TimeIntelligenceEnabled = 0", "",
            'annotation PBI_ProTooling = ["DevMode"]', ""]
    out += [f"ref table {nombre(b['nombre'])}" for b in bloques if se_carga(b["nombre"])]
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
    for b in bloques:
        if se_carga(b["nombre"]):
            escribir(carpeta / f"{b['nombre']}.tmdl", tabla(b))
    escribir(DEF / "model.tmdl", modelo(bloques))
    ajustes = MODELO / ".pbi" / "editorSettings.json"
    cfg = json.loads(ajustes.read_text(encoding="utf-8"))
    cfg["typeDetectionEnabled"] = False
    ajustes.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print(f"  -> {ajustes.relative_to(RAIZ)} (typeDetectionEnabled = false)")
    cargadas = [n for n in nombres if se_carga(n)]
    print(f"{len(nombres)} consultas: {len(nombres) - len(cargadas)} expresiones sin carga, {len(cargadas)} tablas: {', '.join(cargadas)}")


if __name__ == "__main__":
    main()
