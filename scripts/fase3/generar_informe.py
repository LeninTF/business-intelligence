#!/usr/bin/env python3
"""Escribe las páginas del informe (PBIR) a partir de informe/paginas.yaml y registra informe/tema.json.

Fuentes (las únicas que se editan):
  informe/paginas.yaml   páginas, visuales, posiciones, campos, formato, filtros y sincronización
  informe/tema.json      tema propio
Genera (y sobrescribe) en project/TF_BI.Report/:
  definition/pages/                         todas las páginas (se borra y se escribe de nuevo)
  definition/report.json                    solo el registro del tema propio
  StaticResources/RegisteredResources/      el archivo del tema y las imágenes (tipo image)
Antes de escribir comprueba que cada tabla, columna, medida y jerarquía exista en los .tmdl del modelo; si algo
falta, termina sin escribir nada. Al final ejecuta `powerbi-report-author validate` y falla si hay errores.
Power BI Desktop debe estar CERRADO.

Uso: python scripts/fase3/generar_informe.py
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
YAML = RAIZ / "informe" / "paginas.yaml"
TEMA = RAIZ / "informe" / "tema.json"
TABLAS = RAIZ / "project" / "TF_BI.SemanticModel" / "definition" / "tables"
INFORME = RAIZ / "project" / "TF_BI.Report"
DEF = INFORME / "definition"
ESQ = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
# page y pagesMetadata: las versiones que ya tenía el proyecto; visualContainer: la última publicada (no había visuales)
ESQ_PAGINA = f"{ESQ}/page/2.1.0/schema.json"
ESQ_PAGINAS = f"{ESQ}/pagesMetadata/1.1.0/schema.json"
ESQ_VISUAL = f"{ESQ}/visualContainer/2.13.0/schema.json"
MEDIDAS = "_Medidas"
ACENTO = "#D97706"          # solo para las metas (línea); su rótulo va en #8A5A00, que sí contrasta sobre blanco
AGREGACION = {"suma": (0, "Sum", "Suma de"), "min": (3, "Min", "Primer"), "max": (4, "Max", "Último")}


# ------------------------------------------------------------------ modelo (.tmdl)
def quitar_comillas(n):
    n = n.strip()
    return n[1:-1].replace("''", "'") if n.startswith("'") and n.endswith("'") else n


def leer_modelo():
    """{tabla: {"columnas": {nombre: tipo}, "medidas": set, "jerarquias": {nombre: [niveles]}}}"""
    modelo = {}
    for f in TABLAS.glob("*.tmdl"):
        t = {"columnas": {}, "medidas": set(), "jerarquias": {}}
        nombre_t, col, jer = None, None, None
        for ln in f.read_text(encoding="utf-8").splitlines():
            if m := re.match(r"^table (.+)$", ln):
                nombre_t = quitar_comillas(m.group(1))
            elif m := re.match(r"^\tcolumn (.+?)(\s*=.*)?$", ln):
                col, jer = quitar_comillas(m.group(1)), None
                t["columnas"][col] = None
            elif m := re.match(r"^\t\tdataType: (\w+)", ln):
                if col:
                    t["columnas"][col] = m.group(1)
            elif m := re.match(r"^\tmeasure (.+?)\s*=", ln):
                t["medidas"].add(quitar_comillas(m.group(1)))
                col, jer = None, None
            elif m := re.match(r"^\thierarchy (.+)$", ln):
                jer, col = quitar_comillas(m.group(1)), None
                t["jerarquias"][jer] = []
            elif (m := re.match(r"^\t\tlevel (.+)$", ln)) and jer:
                t["jerarquias"][jer].append(quitar_comillas(m.group(1)))
            elif re.match(r"^\t\S", ln):
                col, jer = None, None
        modelo[nombre_t] = t
    return modelo


# ------------------------------------------------------------------ campos
class Campo:
    """Una referencia del YAML convertida en expresión PBIR."""

    def __init__(self, texto, modelo, errores, nombre=None):
        self.texto, self.nombre, self.activo, self.tipo_dato = texto, nombre, False, None
        txt = texto.strip()
        agg = None
        if m := re.fullmatch(r"(suma|min|max)\((.+)\)", txt):
            agg, txt = m.group(1), m.group(2)
        if m := re.fullmatch(r"\[(.+)\]", txt):
            self.tabla, self.prop, self.clase = MEDIDAS, m.group(1), "medida"
        elif m := re.fullmatch(r"(\w+)\[(.+?)\]\.(.+?)(\*?)", txt):
            self.tabla, self.jer, self.prop, self.clase = m.group(1), m.group(2), m.group(3), "nivel"
            self.activo = bool(m.group(4))
        elif m := re.fullmatch(r"(\w+)\[(.+)\]", txt):
            self.tabla, self.prop = m.group(1), m.group(2)
            self.clase = "medida" if self.tabla == MEDIDAS else "columna"
        else:
            errores.append(f"campo mal escrito: {texto}")
            return
        t = modelo.get(self.tabla)
        if t is None:
            errores.append(f"{texto}: la tabla {self.tabla} no existe")
        elif self.clase == "medida" and self.prop not in t["medidas"]:
            errores.append(f"{texto}: la medida no existe en {self.tabla}")
        elif self.clase == "columna" and self.prop not in t["columnas"]:
            errores.append(f"{texto}: la columna no existe en {self.tabla}")
        elif self.clase == "nivel" and self.prop not in t["jerarquias"].get(self.jer, []):
            errores.append(f"{texto}: la jerarquía o el nivel no existe en {self.tabla}")
        elif self.clase == "columna":
            self.tipo_dato = t["columnas"][self.prop]
        if agg:
            if self.clase != "columna":
                errores.append(f"{texto}: la agregación solo se aplica a columnas")
            self.clase, self.agg = "agregacion", agg

    def expr(self, fuente=None):
        ref = {"Source": fuente} if fuente else {"Entity": self.tabla}
        if self.clase == "medida":
            return {"Measure": {"Expression": {"SourceRef": ref}, "Property": self.prop}}
        if self.clase == "nivel":
            return {"HierarchyLevel": {"Expression": {"Hierarchy": {"Expression": {"SourceRef": ref}, "Hierarchy": self.jer}},
                                       "Level": self.prop}}
        col = {"Column": {"Expression": {"SourceRef": ref}, "Property": self.prop}}
        if self.clase == "agregacion":
            return {"Aggregation": {"Expression": col, "Function": AGREGACION[self.agg][0]}}
        return col

    @property
    def query_ref(self):
        if self.clase == "nivel":
            return f"{self.tabla}.{self.jer}.{self.prop}"
        if self.clase == "agregacion":
            return f"{AGREGACION[self.agg][1]}({self.tabla}.{self.prop})"
        return f"{self.tabla}.{self.prop}"

    def proyeccion(self):
        p = {"field": self.expr(), "queryRef": self.query_ref,
             "nativeQueryRef": f"{AGREGACION[self.agg][2]} {self.prop}" if self.clase == "agregacion" else self.prop}
        if self.nombre:
            p["displayName"] = self.nombre
        if self.activo:
            p["active"] = True
        return p


def campo(valor, modelo, errores):
    if isinstance(valor, dict):
        return Campo(valor["campo"], modelo, errores, valor.get("nombre"))
    return Campo(valor, modelo, errores)


# ------------------------------------------------------------------ utilidades PBIR
def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def num(v):
    return {"expr": {"Literal": {"Value": f"{v}D"}}}


def color(c):
    return {"solid": {"color": lit(c)}}


def color_medida(c):
    return {"solid": {"color": {"expr": c.expr()}}}


def props(sel=None, **kw):
    d = {"properties": kw}
    if sel:
        d["selector"] = {"id": sel}
    return d


def nombre_filtro(*partes):
    """Nombre estable y único: Filter + 24 hex derivados de la página, el visual y el campo."""
    return "Filter" + hashlib.sha1("/".join(partes).encode("utf-8")).hexdigest()[:24]


def filtro_visual(f, c, nombre):
    alias = "f"
    izq = c.expr(alias)
    if f.get("no_vacio"):
        cond = {"Not": {"Expression": {"Comparison": {"ComparisonKind": 0, "Left": izq, "Right": {"Literal": {"Value": "null"}}}}}}
    elif "max" in f:                                   # ComparisonKind 4 = menor o igual
        cond = {"Comparison": {"ComparisonKind": 4, "Left": izq, "Right": lit(f["max"])["expr"]}}
    else:
        cond = {"Comparison": {"ComparisonKind": 0, "Left": izq, "Right": lit(f["igual"])["expr"]}}
    return {"name": nombre, "field": c.expr(), "type": "Advanced",
            "filter": {"Version": 2, "From": [{"Name": alias, "Entity": c.tabla, "Type": 0}], "Where": [{"Condition": cond}]},
            "howCreated": "User"}


# ------------------------------------------------------------------ visuales
def construir_visual(v, pagina_id, orden, modelo, errores):
    tipo = v["tipo"]
    x, y, w, h = v["pos"]
    cont = {"$schema": ESQ_VISUAL, "name": v["id"],
            "position": {"x": x, "y": y, "z": orden if v.get("fondo") else (orden + 1) * 1000,
                         "height": h, "width": w, "tabOrder": orden * 1000}}
    vis = {"visualType": tipo}
    obj, vco = {}, {}
    campos = {rol: [campo(c, modelo, errores) for c in lista] for rol, lista in (v.get("campos") or {}).items()}
    todos = {c.texto: c for lista in campos.values() for c in lista}
    if campos:
        vis["query"] = {"queryState": {rol: {"projections": [c.proyeccion() for c in lista]} for rol, lista in campos.items()}}
    if v.get("orden"):
        c = todos.get(v["orden"]["campo"]) or campo(v["orden"]["campo"], modelo, errores)
        vis.setdefault("query", {})["sortDefinition"] = {
            "sort": [{"field": c.expr(), "direction": "Ascending" if v["orden"]["dir"] == "asc" else "Descending"}],
            "isDefaultSort": False}

    # ---- título, texto alternativo y fondo
    vco["general"] = [props(altText=lit(v["alt"]))]
    if v.get("fondo"):                                 # que un clic en el fondo no lo suba encima de lo que contiene
        vco["general"][0]["properties"]["keepLayerOrder"] = lit(True)
    if v.get("titulo"):
        vco["title"] = [props(show=lit(True), text=lit(v["titulo"]))]
    # Sin el subtítulo automático en inglés ("X and Y by Z", A6); "subtitulo" lo reemplaza por un texto o una medida
    if v.get("subtitulo"):
        s = v["subtitulo"]
        texto = {"expr": Campo(s, modelo, errores).expr()} if s.startswith("[") else lit(s)
        vco["subTitle"] = [props(show=lit(True), text=texto, fontSize=num(8), fontColor=color("#64748B"))]
    elif tipo not in ("shape", "textbox", "actionButton", "slicer"):
        vco["subTitle"] = [props(show=lit(False))]
    if v.get("kpi"):
        k = v["kpi"]
        rotulo = Campo(f"[Rótulo Estado K{k}]", modelo, errores)
        col = Campo(f"[Color Estado K{k}]", modelo, errores)
        vco["title"] = [props(show=lit(True), text={"expr": rotulo.expr()}, fontColor=color_medida(col),
                              fontSize=num(9), bold=lit(True), titleWrap=lit(True))]

    if tipo == "shape":
        obj["shape"] = [props(tileShape=lit("rectangle"))]
        obj["fill"] = [props("default", fillColor=color(v["color"]), transparency=num(0))]
        obj["outline"] = [props(show=lit(False))]        # sin selector: con "default" Desktop sigue pintando el borde
        vco["background"] = [props(show=lit(False))]
        vco["padding"] = [props(top=num(0), bottom=num(0), left=num(0), right=num(0))]
    elif tipo == "textbox":
        obj["general"] = [props(paragraphs=parrafos(v))]
        if v.get("caja"):
            vco["background"] = [props(show=lit(True), color=color(v["caja"]["color"]), transparency=num(0))]
            # el radio solo se aplica si hay borde: sin color de borde propio, usa el del relleno
            vco["border"] = [props(show=lit(True), color=color(v["caja"].get("borde", v["caja"]["color"])),
                                   radius=num(v["caja"]["radio"]))]
        if v.get("margen"):
            arriba, lados = v["margen"]
            vco["padding"] = [props(top=num(arriba), bottom=num(0), left=num(lados), right=num(lados))]
    elif tipo == "actionButton":
        obj["text"] = [props(show=lit(True)),
                       props("default", text=lit(v["texto"]), fontSize=num(11), fontColor=color("#0F2942"),
                             horizontalAlignment=lit("center"))]
        obj["icon"] = [props(show=lit(False))]
        obj["fill"] = [props(show=lit(True)), props("default", fillColor=color("#FFFFFF"))]
        obj["outline"] = [props(show=lit(False))]
        vco["visualLink"] = [props(show=lit(True), type=lit(v["accion"]))]
    elif tipo == "cardVisual":
        tarjeta(v, obj, vco, modelo, errores)
    elif tipo == "card":
        tarjeta_clasica(v, obj, vco)
    elif tipo == "image":
        # Iteración 5: imagen registrada en RegisteredResources (respaldo nativo §5.3); el archivo lo copia main()
        archivo = recurso_imagen(v["imagen"])
        obj["image"] = [props(sourceType=lit("image"), sourceFile={"image": {
            "name": lit(Path(v["imagen"]).name),
            "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": archivo}}},
            "scaling": lit("Fit")}})]
        obj["imageScaling"] = [props(imageScalingType=lit("Fit"))]
    elif tipo == "pythonVisual":
        # Iteración 5: el script es el mismo archivo que corre fuera de Power BI (una sola fuente)
        obj["script"] = [props(source=lit((RAIZ / v["script"]).read_text(encoding="utf-8")), provider=lit("Python"))]
    elif tipo == "slicer":
        obj["data"] = [props(mode=lit("Dropdown"))]
        obj["header"] = [props(show=lit(not v.get("compacto")), text=lit(v["encabezado"]))]
        lados = num(0 if v.get("compacto") else 8)
        vco["padding"] = [props(top=num(8), bottom=num(8), left=lados, right=lados)]
        if v.get("compacto"):                          # solo la lista: el rótulo es un cuadro de texto a la izquierda
            obj["items"] = [props(textSize=num(8), fontColor=color("#0F2942"))]
            obj["dropdown"] = [props(borderColor=color("#E2E8F0"), borderRadius=lit(4), iconColor=color("#64748B"))]
            vco["background"] = [props(show=lit(False))]
            vco["border"] = [props(show=lit(False))]
        vis["syncGroup"] = {"groupName": v["sincronizar"], "fieldChanges": True, "filterChanges": True}
        if v.get("seleccion"):
            c = campos["Values"][0]
            obj["general"] = [props(filter={"filter": {
                "Version": 2, "From": [{"Name": "d", "Entity": c.tabla, "Type": 0}],
                "Where": [{"Condition": {"In": {"Expressions": [c.expr("d")],
                                                "Values": [[lit(s)["expr"]] for s in v["seleccion"]]}}}]}})]
    else:
        expansion = grafico(v, tipo, obj, vco, campos, todos, modelo, errores)
        if expansion:
            vis["expansionStates"] = expansion
            # A4-bis: así lo guardó Desktop tras "Expandir → Todo": active = true en los niveles abiertos
            # (todos menos el último) y false en el último. Sin "active", la matriz abre solo en el primer nivel.
            filas = vis["query"]["queryState"]["Rows"]["projections"]
            for i, p in enumerate(filas):
                p["active"] = i < len(filas) - 1

    if v.get("filtros"):
        lista = []
        for f in v["filtros"]:
            c = campo(f["campo"], modelo, errores)
            lista.append(filtro_visual(f, c, nombre_filtro(pagina_id, v["id"], f["campo"])))
        cont["filterConfig"] = {"filters": lista}
    if obj:
        vis["objects"] = obj
    vis["visualContainerObjects"] = vco
    cont["visual"] = vis
    return cont


def tarjeta_clasica(v, obj, vco):
    """A1-bis: tarjeta clásica de la cabecera. La tarjeta nueva (cardVisual) tiene tres fondos propios (layout,
    cardCalloutArea y fillCustom) y seguía pintando un recuadro blanco; la clásica solo tiene el fondo del contenedor.
    Valor en blanco y etiqueta (displayName del campo) en gris claro, sobre la franja azul."""
    pildora = v.get("estilo") == "pildora"             # barra del rediseño: solo el valor; el rótulo está en la píldora
    obj["labels"] = [props(color=color("#FFFFFF"), fontSize=num(8 if pildora else 12), bold=lit(pildora))]
    obj["categoryLabels"] = [props(show=lit(not pildora), color=color("#D6E0EB"), fontSize=num(9))]
    obj["wordWrap"] = [props(show=lit(False))]
    vco["background"] = [props(show=lit(False))]
    vco["border"] = [props(show=lit(False))]
    vco["title"] = [props(show=lit(False))]
    vco["padding"] = [props(top=num(0), bottom=num(0), left=num(0), right=num(0))]


def tarjeta(v, obj, vco, modelo, errores):
    estilo = v.get("estilo")
    pad = num(8)
    if estilo == "cabecera":
        # A1: la tarjeta nueva pinta su recuadro (fillCustom) en blanco por defecto (tema Fluent2), y el texto de la
        # cabecera es blanco: quedaba blanco sobre blanco. Sin relleno, el texto se ve sobre la franja azul.
        obj["fillCustom"] = [props("default", show=lit(False))]
        obj["value"] = [props("default", fontSize=num(12), fontColor=color("#FFFFFF"), horizontalAlignment=lit("left"))]
        obj["label"] = [props("default", show=lit(True), text=lit(v["etiqueta"]), fontSize=num(9), fontColor=color("#D6E0EB"),
                              horizontalAlignment=lit("left"))]
        obj["spacing"] = [props("default", verticalSpacing=num(0))]
        vco["background"] = [props(show=lit(False))]
        vco["border"] = [props(show=lit(False))]
        pad = num(0)
    elif estilo == "hallazgo":
        # 10 pt y ajuste de línea: dos renglones caben en la franja de 44 px (A9)
        obj["value"] = [props("default", fontSize=num(10), bold=lit(False), textWrap=lit(True), fontColor=color("#0F2942"),
                              horizontalAlignment=lit("left"))]
        obj["label"] = [props("default", show=lit(False))]
        obj["accentBar"] = [props("default", show=lit(True), position=lit("Left"), width=num(4), color=color("#0F2942"))]
        pad = num(0)
    elif estilo in ("valor", "insignia"):
        # piezas sobre un fondo propio (caja): sin marco ni etiqueta. La insignia toma el texto y el color de las
        # medidas del semáforo; su relleno es el mismo color casi transparente, así cambia con los filtros. El relleno
        # es el de la tarjeta (fillCustom): el fondo del contenedor no se pinta con un color que viene de una medida.
        p = {"valor": dict(fontSize=num(21), bold=lit(True), fontColor=color("#0F2942"), horizontalAlignment=lit("left")),
             "insignia": dict(fontSize=num(8), bold=lit(True), horizontalAlignment=lit("center"))}[estilo]
        obj["fillCustom"] = [props("default", show=lit(False))]
        if estilo == "insignia":
            tono = color_medida(Campo(v["color_estado"], modelo, errores))
            p["fontColor"] = tono
            obj["fillCustom"] = [props("default", show=lit(True), fillColor=tono, transparency=num(92))]
            obj["shapeCustomRectangle"] = [props("default", tileShape=lit("pill"))]
        obj["cardCalloutArea"] = [props(show=lit(False))]     # los otros dos fondos blancos de la tarjeta nueva (A1-bis)
        obj["value"] = [props("default", showBlankAs=lit("—"), **p)]
        obj["label"] = [props("default", show=lit(False))]
        vco["background"] = [props(show=lit(False))]
        vco["border"] = [props(show=lit(False))]
        pad = num(0)
    else:
        grande = v.get("tamano_valor") or (20 if v.get("kpi") else 28)
        obj["value"] = [props("default", fontSize=num(grande), showBlankAs=lit("—"))]
        obj["label"] = [props("default", show=lit(True), text=lit(v["etiqueta"]), fontSize=num(9), textWrap=lit(True))]
    if v.get("formato_valor"):
        obj["value"][0]["properties"]["customFormatString"] = lit(v["formato_valor"])
    obj["outline"] = [props("default", show=lit(False))]
    obj["padding"] = [props("default", paddingUniform=num({"cabecera": 2, "hallazgo": 4, None: 8}.get(estilo, 0)))]
    obj["layout"] = [props("default", paddingUniform=num(0))]
    if estilo in ("valor", "insignia"):
        obj["layout"] = [props("default", paddingUniform=lit(0), backgroundShow=lit(False))]
        obj["padding"] = [props("default", paddingSelection=lit("Custom"), topMargin=lit(0), bottomMargin=lit(0),
                                leftMargin=lit(0), rightMargin=lit(0))]
    vco["padding"] = [props(top=pad, bottom=pad, left=pad, right=pad)]


def selector(d, todos, v, errores):
    """{campo, igual}: un valor de la columna (serie o categoría). {campo}: la medida completa."""
    c = todos.get(d["campo"])
    if c is None:
        errores.append(f"{v['id']}: colores o etiquetas nombra {d['campo']}, que no está en el visual")
        return None
    if "igual" not in d:
        return {"metadata": c.query_ref}
    return {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": c.expr(), "Right": lit(d["igual"])["expr"]}}}]}


def grafico(v, tipo, obj, vco, campos, todos, modelo, errores):
    if "leyenda" in v:
        obj["legend"] = [props(show=lit(bool(v["leyenda"])))]
    if tipo in ("lineChart", "lineClusteredColumnComboChart"):
        # líneas rectas: el tema base Fluent2 las suaviza (lineChartType = smooth, A7)
        obj["lineStyles"] = [props(lineChartType=lit("linear"))]
    if tipo == "lineChart":
        obj["labels"] = [props(show=lit(False))]
        if v.get("area"):
            obj["lineStyles"][0]["properties"].update(areaShow=lit(True), areaMatchStrokeColor=lit(True), strokeWidth=num(2))
    if v.get("eje_continuo"):
        # eje de fecha continuo: requisito del pronóstico (panel Análisis → Previsión, §5.1)
        obj["categoryAxis"] = [props(axisType=lit("Scalar"))]
    if tipo == "lineClusteredColumnComboChart":
        # Eje Y fijo (eje_y: [inicio, fin]) y el secundario oculto con la MISMA escala: la meta (Y2) se lee contra las columnas
        eje = v.get("eje_y") or [0]
        ini, fin = eje[0], (eje[1] if len(eje) > 1 else None)
        ejes = {"secShow": lit(False), "start": num(ini), "secStart": num(ini)}
        if fin is not None:
            ejes.update(end=num(fin), secEnd=num(fin))
        else:                                             # sin fin fijo, cada eje elegía su máximo y la meta salía desplazada
            ejes = {"start": num(ini), "secShow": lit(False), "sharedAxis": lit(True)}
        obj["categoryAxis"] = [props(innerPadding=lit(20))]   # columnas anchas: si la etiqueta no cabe dentro, Power BI la oculta
        obj["valueAxis"] = [props(**ejes)]
        # Etiquetas solo en las columnas (valor real), dentro de la columna para no chocar con la línea de meta (A5)
        obj["labels"] = [props(show=lit(True), labelPosition=lit("InsideEnd"), color=color("#FFFFFF"), fontSize=num(8),
                               enableBackground=lit(False))]     # el tema Fluent2 les pone un recuadro gris
        for c in campos.get("Y2", []):
            obj["labels"].append({"properties": {"showSeries": lit(False)}, "selector": {"metadata": c.query_ref}})
            obj["lineStyles"].append({"properties": {"lineStyle": lit("dashed"), "showMarker": lit(False)},
                                      "selector": {"metadata": c.query_ref}})
        if v.get("eje_y_oculto"):                     # el valor está escrito en cada columna
            obj["valueAxis"][0]["properties"].update(show=lit(False), gridlineShow=lit(False))
            obj["labels"][0]["properties"]["labelPosition"] = lit("InsideCenter")
    metas = [c for rol in ("Y", "Y2") for c in campos.get(rol, []) if c.prop.startswith("Meta K")]
    colores = [{"campo": c.texto, "color": ACENTO} for c in metas if tipo in ("lineChart", "lineClusteredColumnComboChart")]
    colores += v.get("colores") or []
    if colores:
        obj["dataPoint"] = [{"properties": {"fill": color(c["color"])}, "selector": selector(c, todos, v, errores)} for c in colores]
        if tipo == "lineClusteredColumnComboChart":    # con colores por categoría, la columna base toma el color de aquí
            base = [c["color"] for c in v.get("colores") or [] if "igual" not in c]
            obj["dataPoint"][:0] = [props(defaultColor=color(c)) for c in base[:1]]
        if v.get("area"):
            obj["dataPoint"].insert(0, props(transparency=num(88)))
    if v.get("etiquetas"):                             # color de etiqueta por serie o categoría
        con = [e["igual"] for e in v["etiquetas"]]
        if tipo == "hundredPercentStackedColumnChart": # y las series que no se nombran quedan sin etiqueta
            obj["categoryAxis"] = [props(innerPadding=lit(35))]
            obj["labels"] = [props(show=lit(True), labelPosition=lit("InsideCenter"), fontSize=num(8), labelPrecision=lit(1),
                                   showAll=lit(True), enableBackground=lit(False))]
            obj["labels"] += [{"properties": {"showSeries": lit(False)}, "selector": selector(c, todos, v, errores)}
                              for c in v["colores"] if c["igual"] not in con]
        obj["labels"] += [{"properties": {"showSeries": lit(True), "color": color(e["color"])}, "selector": selector(e, todos, v, errores)}
                          for e in v["etiquetas"]]
    if v.get("rotulos_fin"):                           # nombre de la serie al final de la línea, en vez de leyenda
        obj["seriesLabels"] = [props(show=lit(True), seriesPosition=lit("Right"), textSize=num(8), bold=lit(True),
                                     enableBackground=lit(False), leaderLines=lit(False),
                                     seriesMatchColor=lit(not metas), **({"seriesColor": color("#8A5A00")} if metas else {}))]
    if v.get("sin_marco"):                             # el gráfico va dentro de una caja que ya tiene título y borde
        for parte in ("background", "border", "title"):
            vco[parte] = [props(show=lit(False))]
        vco["padding"] = [props(top=num(0), bottom=num(0), left=num(0), right=num(0))]
    if v.get("unidades") == "millones":
        obj.setdefault("valueAxis", [props()])[0]["properties"]["labelDisplayUnits"] = num(1000000)
        obj["labels"] = obj.get("labels") or [props()]
        obj["labels"][0]["properties"]["labelDisplayUnits"] = num(1000000)
    if tipo == "scatterChart":
        # eje X = categoryAxis, eje Y = valueAxis; títulos de eje porque la dispersión no tiene leyenda (A8)
        for objeto, eje in (("categoryAxis", v.get("eje_x") or {}), ("valueAxis", v.get("eje_y") or {})):
            p = {"showAxisTitle": lit(True), "titleText": lit(eje["titulo"])} if eje.get("titulo") else {}
            if eje.get("unidades") == "millones":
                p["labelDisplayUnits"] = num(1000000)
            if eje.get("log"):
                p["logAxisScale"] = lit(True)
            if p:
                obj[objeto] = [props(**p)]
    if tipo in ("tableEx", "pivotTable"):
        vco["visualHeader"] = [props(showFilterRestatementButton=lit(False))]
        expansion = tabla_formato(v, tipo, obj, campos, todos, errores)
        filas = []
        for objetivo, fuente in (v.get("color_texto") or {}).items():
            c_obj = todos.get(objetivo)
            if c_obj is None:
                errores.append(f"{v['id']}: color_texto apunta a {objetivo}, que no está en el visual")
                continue
            c_col = Campo(fuente, modelo, errores)
            filas.append({"properties": {"fontColor": color_medida(c_col)},
                          "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": c_obj.query_ref}})
        # Entrada base sin selector: color de letra explícito para TODAS las celdas (A3) y ajuste de línea;
        # las entradas con selector solo cambian el color de las columnas de estado
        obj["values"] = [props(fontColorPrimary=color("#0F2942"), fontColorSecondary=color("#0F2942"),
                               wordWrap=lit(True))] + filas
        return expansion


def tabla_formato(v, tipo, obj, campos, todos, errores):
    """Anchos fijos (anchos: {campo: px}), totales y, en la matriz, niveles abiertos al cargar (expandir: true)."""
    enc = {"wordWrap": lit(True)}
    if v.get("anchos"):
        # Sin autoajuste: con nombres de UE largos la última columna quedaba fuera del visual (A3)
        enc.update(autoSizeColumnWidth=lit(False), columnAdjustment=lit("fixedWidth"))
        obj["columnWidth"] = []
        for texto, px in v["anchos"].items():
            c = todos.get(texto)
            if c is None:
                errores.append(f"{v['id']}: anchos nombra {texto}, que no está en el visual")
                continue
            obj["columnWidth"].append({"properties": {"value": num(px)}, "selector": {"metadata": c.query_ref}})
        filas = {c.texto for c in campos.get("Rows", [])} if tipo == "pivotTable" else set()
        ancho_total = sum(px for t, px in v["anchos"].items() if t not in filas) +             max((px for t, px in v["anchos"].items() if t in filas), default=0)
        if ancho_total > v["pos"][2] - 32:     # 16 px de relleno + barra de desplazamiento
            errores.append(f"{v['id']}: los anchos suman {ancho_total} px y el visual mide {v['pos'][2]} px")
    obj["columnHeaders"] = [props(**enc)]
    if v.get("totales") is False:
        if tipo == "tableEx":
            obj["total"] = [props(totals=lit(False))]
        else:
            obj["subTotals"] = [props(rowSubtotals=lit(False))]
    if tipo == "pivotTable" and v.get("expandir"):
        filas = campos.get("Rows", [])
        obj["rowHeaders"] = [props(stepped=lit(True), showExpandCollapseButtons=lit(True))]
        # A4-bis: isPinned = "expandir todo" en ese nivel (copiado del visual.json que guardó Desktop);
        # isCollapsed no abre la matriz
        return [{"roles": ["Rows"],
                 "levels": [{"queryRefs": [c.query_ref], "identityKeys": [c.expr()], "isPinned": True}
                            for c in filas[:-1]],
                 "root": {}}]
    return None


ESTILOS = {                                            # (fuente, tamaño, color, negrita) de los cuadros de texto
    "titulo":    ("Segoe UI Semibold", "18pt", "#FFFFFF", False),     # título de la página, sobre la franja oscura
    "barra":     ("Segoe UI", "13.5pt", "#FFFFFF", True),             # título de la página en la barra de 44 px
    "subtitulo": ("Segoe UI Semibold", "11pt", "#0F2942", False),     # subtítulo de las notas
    "normal":    ("Segoe UI", "10pt", "#0F2942", False),
    "tarjeta":   ("Segoe UI Semibold", "10pt", "#0F2942", False),     # título de una caja
    "contexto":  ("Segoe UI", "8pt", "#64748B", False),
    "leyenda":   ("Segoe UI", "8pt", "#0F2942", False),
    "pildora":   ("Segoe UI", "8pt", "#E2E8F0", False),
}


def parrafos(v):
    """Cada párrafo es un texto, {estilo, t} o {estilo, tramos: [{t, color, negrita}]}; alinear: left/center/right."""
    out = []
    for p in v["texto"]:
        p = p if isinstance(p, dict) else {"estilo": "normal", "t": p}
        fuente, tam, tono, negrita = ESTILOS[p["estilo"]]
        tramos = []
        for r in p.get("tramos") or [p]:
            estilo = {"fontFamily": fuente, "fontSize": tam, "color": r.get("color", tono)}
            if r.get("negrita", negrita):
                estilo["fontWeight"] = "bold"
            tramos.append({"value": r["t"], "textStyle": estilo})
        out.append({"textRuns": tramos, "horizontalTextAlignment": p.get("alinear", "left")})
    return out


def titulo_pagina(pag):
    barra = "barra" in pag["comunes"]                     # rediseño: barra de 44 px
    return {"id": "titulo_pagina", "tipo": "textbox", "pos": pag.get("titulo_pos") or ([16, 6, 640, 32] if barra else [16, 4, 528, 48]),
            "margen": [4, 0] if barra else None, "alt": f"Título de la página: {pag['titulo']}",
            "texto": [{"estilo": "barra" if barra else "titulo", "t": pag["titulo"]}]}


# ------------------------------------------------------------------ páginas
def construir_pagina(pag, conf, modelo, errores):
    lista = []
    for bloque in pag.get("comunes", []):
        for v in conf["comunes"][bloque]:
            if v["id"] == "periodo" and pag.get("sin_periodo") or v["id"] in pag.get("omitir", []):
                continue
            lista.append(v)
            if v["id"] == "fondo_cabecera":
                lista.append(titulo_pagina(pag))
    lista += pag["visuales"]
    ids = [v["id"] for v in lista]
    for d in {i for i in ids if ids.count(i) > 1}:
        errores.append(f"{pag['id']}: id de visual repetido: {d}")
    visuales = [(v, construir_visual(v, pag["id"], i, modelo, errores)) for i, v in enumerate(lista)]
    # alto: página más alta que el lienzo (se recorre con desplazamiento vertical; ajustada al ancho)
    lienzo = {**conf["lienzo"], "alto": pag.get("alto", conf["lienzo"]["alto"])}
    revisar_lienzo(pag["id"], lista, lienzo, errores)

    page = {"$schema": ESQ_PAGINA, "name": pag["id"], "displayName": pag["nombre"],
            "displayOption": "FitToWidth" if "alto" in pag else "FitToPage",
            "height": lienzo["alto"], "width": lienzo["ancho"]}
    if pag.get("oculta"):
        page["visibility"] = "HiddenInViewMode"
    if pag.get("obtener_detalles"):
        od = pag["obtener_detalles"]
        c = campo(od["campo"], modelo, errores)
        nf = nombre_filtro(pag["id"], "obtener_detalles", od["campo"])
        page["filterConfig"] = {"filters": [{"name": nf, "field": c.expr(), "type": "Categorical", "howCreated": "Drillthrough"}]}
        page["pageBinding"] = {"name": "Pod", "type": "Drillthrough",
                               "acceptsFilterContext": "Default" if od.get("mantener_filtros") else "None",
                               "parameters": [{"name": "Param_" + nf, "boundFilter": nf, "fieldExpr": c.expr()}]}
    if pag.get("sin_filtro_de_anio"):
        for t in pag["sin_filtro_de_anio"]:
            if t not in ids:
                errores.append(f"{pag['id']}: sin_filtro_de_anio nombra {t}, que no está en la página")
        page["visualInteractions"] = [{"source": "seg_anio", "target": t, "type": "NoFilter"} for t in pag["sin_filtro_de_anio"]]
    return page, visuales


def revisar_lienzo(pid, lista, lienzo, errores):
    """Ningún visual fuera del lienzo; ninguna superposición salvo las formas marcadas fondo: true."""
    rects = []
    for v in lista:
        x, y, w, h = v["pos"]
        if x < 0 or y < 0 or x + w > lienzo["ancho"] or y + h > lienzo["alto"]:
            errores.append(f"{pid}/{v['id']}: fuera del lienzo {v['pos']}")
        if not v.get("fondo"):
            rects.append((v["id"], x, y, x + w, y + h))
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            if a[1] < b[3] and b[1] < a[3] and a[2] < b[4] and b[2] < a[4]:
                errores.append(f"{pid}: {a[0]} se superpone con {b[0]}")


# ------------------------------------------------------------------ tema, imágenes y escritura
IMAGENES = {}   # ruta en el repo → nombre del archivo registrado (con hash, como el tema)


def recurso_imagen(ruta):
    origen = RAIZ / ruta
    assert origen.exists(), f"falta la imagen {ruta}"
    nombre = f"{origen.stem}-{hashlib.sha1(origen.read_bytes()).hexdigest()[:8]}{origen.suffix}"
    IMAGENES[ruta] = nombre
    return nombre


def registrar_tema():
    contenido = TEMA.read_bytes()
    tema = json.loads(contenido)
    nombre = tema["name"]
    # el sufijo cambia solo si cambia el tema (Desktop guarda en caché los temas por nombre)
    archivo = f"{nombre}-{hashlib.sha1(contenido).hexdigest()[:8]}.json"
    tema["name"] = archivo                       # dentro del tema el nombre lleva .json, igual que en report.json
    carpeta = INFORME / "StaticResources" / "RegisteredResources"
    for viejo in carpeta.glob("*.json"):               # el único .json de la carpeta es el tema (también si cambió de nombre)
        viejo.unlink()
    escribir_json(carpeta / archivo, tema)
    for ruta, img in IMAGENES.items():
        stem = Path(ruta).stem
        for viejo in carpeta.glob(f"{stem}-*{Path(ruta).suffix}"):
            viejo.unlink()
        shutil.copyfile(RAIZ / ruta, carpeta / img)
    ruta = DEF / "report.json"
    rep = json.loads(ruta.read_text(encoding="utf-8"))
    base = rep["themeCollection"]["baseTheme"]
    rep["themeCollection"]["customTheme"] = {"name": archivo, "reportVersionAtImport": base["reportVersionAtImport"],
                                             "type": "RegisteredResources"}
    paquetes = [p for p in rep.get("resourcePackages", []) if p["type"] != "RegisteredResources"]
    paquetes.append({"name": "RegisteredResources", "type": "RegisteredResources",
                     "items": [{"name": archivo, "path": archivo, "type": "CustomTheme"}]
                     + [{"name": img, "path": img, "type": "Image"} for img in IMAGENES.values()]})
    rep["resourcePackages"] = paquetes
    escribir_json(ruta, rep)


def escribir_json(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def conservar_de_desktop(ruta, v, cont):
    """conservar: [objeto] — copia ese objeto del visual.json actual (guardado por Desktop) al nuevo. Sirve para lo que
    PBIR no documenta y el equipo configura a mano, como el pronóstico (forecast.transform, panel Análisis)."""
    if not v.get("conservar") or not ruta.exists():
        return
    viejos = json.loads(ruta.read_text(encoding="utf-8")).get("visual", {}).get("objects", {})
    for nombre in v["conservar"]:
        if nombre in viejos:
            cont["visual"].setdefault("objects", {})[nombre] = viejos[nombre]
            print(f"  conservado de Desktop: {v['id']}.{nombre}")


def pronostico(v, cont):
    """pronostico: {longitud, omitir} — previsión ETS del panel Análisis (estacionalidad 12, IC 95 %). El catálogo PBIR
    marca forecast.transform como "unknown": esta forma es la que Desktop guardó en v1_prueba el 11/12/2026."""
    p = v.get("pronostico")
    if not p:
        return
    medida = cont["visual"]["query"]["queryState"]["Y"]["projections"][0]["queryRef"]
    par = lambda nombre, valor: {"Literal": {"Value": valor}, "Name": nombre}
    cont["visual"].setdefault("objects", {})["forecast"] = [{
        "properties": {
            "show": lit(True),
            "displayName": lit("Forecast 1"),
            "transform": {"algorithm": "Forecast", "parameters": [
                par("Unit", "7D"),  # copiado tal cual de Desktop
                par("ForecastLength", f"{p['longitud']}D"),
                par("IgnoreLast", f"{p['omitir']}D"),
                par("ConfidenceLevel", "0.95D"),
                par("MaxSeasonality", "12D")]}},
        "selector": {"metadata": medida, "id": "1"}}]


def validar():
    cli = shutil.which("powerbi-report-author")
    assert cli, "no se encontró powerbi-report-author (npm install -g @microsoft/powerbi-report-authoring-cli)"
    r = subprocess.run([cli, "validate", str(INFORME)], capture_output=True, text=True, encoding="utf-8")
    datos = json.loads(r.stdout)["data"]
    for codigo, d in datos.get("diagnostics", {}).items():
        for it in d["items"]:
            print(f"  [{d['severity']}] {codigo}: {it['message']}")
    print(f"validate: {datos['result']} · {datos['errorCount']} errores · {datos['warningCount']} avisos")
    return datos["errorCount"]


def main():
    conf = yaml.safe_load(YAML.read_text(encoding="utf-8"))
    modelo = leer_modelo()
    errores, paginas = [], []
    for pag in conf["paginas"]:
        paginas.append((pag, *construir_pagina(pag, conf, modelo, errores)))
    if errores:
        print("No se escribió nada. Problemas en informe/paginas.yaml:\n  " + "\n  ".join(dict.fromkeys(errores)))
        sys.exit(1)

    carpeta = DEF / "pages"
    for pag, _, visuales in paginas:
        for v, cont in visuales:
            conservar_de_desktop(carpeta / pag["id"] / "visuals" / v["id"] / "visual.json", v, cont)
            pronostico(v, cont)
    if carpeta.exists():
        shutil.rmtree(carpeta)
    for pag, page, visuales in paginas:
        escribir_json(carpeta / pag["id"] / "page.json", page)
        for v, cont in visuales:
            escribir_json(carpeta / pag["id"] / "visuals" / v["id"] / "visual.json", cont)
    escribir_json(carpeta / "pages.json", {"$schema": ESQ_PAGINAS, "pageOrder": [p["id"] for p, *_ in paginas],
                                            "activePageName": paginas[0][0]["id"]})
    registrar_tema()
    total = sum(len(v) for *_, v in paginas)
    print(f"{len(paginas)} páginas y {total} visuales escritos en {carpeta.relative_to(RAIZ)}")
    if validar():
        sys.exit(1)


if __name__ == "__main__":
    main()
