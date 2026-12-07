# Especificación Técnica de Ingeniería de Datos — Iteración 2
**TF Inteligencia de Negocios (100000I62N) · UTP · 2026-2**
**Arquitectura A · Opción B (Sector público) · GORE Ica y gobiernos locales con unidades ejecutoras en Ica · 2021–2026**

> **Cómo está pensado este documento.** Todo el código depende de **tres registros de mapeo** (`pMapaGasto`, `pMapaIngreso`, `pMapaPI`) y de una lista de alias (`pAliasColumnas`). Los nombres de columna que aparecen ahí son **supuestos ⚠️** basados en la estructura habitual de la Consulta Amigable del MEF. Primero se corre la **Fase 0**, que muestra los nombres reales; luego se corrigen **solo esos registros**, sin tocar el resto del código.
>
> **Nota sobre las medidas.** El encargo pide "12 medidas", pero su propia lista suma 13 (5 base + 5 de tiempo + 3 de cruce). Se entregan las 13, más 2 medidas auxiliares ocultas. Así el criterio 4 (que exige 10 o más) queda cubierto con margen.

---

## 1. Definición estratégica y ficha de KPI (Criterio 1 · 2 pts)

### 1.1 Usuarios y decisiones que respalda el tablero

| Usuario | Rol | Decisiones que toma con el tablero | Frecuencia |
|---|---|---|---|
| **Gerente Regional de Planeamiento, Presupuesto y Acondicionamiento Territorial (GRPPAT) – GORE Ica** | Usuario principal | Reasignar el PIM entre unidades ejecutoras y funciones (modificaciones presupuestales); emitir alertas a las unidades con bajo avance; priorizar proyectos para el cierre del año | Mensual, con más intensidad de setiembre a diciembre |
| **Gerentes municipales** (43 municipalidades de Ica) | Usuarios secundarios | Acelerar o reprogramar la ejecución; fortalecer la recaudación propia; decidir qué proyectos continuar o cerrar | Mensual |
| **Oficina de Programación Multianual de Inversiones (OPMI) – GORE Ica** | Usuario técnico | Seguimiento de la cartera por CUI; detectar proyectos con brecha entre costo y devengado acumulado | Trimestral |

### 1.2 Seis preguntas de negocio

| # | Pregunta | Qué cruza | Dónde se responde |
|---|---|---|---|
| P1 | ¿Qué unidades ejecutoras (GORE frente a municipalidades) y qué funciones explican el menor % de avance de ejecución entre 2021 y 2026, y cuánto PIM quedó sin ejecutar cada año? | F1 · Entidad · Función | Página 2 (detalle) + árbol de descomposición |
| P2 | ¿Cuánto del gasto anual se concentra en el último trimestre? ¿Ese patrón estacional se ha corregido? ¿Qué devengado mensual se proyecta para 2027, con intervalo de confianza del 95 %? | F1 · Calendario · ETS | Página 3 (tendencia y pronóstico) |
| P3 | Controlando por PIM, función, fuente y nivel de gobierno, ¿cuánto explica la recaudación del mes y la del mes anterior el devengado mensual de cada unidad ejecutora? | F1 × F2 · regresión | Página 3 (regresión + influenciadores clave) |
| P4 | ¿Qué proyectos (CUI) concentran el saldo no ejecutado, y cuál es su brecha entre el costo actualizado y el devengado acumulado? | F1 × F3 | Página 2 (tabla de proyectos con formato condicional) |
| P5 | ¿Qué tan dependiente es el gasto de cada unidad de las transferencias (canon, FONCOMUN, recursos ordinarios) frente a la recaudación propia? | F2 × F1 · Fuente/Rubro | Página 2 (ratio de cobertura por grupo de recurso) |
| P6 | Al último mes cerrado de 2026, ¿el avance acumulado (YTD) va por encima o por debajo del mismo periodo de los años anteriores? ¿Qué unidades están en riesgo de cerrar 2026 por debajo de la meta? | F1 · inteligencia de tiempo | Página 1 (resumen ejecutivo, tarjetas contra meta) |

### 1.3 Ficha técnica de 8 KPI (Balanced Scorecard)

> Las metas son **propuestas**. En el avance 1 conviene recalibrarlas con la línea base 2021–2025 que arroje el modelo, y explicar ese ajuste en la sustentación. En la tabla, el texto entre corchetes (por ejemplo, `[Devengado YTD]`) es una medida DAX.

| Código | Perspectiva BSC | KPI | Fórmula DAX conceptual | Unidad | Frecuencia | Meta | Fuente |
|---|---|---|---|---|---|---|---|
| **K1** | Presupuestal / Financiera | % de avance de ejecución | `DIVIDE([Devengado YTD], [PIM Vigente])` | % | Mensual | ≥ 40 % a junio · ≥ 90 % al cierre | F1 |
| **K2** | Presupuestal / Financiera | Saldo no ejecutado sobre el PIM | `DIVIDE([Saldo Presupuestal], [PIM Vigente])` | % | Mensual | ≤ 10 % al cierre | F1 |
| **K3** | Ciudadano / Territorial | % de unidades ejecutoras con avance < 70 % | `DIVIDE(COUNTROWS(FILTER(VALUES(Dim_Entidad_UE[SEC_EJEC]), [% Avance Ejecución] < 0.70)), COUNTROWS(VALUES(Dim_Entidad_UE[SEC_EJEC])))` | % | Mensual (cierre anual) | ≤ 20 % de las unidades | F1 |
| **K4** | Ciudadano / Territorial | Participación del gasto en funciones sociales (saneamiento, salud, educación y protección social) | `DIVIDE(CALCULATE([Devengado Total], Dim_ClasificadorFuncional[EsFuncionSocial] = TRUE()), [Devengado Total])` | % | Mensual | ≥ 40 % | F1 |
| **K5** | Procesos internos de ejecución | Concentración del devengado en el 4.º trimestre | `DIVIDE(CALCULATE([Devengado Total], Dim_Calendario[Trimestre] = "T4"), CALCULATE([Devengado Total], ALLEXCEPT(Dim_Calendario, Dim_Calendario[Año])))` | % | Anual (solo años cerrados) | ≤ 35 % | F1 |
| **K6** | Procesos internos de ejecución | Variación interanual del devengado acumulado | `[Variación Interanual % (YoY)]` | % | Mensual | ≥ +5 % | F1 |
| **K7** | Capacidad de inversión | % de ejecución de proyectos de inversión | `[% Ejecución Proyectos de Inversión]` | % | Mensual | ≥ 80 % al cierre | F1 + F3 |
| **K8** | Capacidad de inversión | Cobertura de la recaudación propia sobre el gasto | `CALCULATE([Ratio Cobertura Ingreso/Gasto], Dim_FuenteRubro[GrupoRecurso] IN {"Impuestos municipales", "Recursos directamente recaudados"})` | % | Mensual | ≥ línea base 2021–2025 + 2 pp | F2 + F1 |

---

## 2. Ingeniería ETL en Power Query y lenguaje M (Criterio 2 · 3 pts)

### 2.0 Preparación y orden de ejecución

1. Descargar los CSV oficiales en tres carpetas, **una por fuente**: `C:\TF_IN\datos\F1_gasto\`, `...\F2_ingreso\` y `...\F3_proyectos\`. No hay que renombrar los archivos, pero en cada carpeta debe quedar **un solo archivo por año y variante** (no mezclar con los "Trimestral" ni con versiones viejas).
2. En Power BI Desktop, ir a *Archivo → Opciones → Archivo actual → Carga de datos* y **desactivar** "Detectar tipos de columna" y "Fecha/hora automática". El modelo usa su propio calendario.
3. Crear grupos de consultas y respetar la tabla de carga:

| Grupo | Consultas | ¿Habilitar carga? |
|---|---|---|
| `00_Parametros` | `pRutaGasto`, `pRutaIngreso`, `pRutaProyectos`, `pAnioInicio`, `pAnioFin`, `pCodigoDepartamento`, `pCodificacion`, `pDelimitador`, `pFilasMuestra`, `pCorteManual`, `pPrefijoMontos`, `pValorTipoProyecto`, `pNivelesGobierno`, `pAniosUsarDiario`, `pAliasColumnas`, `pMapaGasto`, `pMapaIngreso`, `pMapaPI` | No |
| `01_Funciones` | `fnNormalizarNombre`, `fnLeerCsv`, `fnSeleccionarArchivos`, `fnTipoInferido`, `fnEsquemaArchivo`, `fnMesDesdeNombre`, `fnANumero`, `fnUltimoNoCero`, `fnEsIca`, `fnUbigeo`, `fnCorte`, `fnRenombrarSeguro`, `fnStgMef`, `fnEscaneoPII`, `fnFilasCalidad` | No |
| `02_Fase0` | `f0_Archivos`, `f0_Esquema`, `f0_MatrizColumnas`, `f0_DiagnosticoPIM` | No |
| `03_Proceso` | `prc_Gasto`, `prc_Ingreso`, `prc_Proyectos` | No |
| `04_Bronce` | `brz_Gasto_Ica`, `brz_Ingreso_Ica`, `brz_Proyectos_PI` | **Sí** (ocultas en la vista de informe) |
| `05_QA` | `qa_Calidad`, `qa_Calidad_Resumen`, `qa_PII` | Sí la primera vez; después, desactivar "Incluir en la actualización del informe" |

> **Por qué hay una capa "bronce".** Los CSV nacionales del MEF son muy pesados. En Power Query, cada consulta que hace referencia a otra **vuelve a leer la fuente**. Por eso el archivo nacional se lee **una sola vez** por fuente (`brz_*`), filtrado a Ica. Los hechos y dimensiones se derivan después en DAX (sección 3), sin volver a leer los archivos. Es la *staging area* de la Semana 7 del sílabo.

### 2.1 Parámetros y registros de mapeo

```powerquery
// ===== 00_Parametros · Inicio → Administrar parámetros → Nuevo parámetro =====
// Ejemplo de código M de un parámetro (Editor avanzado de pRutaGasto):
"C:\TF_IN\datos\F1_gasto\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]

// Resto de parámetros (mismo patrón):
// pRutaIngreso        Texto   "C:\TF_IN\datos\F2_ingreso\"
// pRutaProyectos      Texto   "C:\TF_IN\datos\F3_proyectos\"
// pAnioInicio         Número  2021
// pAnioFin            Número  2026
// pCodigoDepartamento Texto   "11"        // Ica (código INEI de departamento)
// pCodificacion       Número  65001       // UTF-8; usar 1252 si la Fase 0 muestra "Ã" en los nombres
// pDelimitador        Texto   ","
// pFilasMuestra       Número  2000
// pCorteManual        Texto   ""          // "AAAA-MM" para fijar el último mes cerrado (p. ej. "2026-10")
// pPrefijoMontos      Texto   "MONTO_"
// pValorTipoProyecto  Texto   "2"         // valor de TIPO_ACT_PROY que identifica proyectos ⚠️
```

```powerquery
// pNivelesGobierno (consulta en blanco): letras iniciales de NIVEL_GOBIERNO que se conservan
{"R", "M"}   // R = Gobierno Regional, M = Gobiernos Locales (E = Nacional queda fuera)
```

```powerquery
// pAniosUsarDiario (consulta en blanco): años en los que se usa la variante "-Diario" en lugar de "-Mensual"
{}           // p. ej. {2026} si 2026-Gasto-Devengado-Mensual.csv está desactualizado
```

```powerquery
// pAliasColumnas: { nombre_alternativo_normalizado, nombre_estandar_normalizado }
// Se completa con lo que muestre f0_MatrizColumnas (columnas presentes solo en algunos años).
{
    {"ANO_DOC",       "ANO_EJE"},
    {"FUENTE_FINANC", "FUENTE_FINANCIAMIENTO"}
}
```

```powerquery
// pMapaGasto — F1. Lado izquierdo = nombre CANÓNICO (no se toca); lado derecho = nombre FÍSICO normalizado ⚠️
[
    Claves = [
        SEC_EJEC               = "SEC_EJEC",
        EJECUTORA_NOMBRE       = "EJECUTORA_NOMBRE",
        PLIEGO_NOMBRE          = "PLIEGO_NOMBRE",
        SECTOR_NOMBRE          = "SECTOR_NOMBRE",
        NIVEL_GOBIERNO         = "NIVEL_GOBIERNO",
        NIVEL_GOBIERNO_NOMBRE  = "NIVEL_GOBIERNO_NOMBRE",
        DEPTO_UE               = "DEPARTAMENTO_EJECUTORA",
        DEPTO_UE_NOMBRE        = "DEPARTAMENTO_EJECUTORA_NOMBRE",
        PROV_UE                = "PROVINCIA_EJECUTORA",
        PROV_UE_NOMBRE         = "PROVINCIA_EJECUTORA_NOMBRE",
        DIST_UE                = "DISTRITO_EJECUTORA",
        DIST_UE_NOMBRE         = "DISTRITO_EJECUTORA_NOMBRE",
        FUNCION                = "FUNCION",
        FUNCION_NOMBRE         = "FUNCION_NOMBRE",
        DIVISION_FUNCIONAL     = "DIVISION_FUNCIONAL",
        DIVISION_FUNCIONAL_NOMBRE = "DIVISION_FUNCIONAL_NOMBRE",
        GRUPO_FUNCIONAL        = "GRUPO_FUNCIONAL",
        GRUPO_FUNCIONAL_NOMBRE = "GRUPO_FUNCIONAL_NOMBRE",
        FUENTE                 = "FUENTE_FINANCIAMIENTO",
        FUENTE_NOMBRE          = "FUENTE_FINANCIAMIENTO_NOMBRE",
        RUBRO                  = "RUBRO",
        RUBRO_NOMBRE           = "RUBRO_NOMBRE",
        TIPO_ACT_PROY          = "TIPO_ACT_PROY",
        CUI                    = "PRODUCTO_PROYECTO",
        CUI_NOMBRE             = "PRODUCTO_PROYECTO_NOMBRE"
    ],
    Mes            = "MES_EJE",          // null si los meses vienen como 12 columnas
    PrefijoMensual = "MONTO_DEVENGADO",  // se usa solo cuando Mes = null
    Monto          = "MONTO_DEVENGADO",  // se usa solo cuando Mes <> null
    PIA            = "MONTO_PIA",
    PIM            = "MONTO_PIM",
    NombreMetrica  = "Devengado"
]
```

```powerquery
// pMapaIngreso — F2 (se verificó en el portal que el recaudado viene en columnas por mes)
[
    Claves = [
        SEC_EJEC          = "SEC_EJEC",
        EJECUTORA_NOMBRE  = "EJECUTORA_NOMBRE",
        NIVEL_GOBIERNO    = "NIVEL_GOBIERNO",
        DEPTO_UE          = "DEPARTAMENTO_EJECUTORA",
        DEPTO_UE_NOMBRE   = "DEPARTAMENTO_EJECUTORA_NOMBRE",
        PROV_UE           = "PROVINCIA_EJECUTORA",
        PROV_UE_NOMBRE    = "PROVINCIA_EJECUTORA_NOMBRE",
        DIST_UE           = "DISTRITO_EJECUTORA",
        DIST_UE_NOMBRE    = "DISTRITO_EJECUTORA_NOMBRE",
        FUENTE            = "FUENTE_FINANCIAMIENTO",
        FUENTE_NOMBRE     = "FUENTE_FINANCIAMIENTO_NOMBRE",
        RUBRO             = "RUBRO",
        RUBRO_NOMBRE      = "RUBRO_NOMBRE"
    ],
    Mes            = null,
    PrefijoMensual = "MONTO_RECAUDADO",
    Monto          = null,
    PIA            = null,               // el marco de ingresos no se usa en el modelo
    PIM            = null,
    NombreMetrica  = "Recaudado"
]
```

```powerquery
// pMapaPI — F3 Seguimiento de Proyectos de Inversión (todos los nombres físicos ⚠️)
[
    CUI               = "PRODUCTO_PROYECTO",
    SEC_EJEC          = "SEC_EJEC",
    NOMBRE_INVERSION  = "PRODUCTO_PROYECTO_NOMBRE",
    COSTO_ACTUALIZADO = "COSTO_ACTUALIZADO",
    DEV_ACUM_ANT      = "DEVENGADO_ACUMULADO_ANIO_ANTERIOR",
    PIM               = "MONTO_PIM",
    DEVENGADO_ANIO    = "MONTO_DEVENGADO",
    DEPTO             = null             // si F3 trae departamento, mapearlo para filtrar antes
]
```

### 2.2 Funciones base (grupo `01_Funciones`)

```powerquery
// fnNormalizarNombre — encabezado en MAYÚSCULAS, sin tildes, Ñ→N, separadores → "_" y sin BOM
(nombre as text) as text =>
let
    SinBOM    = Text.Replace(Text.Replace(nombre, Character.FromNumber(65279), ""), "ï»¿", ""),
    Mayus     = Text.Upper(Text.Trim(SinBOM)),
    Pares     = {{"Á","A"},{"É","E"},{"Í","I"},{"Ó","O"},{"Ú","U"},{"Ü","U"},{"Ñ","N"},
                 {" ","_"},{"-","_"},{".","_"},{"/","_"}},
    SinTildes = List.Accumulate(Pares, Mayus, (s, p) => Text.Replace(s, p{0}, p{1})),
    SinDobles = List.Accumulate({1..3}, SinTildes, (s, _) => Text.Replace(s, "__", "_"))
in
    SinDobles
```

```powerquery
// fnLeerCsv — lee un CSV, promueve encabezados, normaliza nombres y aplica los alias
(contenido as binary) as table =>
let
    Crudo       = Csv.Document(contenido, [Delimiter = pDelimitador, Encoding = pCodificacion, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Crudo, [PromoteAllScalars = true]),
    Normalizado = Table.TransformColumnNames(Encabezados, fnNormalizarNombre),
    Columnas    = Table.ColumnNames(Normalizado),
    AliasValido = List.Select(pAliasColumnas, each List.Contains(Columnas, _{0}) and not List.Contains(Columnas, _{1})),
    Estandar    = Table.RenameColumns(Normalizado, AliasValido)
in
    Estandar
```

```powerquery
// fnSeleccionarArchivos — exactamente UN CSV por año; prioriza "-Mensual" (o "-Diario" en pAniosUsarDiario)
(carpeta as text, patron as text, anioIni as number, anioFin as number, aniosDiario as list) as table =>
let
    Exclusiones  = {"Diccionario", "Trimestral"},
    Todos        = Folder.Files(carpeta),
    SoloCsv      = Table.SelectRows(Todos, each Text.Lower([Extension]) = ".csv"
                       and Text.Contains([Name], patron, Comparer.OrdinalIgnoreCase)
                       and not List.AnyTrue(List.Transform(Exclusiones, (x) => Text.Contains([Name], x, Comparer.OrdinalIgnoreCase)))),
    ConAnio      = Table.AddColumn(SoloCsv, "Anio", each try Number.From(Text.Start([Name], 4)) otherwise null, type nullable number),
    EnVentana    = Table.SelectRows(ConAnio, each [Anio] <> null and [Anio] >= anioIni and [Anio] <= anioFin),
    ConVariante  = Table.AddColumn(EnVentana, "Variante", each
                       if Text.Contains([Name], "-Diario", Comparer.OrdinalIgnoreCase) then "Diario" else "Mensual", type text),
    ConPrioridad = Table.AddColumn(ConVariante, "Prioridad", each
                       if [Variante] = (if List.Contains(aniosDiario, [Anio]) then "Diario" else "Mensual") then 1 else 2, Int64.Type),
    Elegidos     = Table.Group(ConPrioridad, {"Anio"},
                       {{"Archivo", each Table.First(Table.Sort(_, {{"Prioridad", Order.Ascending}})), type record}}),
    Expandido    = Table.FromRecords(Elegidos[Archivo]),
    Faltantes    = List.Difference({anioIni..anioFin}, Expandido[Anio]),
    Resultado    = if List.IsEmpty(Faltantes)
                   then Table.Sort(Expandido, {{"Anio", Order.Ascending}})
                   else error Error.Record("Archivos faltantes", "Faltan CSV en " & carpeta & " (ver años en Detail)", Faltantes)
in
    Resultado
```

```powerquery
// fnTipoInferido — tipo sugerido a partir de una muestra (los CSV llegan sin tipos)
(valores as list) as text =>
let
    Texto   = List.Transform(List.RemoveNulls(valores), each Text.Trim(Text.From(_))),
    NoVacio = List.Select(Texto, each _ <> ""),
    EsNum   = List.AllTrue(List.Transform(NoVacio, each (try Number.From(_, "en-US") otherwise null) <> null)),
    CeroIzq = List.AnyTrue(List.Transform(NoVacio, each Text.Length(_) > 1 and Text.StartsWith(_, "0") and not Text.StartsWith(_, "0."))),
    EsFecha = List.AllTrue(List.Transform(NoVacio, each (try Date.From(_, "es-PE") otherwise null) <> null))
in
    if List.IsEmpty(NoVacio) then "vacía en la muestra"
    else if EsNum and CeroIzq then "texto (código con ceros a la izquierda)"
    else if EsNum then "número decimal"
    else if EsFecha then "fecha"
    else "texto"
```

```powerquery
// fnMesDesdeNombre — devuelve 1..12 si una columna es "mensual" (p. ej. MONTO_RECAUDADO_ENERO o MONTO_RECAUDADO_01)
(nombreColumna as text, prefijo as nullable text) as nullable number =>
let
    n          = Text.Upper(nombreColumna),
    Tokens     = {{"ENERO",1},{"FEBRERO",2},{"MARZO",3},{"ABRIL",4},{"MAYO",5},{"JUNIO",6},{"JULIO",7},
                  {"AGOSTO",8},{"SETIEMBRE",9},{"SEPTIEMBRE",9},{"OCTUBRE",10},{"NOVIEMBRE",11},{"DICIEMBRE",12}},
    PorNombre  = List.First(List.Select(Tokens, (t) => Text.Contains(n, t{0})), null),
    PorNumero  = try Number.From(Text.End(n, 2)) otherwise null,
    Separador  = Text.Length(n) > 3 and List.Contains({"_", "M"}, Text.At(n, Text.Length(n) - 3))
in
    if prefijo = null or not Text.StartsWith(n, Text.Upper(prefijo)) then null
    else if PorNombre <> null then PorNombre{1}
    else if Separador and PorNumero <> null and PorNumero >= 1 and PorNumero <= 12 then PorNumero
    else null
```

```powerquery
// fnANumero — texto a número con punto decimal (en-US); vacío o no numérico → null
(valor as any) as nullable number =>
    if valor = null then null
    else if Value.Is(valor, type number) then valor
    else let t = Text.Trim(Text.From(valor)) in
         if t = "" then null else try Number.From(t, "en-US") otherwise null
```

```powerquery
// fnUltimoNoCero — valor vigente de una medida semiaditiva: el último mes con valor distinto de cero
(t as table, colValor as text, colMes as nullable text) as number =>
let
    Valores = if colMes = null then Table.Column(t, colValor)
              else Table.Column(Table.Sort(t, {{colMes, Order.Descending}}), colValor),
    NoCero  = List.Select(Valores, each _ <> null and _ <> 0)
in
    if List.IsEmpty(NoCero) then 0 else List.First(NoCero)
```

```powerquery
// fnEsIca — ¿la unidad ejecutora está en Ica? Acepta código ("11", "110101") o nombre ("ICA")
(codigo as any, nombre as any) as logical =>
let
    c         = Text.Upper(Text.Trim(Text.From(codigo ?? ""))),
    n         = Text.Upper(Text.Trim(Text.From(nombre ?? ""))),
    Digitos   = Text.Select(c, {"0".."9"}),
    PorCodigo = Digitos <> "" and Text.PadStart(Text.Start(Digitos, 2), 2, "0") = pCodigoDepartamento,
    PorNombre = c = "ICA" or n = "ICA"
in
    PorCodigo or PorNombre
```

```powerquery
// fnUbigeo — ubigeo de 6 dígitos (departamento + provincia + distrito)
(dep as any, prov as any, dist as any) as text =>
let
    Dos = (v as any) as nullable text =>
        let t = Text.Select(Text.From(v ?? ""), {"0".."9"})
        in if t = "" then null else Text.End(Text.PadStart(t, 2, "0"), 2)
in
    Text.Combine(List.RemoveNulls({Dos(dep), Dos(prov), Dos(dist)}), "")
```

```powerquery
// fnCorte — último mes cerrado: el manual si existe; si no, el menor entre el último mes con datos y el mes anterior a hoy
(ultimoMesDatos as date) as date =>
let
    MesCerrado = Date.StartOfMonth(Date.AddMonths(Date.From(DateTime.LocalNow()), -1)),
    Automatico = List.Min({Date.StartOfMonth(ultimoMesDatos), MesCerrado}),
    Manual     = Text.Trim(pCorteManual ?? "")
in
    if Manual = "" then Automatico
    else #date(Number.From(Text.Start(Manual, 4)), Number.From(Text.End(Manual, 2)), 1)
```

```powerquery
// fnRenombrarSeguro — renombra ignorando pares idénticos (evita errores del tipo "X → X")
(t as table, pares as list) as table =>
    Table.RenameColumns(t, List.Select(pares, each _{0} <> _{1}))
```

### 2.3 Fase 0 — Introspección de esquema (antes de transformar)

```powerquery
// fnEsquemaArchivo — usa Table.Schema y Table.ColumnNames sobre una muestra del CSV
(contenido as binary) as table =>
let
    Crudo      = Csv.Document(contenido, [Delimiter = pDelimitador, Encoding = pCodificacion, QuoteStyle = QuoteStyle.Csv]),
    Muestra    = Table.FirstN(Table.PromoteHeaders(Crudo, [PromoteAllScalars = true]), pFilasMuestra),
    Nombres    = Table.ColumnNames(Muestra),
    Esquema    = Table.SelectColumns(Table.Schema(Muestra), {"Position", "Name", "TypeName"}),
    ConNorm    = Table.AddColumn(Esquema, "NombreNormalizado", each fnNormalizarNombre([Name]), type text),
    ConTipo    = Table.AddColumn(ConNorm, "TipoInferido", each fnTipoInferido(Table.Column(Muestra, [Name])), type text),
    ConEjemplo = Table.AddColumn(ConTipo, "Ejemplo", each
                     let v = List.Select(Table.Column(Muestra, [Name]), (x) => x <> null and Text.Trim(Text.From(x)) <> "")
                     in if List.IsEmpty(v) then null else Text.From(v{0}), type text),
    ConMes     = Table.AddColumn(ConEjemplo, "MesDetectado", each fnMesDesdeNombre([NombreNormalizado], ""), type nullable number),
    ConMojibake= Table.AddColumn(ConMes, "Mojibake", each
                     Text.Contains([Name], "Ã") or Text.Contains([Name], "ï»¿") or Text.Contains([Name], "�"), type logical),
    ConTotal   = Table.AddColumn(ConMojibake, "TotalColumnasArchivo", each List.Count(Nombres), Int64.Type)
in
    ConTotal
```

```powerquery
// f0_Archivos — inventario: tamaño, número de columnas y encabezados crudos de TODOS los CSV de las 3 carpetas
let
    Fuentes   = {
        [Fuente = "F1 Gasto",     Carpeta = pRutaGasto],
        [Fuente = "F2 Ingreso",   Carpeta = pRutaIngreso],
        [Fuente = "F3 Proyectos", Carpeta = pRutaProyectos]},
    PorFuente = List.Transform(Fuentes, (f) =>
        let
            SoloCsv = Table.SelectRows(Folder.Files(f[Carpeta]), each Text.Lower([Extension]) = ".csv"),
            ConInfo = Table.AddColumn(SoloCsv, "Info", each
                let Muestra = Table.FirstN(Table.PromoteHeaders(
                        Csv.Document([Content], [Delimiter = pDelimitador, Encoding = pCodificacion, QuoteStyle = QuoteStyle.Csv]),
                        [PromoteAllScalars = true]), 5)
                in [TamanoMB    = Number.Round([Attributes][Size] / 1048576, 1),
                    NumColumnas = Table.ColumnCount(Muestra),
                    Encabezados = Text.Combine(Table.ColumnNames(Muestra), " | ")]),
            Sel     = Table.SelectColumns(ConInfo, {"Name", "Info"}),
            Exp     = Table.ExpandRecordColumn(Sel, "Info", {"TamanoMB", "NumColumnas", "Encabezados"})
        in
            Table.AddColumn(Exp, "Fuente", each f[Fuente], type text)),
    Unido     = Table.Combine(PorFuente)
in
    Table.ReorderColumns(Unido, {"Fuente", "Name", "TamanoMB", "NumColumnas", "Encabezados"})
```

```powerquery
// f0_Esquema — una fila por (archivo, columna): nombre original, normalizado, tipo inferido, ejemplo y mes detectado
let
    Fuentes   = {
        [Fuente = "F1 Gasto",     Carpeta = pRutaGasto,     Patron = "Gasto-Devengado",   Diario = pAniosUsarDiario],
        [Fuente = "F2 Ingreso",   Carpeta = pRutaIngreso,   Patron = "Ingreso-Recaudado", Diario = pAniosUsarDiario],
        [Fuente = "F3 Proyectos", Carpeta = pRutaProyectos, Patron = "Seguimiento-PI",    Diario = {}]},
    PorFuente = List.Transform(Fuentes, (f) =>
        let
            Archivos   = fnSeleccionarArchivos(f[Carpeta], f[Patron], pAnioInicio, pAnioFin, f[Diario]),
            ConEsquema = Table.AddColumn(Archivos, "Esquema", each fnEsquemaArchivo([Content])),
            Sel        = Table.SelectColumns(ConEsquema, {"Name", "Anio", "Variante", "Esquema"}),
            Exp        = Table.ExpandTableColumn(Sel, "Esquema",
                            {"Position", "Name", "NombreNormalizado", "TypeName", "TipoInferido", "Ejemplo", "MesDetectado", "Mojibake", "TotalColumnasArchivo"},
                            {"Posicion", "NombreOriginal", "NombreNormalizado", "TipoSchema", "TipoInferido", "Ejemplo", "MesDetectado", "Mojibake", "TotalColumnasArchivo"})
        in
            Table.AddColumn(Exp, "Fuente", each f[Fuente], type text)),
    Unido     = Table.Combine(PorFuente)
in
    Table.RenameColumns(Unido, {{"Name", "Archivo"}})
```

```powerquery
// f0_MatrizColumnas — ¿qué columnas existen en qué años? Detecta encabezados heterogéneos (2021–24 vs 2025–26)
let
    Base      = Table.SelectColumns(f0_Esquema, {"Fuente", "Anio", "NombreNormalizado"}),
    Marcado   = Table.AddColumn(Table.TransformColumnTypes(Base, {{"Anio", type text}}), "Presente", each "✓", type text),
    Anios     = List.Transform({pAnioInicio..pAnioFin}, Text.From),
    Pivot     = Table.Pivot(Marcado, Anios, "Anio", "Presente"),
    ConConteo = Table.AddColumn(Pivot, "AniosPresente", each
                    List.Count(List.RemoveNulls(List.Transform(Anios, (a) => Record.FieldOrDefault(_, a, null)))), Int64.Type),
    ConFlag   = Table.AddColumn(ConConteo, "Heterogenea", each [AniosPresente] < List.Count(Anios), type logical)
in
    Table.Sort(ConFlag, {{"Fuente", Order.Ascending}, {"Heterogenea", Order.Descending}, {"NombreNormalizado", Order.Ascending}})
```

```powerquery
// f0_DiagnosticoPIM — ¿cómo viene el PIM en F1? Decide el patrón semiaditivo (ejecutar DESPUÉS de ajustar pMapaGasto)
let
    m          = pMapaGasto,
    Archivo    = fnSeleccionarArchivos(pRutaGasto, "Gasto-Devengado", pAnioFin - 2, pAnioFin - 2, {}){0},   // año cerrado
    Muestra    = Table.FirstN(fnLeerCsv(Archivo[Content]), 300000),
    ColsMonto  = List.Distinct(List.Select(Table.ColumnNames(Muestra), each Text.StartsWith(_, pPrefijoMontos))
                     & List.RemoveNulls({m[PIA], m[PIM], m[Monto]})),
    ColsDet    = List.Difference(Table.ColumnNames(Muestra), ColsMonto & List.RemoveNulls({m[Mes]})),
    Tipado     = Table.TransformColumns(Muestra, {{m[PIM], fnANumero, type nullable number}}),
    PorLinea   = Table.Group(Tipado, ColsDet, {
                     {"FilasMes",        each Table.RowCount(_), Int64.Type},
                     {"ValoresPIM",      each List.Count(List.Distinct(Table.Column(_, m[PIM]))), Int64.Type},
                     {"FilasPIMNoCero",  each List.Count(List.Select(Table.Column(_, m[PIM]), each _ <> null and _ <> 0)), Int64.Type}}),
    Patron     = Table.AddColumn(PorLinea, "Patron", each
                     if m[Mes] = null then "P0 · meses en columnas: PIM una vez por línea"
                     else if [FilasPIMNoCero] = 1 and [FilasMes] > 1 then "P2 · PIM en una sola fila (p. ej. mes 0)"
                     else if [ValoresPIM] = 1 then "P1 · PIM repetido en cada mes"
                     else "P3 · PIM cambia por mes (foto acumulada)", type text)
in
    Table.Group(Patron, {"Patron"}, {{"Lineas", each Table.RowCount(_), Int64.Type}})
```

**Qué hacer con los resultados de la Fase 0**

| Lo que muestra la Fase 0 | Acción |
|---|---|
| `Mojibake = true` en los nombres | Cambiar `pCodificacion` a `1252` y repetir |
| Columna presente solo en algunos años (`Heterogenea = true`) | Añadir el par `{alias, estándar}` en `pAliasColumnas` |
| Columnas con `MesDetectado` 1…12 en F1 | Poner `Mes = null` y fijar `PrefijoMensual` en `pMapaGasto` |
| Existe `MES_EJE` (u otra columna de mes) en F1 | Mantener `Mes = "<nombre>"` |
| `TipoInferido = texto (código con ceros…)` | Mantener esa columna como texto (no convertirla a número) |
| Cualquier P1/P2/P3/P0 en `f0_DiagnosticoPIM` | **No se cambia código**: `fnUltimoNoCero` resuelve los cuatro patrones. Se documenta cuál apareció |

### 2.4 Fases 1 y 2 — Extracción, consolidación, limpieza, unpivot y filtro territorial

**Lógica de `fnStgMef`** (se aplica a cada CSV anual de F1 y F2):

1. Lee el archivo, normaliza los encabezados y aplica los alias (encabezados homogéneos entre 2021–2024 y 2025–2026).
2. Renombra las columnas mapeadas a nombres canónicos. Si falta alguna, falla con un mensaje claro (`MissingField.Error`).
3. **Filtro territorial temprano:** se queda solo con unidades ejecutoras de Ica y niveles de gobierno R/M.
4. Quita los duplicados exactos y recorta espacios en las llaves.
5. Detecta si los meses vienen **en filas** (columna de mes) o **en columnas** (12 columnas). En el segundo caso, valida que sean exactamente 12 y aplica `Table.UnpivotOtherColumns`.
6. Separa el **marco anual** (PIA/PIM, semiaditivo; ver sección 3.3) de la **ejecución mensual** (aditiva).
7. Crea la llave de fecha `#date(Año, Mes, 1)`.
8. Devuelve `[Datos, Conteos]`. Los conteos alimentan el cuadro de calidad.

```powerquery
// fnStgMef — transforma UN CSV anual del MEF (F1 o F2) y devuelve [Datos = tabla, Conteos = registro]
(contenido as binary, anio as number, nombreArchivo as text, mapa as record) as record =>
let
    // ---------- 1. Lectura, normalización y nombres canónicos ----------
    Crudo        = fnLeerCsv(contenido),
    nInicial     = Table.RowCount(Crudo),
    Pares        = List.Select(List.Zip({Record.FieldValues(mapa[Claves]), Record.FieldNames(mapa[Claves])}),
                       each _{0} <> null and _{0} <> _{1}),
    Canonico     = Table.RenameColumns(Crudo, Pares, MissingField.Error),
    ColsClave    = List.Select(Record.FieldNames(mapa[Claves]), (c) => Record.Field(mapa[Claves], c) <> null),

    // ---------- 2. Filtro territorial: UE en Ica + niveles R/M ----------
    EnIca        = Table.SelectRows(Canonico, each fnEsIca([DEPTO_UE], [DEPTO_UE_NOMBRE]?)),
    nIca         = Table.RowCount(EnIca),
    EnNivel      = Table.SelectRows(EnIca, each List.Contains(pNivelesGobierno,
                       Text.Start(Text.Upper(Text.Trim(Text.From([NIVEL_GOBIERNO] ?? ""))), 1))),
    nNivel       = Table.RowCount(EnNivel),
    SinDup       = Table.Distinct(EnNivel),
    nDup         = nNivel - Table.RowCount(SinDup),
    Limpio       = Table.TransformColumns(SinDup,
                       List.Transform(ColsClave, (c) => {c, (v) => Text.Trim(Text.From(v ?? "")), type text})),

    // ---------- 3. Estructura temporal: meses en filas o en columnas ----------
    MesesEnFilas = mapa[Mes] <> null,
    ColsMes      = if MesesEnFilas then {}
                   else List.Select(Table.ColumnNames(Limpio), each fnMesDesdeNombre(_, mapa[PrefijoMensual]) <> null),
    Validado     = if not MesesEnFilas and List.Count(ColsMes) <> 12
                   then error Error.Record("Estructura mensual", "Se esperaban 12 columnas con prefijo " & mapa[PrefijoMensual], ColsMes)
                   else Limpio,
    ColsMonto    = List.Distinct(List.Select(Table.ColumnNames(Validado), each Text.StartsWith(_, pPrefijoMontos))
                       & ColsMes & List.RemoveNulls({mapa[PIA], mapa[PIM], mapa[Monto]})),

    // ---------- 4. Marco anual PIA/PIM (semiaditivo): valor vigente por línea y luego suma por clave ----------
    Presupuesto  = if mapa[PIM] = null then null else
        let
            ColsDetalle = List.Difference(Table.ColumnNames(Validado), ColsMonto & List.RemoveNulls({mapa[Mes]})),
            Tipado      = Table.TransformColumns(Validado,
                              {{mapa[PIA], fnANumero, type nullable number}, {mapa[PIM], fnANumero, type nullable number}}
                              & (if MesesEnFilas then {{mapa[Mes], fnANumero, type nullable number}} else {})),
            PorLinea    = Table.Group(Tipado, ColsDetalle, {
                              {"PIA_Anual", each fnUltimoNoCero(_, mapa[PIA], mapa[Mes]), type number},
                              {"PIM_Anual", each fnUltimoNoCero(_, mapa[PIM], mapa[Mes]), type number}}),
            PorClave    = Table.Group(PorLinea, ColsClave, {
                              {"PIA_Anual", each List.Sum([PIA_Anual]), type number},
                              {"PIM_Anual", each List.Sum([PIM_Anual]), type number}}),
            ConFecha    = Table.AddColumn(PorClave, "Fecha", each #date(anio, 12, 1), type date),
            ConTipo     = Table.AddColumn(ConFecha, "TipoRegistro", each "Marco anual", type text)
        in
            Table.SelectRows(ConTipo, each [PIA_Anual] <> 0 or [PIM_Anual] <> 0),

    // ---------- 5. Ejecución mensual (aditiva) con unpivot condicional ----------
    EjecLarga    = if MesesEnFilas then
                       fnRenombrarSeguro(Table.SelectColumns(Validado, ColsClave & {mapa[Mes], mapa[Monto]}),
                                         {{mapa[Mes], "MES"}, {mapa[Monto], "MONTO"}})
                   else
                       let
                           Sel    = Table.SelectColumns(Validado, ColsClave & ColsMes),
                           Unp    = Table.UnpivotOtherColumns(Sel, ColsClave, "COLUMNA_MES", "MONTO"),
                           ConMes = Table.AddColumn(Unp, "MES", each fnMesDesdeNombre([COLUMNA_MES], mapa[PrefijoMensual]))
                       in
                           Table.RemoveColumns(ConMes, {"COLUMNA_MES"}),
    EjecTipada   = Table.TransformColumns(EjecLarga, {{"MES", fnANumero, type nullable number}, {"MONTO", fnANumero, type nullable number}}),
    nFilasMes    = Table.RowCount(EjecTipada),
    EjecValida   = Table.SelectRows(EjecTipada, each [MES] <> null and [MES] >= 1 and [MES] <= 12 and [MONTO] <> null and [MONTO] <> 0),
    nCeros       = nFilasMes - Table.RowCount(EjecValida),
    EjecAgr      = Table.Group(EjecValida, ColsClave & {"MES"}, {{"MONTO", each List.Sum([MONTO]), type number}}),
    nAgr         = Table.RowCount(EjecAgr),
    EjecFecha    = Table.AddColumn(EjecAgr, "Fecha", each #date(anio, Int64.From([MES]), 1), type date),
    EjecTipo     = Table.AddColumn(Table.RemoveColumns(EjecFecha, {"MES"}), "TipoRegistro", each "Ejecución", type text),
    Ejecucion    = Table.RenameColumns(EjecTipo, {{"MONTO", mapa[NombreMetrica]}}),

    // ---------- 6. Salida ----------
    Unido        = if Presupuesto = null then Ejecucion else Table.Combine({Ejecucion, Presupuesto}),
    Datos        = Table.AddColumn(Unido, "Anio", each anio, Int64.Type),
    Conteos      = [Archivo = nombreArchivo, Anio = anio, Inicial = nInicial, FueraDeIca = nInicial - nIca,
                    NivelExcluido = nIca - nNivel, Duplicados = nDup, FilasMes = nFilasMes, CerosONulos = nCeros,
                    FilasAgregadas = nAgr, FilasMarcoAnual = if Presupuesto = null then 0 else Table.RowCount(Presupuesto)]
in
    [Datos = Datos, Conteos = Conteos]
```

```powerquery
// prc_Gasto (sin carga) — Folder.Files + selección Mensual/Diario + procesamiento por archivo
let
    Archivos  = fnSeleccionarArchivos(pRutaGasto, "Gasto-Devengado", pAnioInicio, pAnioFin, pAniosUsarDiario),
    Procesado = Table.AddColumn(Archivos, "Resultado", each fnStgMef([Content], [Anio], [Name], pMapaGasto), type record)
in
    Table.SelectColumns(Procesado, {"Name", "Anio", "Variante", "Resultado"})
```

```powerquery
// prc_Ingreso (sin carga)
let
    Archivos  = fnSeleccionarArchivos(pRutaIngreso, "Ingreso-Recaudado", pAnioInicio, pAnioFin, pAniosUsarDiario),
    Procesado = Table.AddColumn(Archivos, "Resultado", each fnStgMef([Content], [Anio], [Name], pMapaIngreso), type record)
in
    Table.SelectColumns(Procesado, {"Name", "Anio", "Variante", "Resultado"})
```

```powerquery
// brz_Gasto_Ica (CARGA: sí · oculta) — consolidación (Table.Combine), corte al último mes cerrado y llaves del modelo
let
    Datos     = Table.Combine(List.Transform(prc_Gasto[Resultado], each [Datos])),
    UltimoMes = List.Max(Table.SelectRows(Datos, each [TipoRegistro] = "Ejecución")[Fecha]),
    Corte     = fnCorte(UltimoMes),
    // Se eliminan los meses abiertos posteriores al corte
    Truncado  = Table.SelectRows(Datos, each [Anio] <= Date.Year(Corte)
                    and ([TipoRegistro] = "Marco anual" or [Fecha] <= Corte)),
    // El marco anual del año en curso se fecha en el mes de corte
    Redatado  = Table.ReplaceValue(Truncado, each [Fecha],
                    each if [TipoRegistro] = "Marco anual" and [Anio] = Date.Year(Corte) then Corte else [Fecha],
                    Replacer.ReplaceValue, {"Fecha"}),
    ConUbigeo = Table.AddColumn(Redatado, "UBIGEO", each fnUbigeo([DEPTO_UE], [PROV_UE]?, [DIST_UE]?), type text),
    ConClasif = Table.AddColumn(ConUbigeo, "ClasifFuncKey", each
                    Text.Combine(List.RemoveNulls({[FUNCION], [DIVISION_FUNCIONAL]?, [GRUPO_FUNCIONAL]?}), "|"), type text),
    ConFuente = Table.AddColumn(ConClasif, "FuenteRubroKey", each Text.Combine(List.RemoveNulls({[FUENTE], [RUBRO]?}), "|"), type text),
    ConCUI    = Table.AddColumn(ConFuente, "CUI_KEY", each
                    if [TIPO_ACT_PROY] = pValorTipoProyecto and [CUI] <> "" then Text.PadStart([CUI], 7, "0") else "SIN_CUI", type text),
    Tipado    = Table.TransformColumnTypes(ConCUI, {{"Fecha", type date}, {"Anio", Int64.Type},
                    {"Devengado", Currency.Type}, {"PIA_Anual", Currency.Type}, {"PIM_Anual", Currency.Type}})
in
    Tipado
```

```powerquery
// brz_Ingreso_Ica (CARGA: sí · oculta) — mismo corte; el recaudado puede ser negativo (devoluciones) y se conserva
let
    Datos     = Table.Combine(List.Transform(prc_Ingreso[Resultado], each [Datos])),
    Corte     = fnCorte(List.Max(Datos[Fecha])),
    Truncado  = Table.SelectRows(Datos, each [Fecha] <= Corte),
    ConUbigeo = Table.AddColumn(Truncado, "UBIGEO", each fnUbigeo([DEPTO_UE], [PROV_UE]?, [DIST_UE]?), type text),
    ConFuente = Table.AddColumn(ConUbigeo, "FuenteRubroKey", each Text.Combine(List.RemoveNulls({[FUENTE], [RUBRO]?}), "|"), type text),
    Tipado    = Table.TransformColumnTypes(ConFuente, {{"Fecha", type date}, {"Anio", Int64.Type}, {"Recaudado", Currency.Type}})
in
    Tipado
```

> **Regla de consistencia del corte.** Si `pCorteManual` queda vacío, cada fuente calcula su propio corte, y estos podrían no coincidir. Tras la primera carga, hay que revisar el último mes de `brz_Gasto_Ica` y `brz_Ingreso_Ica` y **fijar `pCorteManual`** (por ejemplo, `"2026-10"`). Así se excluye también un mes "cerrado" pero cargado a medias, y la demo del día de la sustentación es reproducible.

```powerquery
// prc_Proyectos (sin carga) — F3, una foto anual por archivo
let
    m        = pMapaPI,
    Archivos = fnSeleccionarArchivos(pRutaProyectos, "Seguimiento-PI", pAnioInicio, pAnioFin, {}),
    Leidos   = Table.AddColumn(Archivos, "Resultado", each
        let
            AnioArchivo = [Anio],
            Crudo   = fnLeerCsv([Content]),
            Pares   = List.Select(List.Zip({Record.FieldValues(m), Record.FieldNames(m)}), each _{0} <> null and _{0} <> _{1}),
            Ren     = Table.RenameColumns(Crudo, Pares, MissingField.Error),
            EnIca   = if m[DEPTO] = null then Ren else Table.SelectRows(Ren, each fnEsIca([DEPTO], null)),
            Sel     = Table.SelectColumns(EnIca, List.Select(Record.FieldNames(m), (c) => Record.Field(m, c) <> null and c <> "DEPTO")),
            ConAnio = Table.AddColumn(Sel, "Anio", each AnioArchivo, Int64.Type)
        in
            [Datos = ConAnio, Conteos = [Inicial = Table.RowCount(Crudo), FueraDeIca = Table.RowCount(Crudo) - Table.RowCount(EnIca)]])
in
    Table.SelectColumns(Leidos, {"Name", "Anio", "Resultado"})
```

```powerquery
// brz_Proyectos_PI (CARGA: sí · oculta) — el filtro fino por unidades de Ica se aplica en DAX (Dim_Proyecto)
let
    Datos  = Table.Combine(List.Transform(prc_Proyectos[Resultado], each [Datos])),
    Llaves = Table.TransformColumns(Datos, {
                 {"CUI",      each Text.PadStart(Text.Trim(Text.From(_ ?? "")), 7, "0"), type text},
                 {"SEC_EJEC", each Text.Trim(Text.From(_ ?? "")), type text}}),
    Montos = Table.TransformColumns(Llaves,
                 List.Transform({"COSTO_ACTUALIZADO", "DEV_ACUM_ANT", "PIM", "DEVENGADO_ANIO"}, (c) => {c, fnANumero, type nullable number})),
    Valido = Table.SelectRows(Montos, each [CUI] <> "0000000")
in
    Table.TransformColumnTypes(Valido, {{"COSTO_ACTUALIZADO", Currency.Type}, {"DEV_ACUM_ANT", Currency.Type},
                                        {"PIM", Currency.Type}, {"DEVENGADO_ANIO", Currency.Type}})
```

### 2.5 Verificación de ausencia de PII (Semana 17 · Ley 29733)

Se aplica **privacidad por diseño**: a la capa bronce solo entran las columnas de la lista blanca (`pMapa*`), que son institucionales: códigos, nombres de entidades y montos. La consulta `qa_PII` lo **demuestra** con evidencia para el anexo del informe.

```powerquery
// fnEscaneoPII — busca en los VALORES patrones de correo (@) y de DNI (8 dígitos exactos)
(t as table) as table =>
let
    Filas = List.Transform(Table.ColumnNames(t), (c) =>
        let v = List.Transform(List.RemoveNulls(Table.Column(t, c)), each Text.Trim(Text.From(_)))
        in [Columna        = c,
            ValoresConArroba = List.Count(List.Select(v, each Text.Contains(_, "@"))),
            ValoresTipoDNI   = List.Count(List.Select(v, each Text.Length(_) = 8 and Text.Select(_, {"0".."9"}) = _))]),
    Tabla = Table.FromRecords(Filas)
in
    Table.SelectRows(Tabla, each [ValoresConArroba] > 0 or [ValoresTipoDNI] > 0)
```

```powerquery
// qa_PII — (a) nombres de columna sospechosos en los CSV crudos; (b) valores sospechosos en una muestra de cada fuente
let
    Patrones  = {"DNI", "DOC_IDENT", "NRO_DOC", "APELLIDO", "NOMBRES", "TELEFONO", "CELULAR", "CORREO", "EMAIL", "DIRECCION", "DOMICILIO", "FECHA_NAC"},
    PorNombre = Table.SelectRows(f0_Esquema, each List.AnyTrue(List.Transform(Patrones, (p) => Text.Contains([NombreNormalizado], p)))),
    A         = Table.AddColumn(Table.SelectColumns(PorNombre, {"Fuente", "Archivo", "NombreNormalizado"}), "Hallazgo",
                    each "Nombre de columna sospechoso (no entra a bronce por la lista blanca)", type text),
    Muestras  = {
        {"F1 Gasto",     fnSeleccionarArchivos(pRutaGasto,     "Gasto-Devengado",   pAnioFin, pAnioFin, pAniosUsarDiario){0}[Content]},
        {"F2 Ingreso",   fnSeleccionarArchivos(pRutaIngreso,   "Ingreso-Recaudado", pAnioFin, pAnioFin, pAniosUsarDiario){0}[Content]},
        {"F3 Proyectos", fnSeleccionarArchivos(pRutaProyectos, "Seguimiento-PI",    pAnioFin, pAnioFin, {}){0}[Content]}},
    B         = Table.Combine(List.Transform(Muestras, (s) =>
                    Table.AddColumn(fnEscaneoPII(Table.FirstN(fnLeerCsv(s{1}), 20000)), "Fuente", each s{0}, type text)))
in
    // Una sola tabla (cargable): las columnas que no comparten A y B quedan en blanco
    Table.Combine({A, Table.AddColumn(B, "Hallazgo", each "Valor con patrón de correo o DNI: revisar a mano", type text)})
```

> **Cómo interpretarlo.** Algunos códigos presupuestales pueden tener 8 dígitos; en ese caso, `ValoresTipoDNI > 0` es un **falso positivo**. Se revisa a mano y se anota en el anexo: "columna X = código presupuestal, no es dato personal". La conclusión esperada es: *0 columnas personales en el modelo*.

### 2.6 Fase 3 — Cuadro de calidad de datos

```powerquery
// fnFilasCalidad — conciliación paso a paso por archivo (formato largo); los conteos salen de fnStgMef
(fuente as text, prc as table) as table =>
let
    Datos      = Table.Combine(List.Transform(prc[Resultado], each [Datos])),
    Corte      = fnCorte(List.Max(Table.SelectRows(Datos, each [TipoRegistro] = "Ejecución")[Fecha])),
    PorArchivo = List.Transform(Table.ToRecords(prc), (r) =>
        let
            c        = r[Resultado][Conteos],
            d        = r[Resultado][Datos],
            Fila     = (orden as number, paso as text, motivo as text, n as number) as record =>
                           [Fuente = fuente, Archivo = r[Name], Anio = r[Anio], Orden = orden, Paso = paso, Motivo = motivo, Registros = n],
            Detalle  = c[Inicial] - c[FueraDeIca] - c[NivelExcluido] - c[Duplicados],
            Abiertos = Table.RowCount(Table.SelectRows(d, each [TipoRegistro] = "Ejecución" and [Fecha] > Corte)),
            Marco    = if r[Anio] > Date.Year(Corte) then 0 else c[FilasMarcoAnual],
            Final    = c[FilasAgregadas] - Abiertos + Marco
        in
            Table.FromRecords({
                Fila(1,  "Registros iniciales",   "Filas del CSV nacional (sin filtrar)", c[Inicial]),
                Fila(2,  "(−) Eliminados",        "Unidad ejecutora fuera del departamento de Ica", -c[FueraDeIca]),
                Fila(3,  "(−) Eliminados",        "Nivel de gobierno no incluido (E = Gobierno Nacional)", -c[NivelExcluido]),
                Fila(4,  "(−) Eliminados",        "Duplicados exactos (todas las columnas idénticas)", -c[Duplicados]),
                Fila(5,  "(=) Subtotal",          "Filas de detalle válidas de Ica", Detalle),
                Fila(6,  "(±) Reestructuración",  "Unpivot de 12 columnas mensuales a filas (0 si los meses ya vienen en filas)", c[FilasMes] - Detalle),
                Fila(7,  "(−) Eliminados",        "Monto nulo o cero, o mes fuera de 1–12", -c[CerosONulos]),
                Fila(8,  "(±) Consolidación",     "Agregación al grano del hecho (no es pérdida de información)", c[FilasAgregadas] - (c[FilasMes] - c[CerosONulos])),
                Fila(9,  "(−) Eliminados",        "Meses abiertos posteriores al corte " & Date.ToText(Corte, "yyyy-MM"), -Abiertos),
                Fila(10, "(+) Agregados",         "Filas de marco anual PIA/PIM (una por clave y año)", Marco),
                Fila(11, "(=) Registros finales", "Filas cargadas al modelo", Final)})),
    Unido      = Table.Combine(PorArchivo)
in
    Table.TransformColumnTypes(Unido, {{"Fuente", type text}, {"Archivo", type text}, {"Anio", Int64.Type},
        {"Orden", Int64.Type}, {"Paso", type text}, {"Motivo", type text}, {"Registros", Int64.Type}})
```

```powerquery
// qa_Calidad — detalle completo (anexo del informe)
Table.Combine({
    fnFilasCalidad("F1 · Gasto devengado mensual", prc_Gasto),
    fnFilasCalidad("F2 · Ingreso recaudado mensual", prc_Ingreso)})
```

```powerquery
// qa_Calidad_Resumen — el formato EXACTO que pide la guía (Fuente · Iniciales · Eliminados + motivo · Finales)
let
    Resumen = Table.Group(qa_Calidad, {"Fuente"}, {
        {"Registros iniciales",  each List.Sum(Table.SelectRows(_, each [Orden] = 1)[Registros]), Int64.Type},
        {"Registros eliminados", each -List.Sum(Table.SelectRows(_, each List.Contains({2, 3, 4, 7, 9}, [Orden]))[Registros]), Int64.Type},
        {"Motivo técnico",       each Text.Combine(List.Distinct(
                                     Table.SelectRows(_, each List.Contains({2, 3, 4, 7, 9}, [Orden]) and [Registros] <> 0)[Motivo]), " · "), type text},
        {"Ajustes estructurales (unpivot, agregación, marco anual)",
                                 each List.Sum(Table.SelectRows(_, each List.Contains({6, 8, 10}, [Orden]))[Registros]), Int64.Type},
        {"Registros finales",    each List.Sum(Table.SelectRows(_, each [Orden] = 11)[Registros]), Int64.Type}})
in
    Resumen
```

Para **F3**, los conteos de `prc_Proyectos` (`Inicial`, `FueraDeIca`) se completan con esta consulta DAX, que se ejecuta en *Vista de consultas DAX* de Power BI Desktop:

```dax
EVALUATE
VAR UEsIca = DISTINCT ( brz_Gasto_Ica[SEC_EJEC] )
RETURN
    ROW (
        "F3 filas cargadas (bronce)", COUNTROWS ( brz_Proyectos_PI ),
        "F3 filas de UE de Ica",      COUNTROWS ( FILTER ( brz_Proyectos_PI, brz_Proyectos_PI[SEC_EJEC] IN UEsIca ) ),
        "F3 CUI distintos de Ica",    COUNTROWS ( DISTINCT ( SELECTCOLUMNS ( FILTER ( brz_Proyectos_PI, brz_Proyectos_PI[SEC_EJEC] IN UEsIca ), "CUI", brz_Proyectos_PI[CUI] ) ) )
    )
```

**Plantilla A — Cuadro de calidad para el cuerpo del informe (formato de la guía)**

| Fuente | Registros iniciales | Registros eliminados | Motivo técnico de la eliminación | Ajustes estructurales | Registros finales |
|---|---:|---:|---|---:|---:|
| F1 · Gasto devengado mensual (2021–2026) | `[qa]` | `[qa]` | UE fuera de Ica · nivel nacional · duplicados exactos · montos nulos/cero o mes 0 · meses abiertos tras el corte | `[qa]` | `[qa]` |
| F2 · Ingreso recaudado mensual (2021–2026) | `[qa]` | `[qa]` | UE fuera de Ica · nivel nacional · duplicados · montos nulos/cero · meses abiertos | `[qa]` | `[qa]` |
| F3 · Seguimiento de proyectos (2021–2026) | `[prc_Proyectos]` | `[DAX]` | UE fuera de Ica · CUI vacío | — | `[DAX]` |
| **Total** | Σ | Σ | — | Σ | Σ |

**Plantilla B — Conciliación por archivo (anexo).** Se copia directamente de `qa_Calidad`. La suma de los pasos 1 a 10 debe ser igual al paso 11: es la prueba de que no se "perdieron" registros sin explicación.

| Fuente | Archivo | Año | Orden | Paso | Motivo | Registros |
|---|---|---:|---:|---|---|---:|
| F1 | 2024-Gasto-Devengado.csv | 2024 | 1 | Registros iniciales | Filas del CSV nacional | … |
| F1 | 2024-Gasto-Devengado.csv | 2024 | 2 | (−) Eliminados | UE fuera de Ica | −… |
| … | … | … | … | … | … | … |
| F1 | 2024-Gasto-Devengado.csv | 2024 | 11 | (=) Registros finales | Filas cargadas al modelo | … |

---

## 3. Modelado dimensional y diccionario de datos (Criterio 3 · 3 pts)

### 3.1 Esquema en constelación

```text
                          ┌──────────────────────────┐
                          │      Dim_Calendario      │  (tabla de fechas marcada)
                          │        PK Fecha          │
                          └──────┬────────────┬──────┘
                               1 │            │ 1
                               * ▼            ▼ *
 ┌───────────────────────┐ 1   * ┌────────────────────┐   ┌──────────────────────┐
 │ Dim_Clasificador      ├──────►│ Fact_Gasto         │   │ Fact_Ingreso         │
 │ Funcional             │       │ Devengado          │   │ Recaudado            │
 │ PK ClasifFuncKey      │       │ FK Fecha           │   │ FK Fecha             │
 └───────────────────────┘       │ FK SEC_EJEC        │   │ FK SEC_EJEC          │
 ┌───────────────────────┐ 1   * │ FK UBIGEO          │   │ FK UBIGEO            │
 │ Dim_Proyecto (F3·CUI) ├──────►│ FK FuenteRubroKey  │   │ FK FuenteRubroKey    │
 │ PK CUI_KEY            │       │ FK ClasifFuncKey   │   │ Recaudado            │
 └───────────────────────┘       │ FK CUI_KEY         │   └──────────▲───────────┘
                                 │ Devengado          │              │ *
                                 │ PIA_Anual·PIM_Anual│              │
                                 └─────────▲──────────┘              │
                                           │ *                       │
                                         1 │                       1 │
                     ┌─────────────────────┴─────────────────────────┴──────┐
                     │  DIMENSIONES CONFORMADAS (1 → * hacia AMBOS hechos)  │
                     │   · Dim_Entidad_UE   PK SEC_EJEC                     │
                     │   · Dim_Ubigeo       PK UBIGEO                       │
                     │   · Dim_FuenteRubro  PK FuenteRubroKey               │
                     └──────────────────────────────────────────────────────┘

 Tablas sin relación: Reg_Entrenamiento · Tab_Coeficientes · Tab_Metricas · Tab_Backtest_ETS · _Medidas
 Tablas ocultas (staging): brz_Gasto_Ica · brz_Ingreso_Ica · brz_Proyectos_PI
```

**Relaciones (todas 1 → \*, dirección de filtro simple: de la dimensión al hecho)**

| Desde (1) | Hacia (\*) | Columna | Justificación de la dirección |
|---|---|---|---|
| Dim_Calendario | Fact_GastoDevengado / Fact_IngresoRecaudado | Fecha | El tiempo filtra a ambos hechos; la inteligencia de tiempo exige un calendario continuo |
| Dim_Entidad_UE | ambos hechos | SEC_EJEC | Dimensión conformada: permite comparar gasto e ingreso de la misma unidad |
| Dim_Ubigeo | ambos hechos | UBIGEO | Dimensión conformada: provincia y distrito de la unidad ejecutora |
| Dim_FuenteRubro | ambos hechos | FuenteRubroKey | Dimensión conformada: cruce canon/recursos propios entre gasto e ingreso |
| Dim_ClasificadorFuncional | Fact_GastoDevengado | ClasifFuncKey | Solo el gasto tiene función |
| Dim_Proyecto | Fact_GastoDevengado | CUI_KEY | Solo el gasto se registra por proyecto |

> No se usa ninguna relación bidireccional. Con filtros en ambos sentidos, un filtro de Función "contaminaría" al ingreso a través de las dimensiones compartidas, y aparecerían rutas ambiguas.

### 3.2 Justificación técnica para la sustentación

> *"Elegimos una **constelación** (esquema de hechos múltiples, que el sílabo ve en la Semana 6 dentro de 'esquemas de organización') porque el negocio tiene **dos procesos con granos distintos**: la ejecución del gasto (unidad ejecutora × función × fuente × proyecto × mes) y la recaudación del ingreso (unidad ejecutora × fuente/rubro × mes). Juntarlos en una sola tabla obligaría a repetir el ingreso en cada función y proyecto, lo que inflaría los totales. Cada hecho mantiene su grano natural y los dos comparten **dimensiones conformadas** (Calendario, Entidad, Ubigeo y Fuente/Rubro). Gracias a eso, una misma segmentación filtra ambos procesos y podemos calcular la razón de cobertura ingreso/gasto. Cada hecho, visto por separado, sigue siendo una estrella: cumple la exigencia de la guía de 1 hecho y 4 dimensiones, con calendario marcado. Las dimensiones que no aplican a un proceso (Función y Proyecto, para el ingreso) **no se relacionan**, a propósito, y la medida de cobertura se bloquea cuando esas dimensiones están filtradas."*

### 3.3 Medidas semiaditivas: PIA y PIM

**El problema.** El PIA y el PIM son **montos anuales**. En los registros mensuales del MEF pueden venir repetidos en cada mes (patrón P1), en una sola fila (P2), como una foto acumulada que cambia cada mes (P3) o una vez por línea si los meses vienen en columnas (P0). Si se hace `SUM(MONTO_PIM)` sobre las filas mensuales, el total anual puede salir **hasta 12 veces más grande**.

**La solución, en dos capas:**

1. **ETL (Power Query).** `fnUltimoNoCero` toma, para cada línea presupuestal de detalle, el **último valor distinto de cero** del año (el PIM vigente). Esto vale para los cuatro patrones. Luego se suma entre líneas, porque entre líneas el PIM **sí** es aditivo. El resultado se guarda en una sola fila por clave y año (`TipoRegistro = "Marco anual"`, fechada en diciembre o en el mes de corte), separada de las filas de ejecución mensual. Desde ese momento, sumar `PIM_Anual` dentro de un año ya no duplica nada.
2. **DAX.** `PIM Vigente` quita los filtros de mes y trimestre (`REMOVEFILTERS(Dim_Calendario)`) y vuelve a aplicar solo los **años** visibles. Así, en un gráfico mensual, cada mes muestra el PIM anual completo (el denominador correcto del avance), y en el total de varios años se suman los PIM de cada año, sin repetirlos.

### 3.4 Dimensiones, hechos y calendario (tablas calculadas en DAX)

```dax
Dim_Calendario =
VAR FechaInicio = DATE ( 2021, 1, 1 )
VAR FechaFin    = DATE ( 2027, 12, 31 )            -- incluye 2027 para el horizonte de pronóstico
VAR Base        = SELECTCOLUMNS ( CALENDAR ( FechaInicio, FechaFin ), "Fecha", [Date] )
RETURN
    ADDCOLUMNS (
        Base,
        "Año",       YEAR ( [Fecha] ),
        "MesNum",    MONTH ( [Fecha] ),
        "MesNombre", SWITCH ( MONTH ( [Fecha] ), 1, "Ene", 2, "Feb", 3, "Mar", 4, "Abr", 5, "May", 6, "Jun",
                                                 7, "Jul", 8, "Ago", 9, "Set", 10, "Oct", 11, "Nov", 12, "Dic" ),
        "FechaMes",  DATE ( YEAR ( [Fecha] ), MONTH ( [Fecha] ), 1 ),
        "AñoMes",    YEAR ( [Fecha] ) * 100 + MONTH ( [Fecha] ),
        "Trimestre", "T" & QUARTER ( [Fecha] ),
        "Semestre",  IF ( MONTH ( [Fecha] ) <= 6, "S1", "S2" )
    )
-- Después: Herramientas de tabla → Marcar como tabla de fechas → columna Fecha (tipo Fecha).
-- Ordenar MesNombre por MesNum. Jerarquía para drill down: Año → Trimestre → MesNombre.
```

```dax
Fact_GastoDevengado =
SELECTCOLUMNS (
    brz_Gasto_Ica,
    "Fecha",          brz_Gasto_Ica[Fecha],
    "SEC_EJEC",       brz_Gasto_Ica[SEC_EJEC],
    "UBIGEO",         brz_Gasto_Ica[UBIGEO],
    "ClasifFuncKey",  brz_Gasto_Ica[ClasifFuncKey],
    "FuenteRubroKey", brz_Gasto_Ica[FuenteRubroKey],
    "CUI_KEY",        brz_Gasto_Ica[CUI_KEY],
    "TipoRegistro",   brz_Gasto_Ica[TipoRegistro],
    "Devengado",      brz_Gasto_Ica[Devengado],
    "PIA_Anual",      brz_Gasto_Ica[PIA_Anual],
    "PIM_Anual",      brz_Gasto_Ica[PIM_Anual]
)
```

```dax
Fact_IngresoRecaudado =
SELECTCOLUMNS (
    brz_Ingreso_Ica,
    "Fecha",          brz_Ingreso_Ica[Fecha],
    "SEC_EJEC",       brz_Ingreso_Ica[SEC_EJEC],
    "UBIGEO",         brz_Ingreso_Ica[UBIGEO],
    "FuenteRubroKey", brz_Ingreso_Ica[FuenteRubroKey],
    "Recaudado",      brz_Ingreso_Ica[Recaudado]
)
```

```dax
Dim_Entidad_UE =
VAR Claves =
    DISTINCT (
        UNION (
            SELECTCOLUMNS ( brz_Gasto_Ica,   "SEC_EJEC", brz_Gasto_Ica[SEC_EJEC] ),
            SELECTCOLUMNS ( brz_Ingreso_Ica, "SEC_EJEC", brz_Ingreso_Ica[SEC_EJEC] )
        )
    )
VAR ConAtributos =
    GENERATE (
        Claves,
        VAR k = [SEC_EJEC]
        -- Nombre vigente = el del año más reciente (los nombres de las UE cambian a veces entre años)
        VAR G = TOPN ( 1, FILTER ( brz_Gasto_Ica,   brz_Gasto_Ica[SEC_EJEC] = k ),   brz_Gasto_Ica[Anio],   DESC )
        VAR I = TOPN ( 1, FILTER ( brz_Ingreso_Ica, brz_Ingreso_Ica[SEC_EJEC] = k ), brz_Ingreso_Ica[Anio], DESC )
        RETURN
            ROW (
                "UE_Nombre",            COALESCE ( MAXX ( G, brz_Gasto_Ica[EJECUTORA_NOMBRE] ), MAXX ( I, brz_Ingreso_Ica[EJECUTORA_NOMBRE] ) ),
                "Pliego_Nombre",        MAXX ( G, brz_Gasto_Ica[PLIEGO_NOMBRE] ),
                "Sector_Nombre",        MAXX ( G, brz_Gasto_Ica[SECTOR_NOMBRE] ),
                "NivelGobierno",        LEFT ( COALESCE ( MAXX ( G, brz_Gasto_Ica[NIVEL_GOBIERNO] ), MAXX ( I, brz_Ingreso_Ica[NIVEL_GOBIERNO] ) ), 1 ),
                "NivelGobierno_Nombre", MAXX ( G, brz_Gasto_Ica[NIVEL_GOBIERNO_NOMBRE] ),
                "UBIGEO_UE",            COALESCE ( MAXX ( G, brz_Gasto_Ica[UBIGEO] ), MAXX ( I, brz_Ingreso_Ica[UBIGEO] ) )
            )
    )
RETURN
    ADDCOLUMNS ( ConAtributos, "TipoEntidad", IF ( [NivelGobierno] = "R", "Gobierno Regional de Ica", "Municipalidad" ) )
```

```dax
Dim_Ubigeo =
VAR Claves =
    DISTINCT (
        UNION (
            SELECTCOLUMNS ( brz_Gasto_Ica,   "UBIGEO", brz_Gasto_Ica[UBIGEO] ),
            SELECTCOLUMNS ( brz_Ingreso_Ica, "UBIGEO", brz_Ingreso_Ica[UBIGEO] )
        )
    )
RETURN
    GENERATE (
        Claves,
        VAR k = [UBIGEO]
        VAR G = TOPN ( 1, FILTER ( brz_Gasto_Ica,   brz_Gasto_Ica[UBIGEO] = k ),   brz_Gasto_Ica[Anio],   DESC )
        VAR I = TOPN ( 1, FILTER ( brz_Ingreso_Ica, brz_Ingreso_Ica[UBIGEO] = k ), brz_Ingreso_Ica[Anio], DESC )
        RETURN
            ROW (
                "Departamento", COALESCE ( MAXX ( G, brz_Gasto_Ica[DEPTO_UE_NOMBRE] ), MAXX ( I, brz_Ingreso_Ica[DEPTO_UE_NOMBRE] ) ),
                "Provincia",    COALESCE ( MAXX ( G, brz_Gasto_Ica[PROV_UE_NOMBRE] ),  MAXX ( I, brz_Ingreso_Ica[PROV_UE_NOMBRE] ) ),
                "Distrito",     COALESCE ( MAXX ( G, brz_Gasto_Ica[DIST_UE_NOMBRE] ),  MAXX ( I, brz_Ingreso_Ica[DIST_UE_NOMBRE] ) ),
                "CodProvincia", LEFT ( k, 4 )
            )
    )
-- Jerarquía con drill down: Departamento → Provincia → Distrito
```

```dax
Dim_ClasificadorFuncional =
VAR Claves = DISTINCT ( brz_Gasto_Ica[ClasifFuncKey] )
VAR ConAtributos =
    GENERATE (
        Claves,
        VAR k = [ClasifFuncKey]
        VAR G = TOPN ( 1, FILTER ( brz_Gasto_Ica, brz_Gasto_Ica[ClasifFuncKey] = k ), brz_Gasto_Ica[Anio], DESC )
        RETURN
            ROW (
                "FUNCION",                MAXX ( G, brz_Gasto_Ica[FUNCION] ),
                "FUNCION_NOMBRE",         MAXX ( G, brz_Gasto_Ica[FUNCION_NOMBRE] ),
                "DIVISION_NOMBRE",        MAXX ( G, brz_Gasto_Ica[DIVISION_FUNCIONAL_NOMBRE] ),
                "GRUPO_NOMBRE",           MAXX ( G, brz_Gasto_Ica[GRUPO_FUNCIONAL_NOMBRE] )
            )
    )
RETURN
    -- Funciones sociales según el clasificador funcional del MEF (verificar códigos en los datos):
    -- 18 Saneamiento · 20 Salud · 22 Educación · 23 Protección social
    ADDCOLUMNS ( ConAtributos, "EsFuncionSocial", [FUNCION] IN { "18", "20", "22", "23" } )
-- Jerarquía: FUNCION_NOMBRE → DIVISION_NOMBRE → GRUPO_NOMBRE
```

```dax
Dim_FuenteRubro =
VAR Claves =
    DISTINCT (
        UNION (
            SELECTCOLUMNS ( brz_Gasto_Ica,   "FuenteRubroKey", brz_Gasto_Ica[FuenteRubroKey] ),
            SELECTCOLUMNS ( brz_Ingreso_Ica, "FuenteRubroKey", brz_Ingreso_Ica[FuenteRubroKey] )
        )
    )
VAR ConAtributos =
    GENERATE (
        Claves,
        VAR k = [FuenteRubroKey]
        VAR G = TOPN ( 1, FILTER ( brz_Gasto_Ica,   brz_Gasto_Ica[FuenteRubroKey] = k ),   brz_Gasto_Ica[Anio],   DESC )
        VAR I = TOPN ( 1, FILTER ( brz_Ingreso_Ica, brz_Ingreso_Ica[FuenteRubroKey] = k ), brz_Ingreso_Ica[Anio], DESC )
        RETURN
            ROW (
                "FUENTE",        COALESCE ( MAXX ( G, brz_Gasto_Ica[FUENTE] ),        MAXX ( I, brz_Ingreso_Ica[FUENTE] ) ),
                "FUENTE_NOMBRE", COALESCE ( MAXX ( G, brz_Gasto_Ica[FUENTE_NOMBRE] ), MAXX ( I, brz_Ingreso_Ica[FUENTE_NOMBRE] ) ),
                "RUBRO",         COALESCE ( MAXX ( G, brz_Gasto_Ica[RUBRO] ),         MAXX ( I, brz_Ingreso_Ica[RUBRO] ) ),
                "RUBRO_NOMBRE",  COALESCE ( MAXX ( G, brz_Gasto_Ica[RUBRO_NOMBRE] ),  MAXX ( I, brz_Ingreso_Ica[RUBRO_NOMBRE] ) )
            )
    )
RETURN
    -- Agrupación de rubros para P5 y K8 (verificar los códigos en los datos)
    ADDCOLUMNS (
        ConAtributos,
        "GrupoRecurso",
            SWITCH (
                [RUBRO],
                "00", "Recursos ordinarios",
                "07", "FONCOMUN",
                "08", "Impuestos municipales",
                "09", "Recursos directamente recaudados",
                "18", "Canon, sobrecanon, regalías y participaciones",
                "Otros"
            )
    )
```

```dax
Dim_Proyecto =
VAR UEsIca    = DISTINCT ( brz_Gasto_Ica[SEC_EJEC] )
VAR F3Ica     = FILTER ( brz_Proyectos_PI, brz_Proyectos_PI[SEC_EJEC] IN UEsIca )
VAR Claves    =
    DISTINCT (
        UNION (
            SELECTCOLUMNS ( brz_Gasto_Ica, "CUI_KEY", brz_Gasto_Ica[CUI_KEY] ),
            SELECTCOLUMNS ( F3Ica,         "CUI_KEY", brz_Proyectos_PI[CUI] )
        )
    )
VAR ConAtributos =
    GENERATE (
        Claves,
        VAR k        = [CUI_KEY]
        VAR FilasK   = FILTER ( F3Ica, brz_Proyectos_PI[CUI] = k )
        VAR AnioK    = MAXX ( FilasK, brz_Proyectos_PI[Anio] )                       -- último año reportado por el MEF
        VAR FotoK    = FILTER ( FilasK, brz_Proyectos_PI[Anio] = AnioK )
        VAR NomF3    = MAXX ( FotoK, brz_Proyectos_PI[NOMBRE_INVERSION] )
        VAR NomGasto = MAXX ( FILTER ( brz_Gasto_Ica, brz_Gasto_Ica[CUI_KEY] = k ), brz_Gasto_Ica[CUI_NOMBRE] )
        VAR Costo    = MAXX ( FotoK, brz_Proyectos_PI[COSTO_ACTUALIZADO] )
        VAR DevAcum  = SUMX ( FotoK, brz_Proyectos_PI[DEV_ACUM_ANT] + brz_Proyectos_PI[DEVENGADO_ANIO] )
        RETURN
            ROW (
                "EsProyecto",          k <> "SIN_CUI",
                "NombreInversion",     IF ( k = "SIN_CUI", "Actividades y acciones (no es inversión)", COALESCE ( NomF3, NomGasto, "Sin nombre" ) ),
                "AnioUltimoReporte",   AnioK,
                "CostoActualizado",    Costo,
                "DevengadoAcumulado",  DevAcum,
                "AvanceFinancieroAcum", DIVIDE ( DevAcum, Costo ),
                "BrechaCostoDevengado", IF ( NOT ISBLANK ( Costo ), Costo - DevAcum )
            )
    )
RETURN
    ADDCOLUMNS (
        ConAtributos,
        "RangoCosto",
            SWITCH (
                TRUE (),
                ISBLANK ( [CostoActualizado] ),   "Sin dato",
                [CostoActualizado] < 1000000,     "1 · < S/ 1 M",
                [CostoActualizado] < 10000000,    "2 · S/ 1–10 M",
                [CostoActualizado] < 50000000,    "3 · S/ 10–50 M",
                "4 · ≥ S/ 50 M"
            )
    )
```

> **Recomendación de memoria y velocidad:** ocultar las tablas `brz_*` en la vista de informe. Los hechos y dimensiones calculadas solo contienen datos de Ica, así que duplicarlos en memoria cuesta poco. Y como las dimensiones se derivan de `brz_*` y no de los hechos, **no hay dependencias circulares** al crear las relaciones.

### 3.5 Diccionario de datos

| Tabla | Columna | Tipo de dato | Rol | Descripción |
|---|---|---|---|---|
| Fact_GastoDevengado | Fecha | Fecha | FK → Dim_Calendario | Primer día del mes de ejecución; en las filas de marco anual, diciembre o el mes de corte |
| Fact_GastoDevengado | SEC_EJEC | Texto | FK → Dim_Entidad_UE | Código de la unidad ejecutora (MEF) |
| Fact_GastoDevengado | UBIGEO | Texto (6) | FK → Dim_Ubigeo | Ubigeo de la sede de la unidad ejecutora |
| Fact_GastoDevengado | ClasifFuncKey | Texto | FK → Dim_ClasificadorFuncional | Función \| División \| Grupo funcional |
| Fact_GastoDevengado | FuenteRubroKey | Texto | FK → Dim_FuenteRubro | Fuente de financiamiento \| Rubro |
| Fact_GastoDevengado | CUI_KEY | Texto (7) | FK → Dim_Proyecto | Código Único de Inversiones, o "SIN_CUI" si es actividad |
| Fact_GastoDevengado | TipoRegistro | Texto | Atributo (degenerado) | "Ejecución" (mensual) o "Marco anual" (PIA/PIM) |
| Fact_GastoDevengado | Devengado | Decimal fijo (S/) | Métrica aditiva | Gasto devengado del mes |
| Fact_GastoDevengado | PIA_Anual | Decimal fijo (S/) | Métrica semiaditiva | Presupuesto institucional de apertura (una sola vez por clave y año) |
| Fact_GastoDevengado | PIM_Anual | Decimal fijo (S/) | Métrica semiaditiva | Presupuesto institucional modificado vigente (último valor del año) |
| Fact_IngresoRecaudado | Fecha | Fecha | FK → Dim_Calendario | Primer día del mes de recaudación |
| Fact_IngresoRecaudado | SEC_EJEC | Texto | FK → Dim_Entidad_UE | Unidad ejecutora que recauda |
| Fact_IngresoRecaudado | UBIGEO | Texto (6) | FK → Dim_Ubigeo | Ubigeo de la unidad ejecutora |
| Fact_IngresoRecaudado | FuenteRubroKey | Texto | FK → Dim_FuenteRubro | Fuente \| Rubro del ingreso |
| Fact_IngresoRecaudado | Recaudado | Decimal fijo (S/) | Métrica aditiva | Ingreso recaudado del mes (puede ser negativo por devoluciones) |
| Dim_Calendario | Fecha | Fecha | PK | Día calendario 2021-01-01 → 2027-12-31 (tabla de fechas marcada) |
| Dim_Calendario | Año · MesNum · MesNombre · Trimestre · Semestre | Entero / Texto | Atributo (jerarquía) | Navegación temporal Año → Trimestre → Mes |
| Dim_Calendario | FechaMes · AñoMes | Fecha / Entero | Atributo | Eje continuo para el pronóstico (FechaMes) y orden (AñoMes) |
| Dim_Entidad_UE | SEC_EJEC | Texto | PK | Código de la unidad ejecutora |
| Dim_Entidad_UE | UE_Nombre · Pliego_Nombre · Sector_Nombre | Texto | Atributo | Nombres vigentes (los del año más reciente) |
| Dim_Entidad_UE | NivelGobierno · NivelGobierno_Nombre · TipoEntidad | Texto | Atributo | R/M; "Gobierno Regional de Ica" o "Municipalidad" |
| Dim_Entidad_UE | UBIGEO_UE | Texto | Atributo | Ubigeo de la sede (solo informativo; la relación va por el hecho) |
| Dim_Ubigeo | UBIGEO | Texto (6) | PK | Código INEI departamento + provincia + distrito |
| Dim_Ubigeo | Departamento · Provincia · Distrito · CodProvincia | Texto | Atributo (jerarquía) | Navegación territorial |
| Dim_ClasificadorFuncional | ClasifFuncKey | Texto | PK | Llave compuesta del clasificador funcional |
| Dim_ClasificadorFuncional | FUNCION · FUNCION_NOMBRE · DIVISION_NOMBRE · GRUPO_NOMBRE | Texto | Atributo (jerarquía) | Clasificador funcional del MEF |
| Dim_ClasificadorFuncional | EsFuncionSocial | Booleano | Atributo | Verdadero para saneamiento, salud, educación y protección social (KPI K4) |
| Dim_FuenteRubro | FuenteRubroKey | Texto | PK | Fuente \| Rubro |
| Dim_FuenteRubro | FUENTE · FUENTE_NOMBRE · RUBRO · RUBRO_NOMBRE | Texto | Atributo | Clasificación del financiamiento |
| Dim_FuenteRubro | GrupoRecurso | Texto | Atributo | Recursos ordinarios / FONCOMUN / Impuestos municipales / RDR / Canon y regalías / Otros |
| Dim_Proyecto | CUI_KEY | Texto (7) | PK | Código Único de Inversiones; "SIN_CUI" agrupa las actividades |
| Dim_Proyecto | NombreInversion · AnioUltimoReporte · RangoCosto · EsProyecto | Texto / Entero / Booleano | Atributo | Datos del proyecto según F3 (o según F1 si no figura en F3) |
| Dim_Proyecto | CostoActualizado · DevengadoAcumulado · AvanceFinancieroAcum · BrechaCostoDevengado | Decimal / % | Atributo numérico (foto) | Situación del proyecto en el último reporte; no se suma entre años |
| Reg_Entrenamiento | SEC_EJEC · FechaMes | Texto / Fecha | Llave compuesta | Grano UE × Año-Mes del modelo de regresión |
| Reg_Entrenamiento | Devengado | Decimal | Variable objetivo Y | Devengado mensual de la UE |
| Reg_Entrenamiento | Recaudado · Recaudado_t1 · PIM · RatioInversion | Decimal | Predictores X numéricos | Recaudación del mes y del mes anterior, PIM anual, % del PIM destinado a proyectos |
| Reg_Entrenamiento | NivelGobierno · FuentePrincipal · FuncionPrincipal · Mes | Texto / Entero | Predictores X categóricos | Fuente y función con mayor PIM de la UE en el año; mes (estacionalidad) |
| Tab_Coeficientes · Tab_Metricas · Tab_Backtest_ETS | — | Varios | Tabla estática | Resultados del modelo y de la validación, ingresados con "Introducir datos" (respaldo sin Python) |

---

## 4. Ingeniería de medidas DAX (Criterio 4 · 3 pts)

**Preparación:** crear con *Introducir datos* una tabla vacía `_Medidas` y guardar ahí todas las medidas. Las que empiezan con `_` son auxiliares y van ocultas.

### 4.1 Auxiliares (ocultas)

```dax
_Fecha Corte =
-- Primer día del último mes cerrado que se cargó (el ETL ya truncó los meses abiertos)
CALCULATE (
    MAX ( Fact_GastoDevengado[Fecha] ),
    REMOVEFILTERS (),
    Fact_GastoDevengado[TipoRegistro] = "Ejecución"
)
```

```dax
_Devengado Acumulado Periodo =
-- Numerador del avance: acumulado del año si hay UN solo año en contexto;
-- con varios años (totales), el devengado total del rango (DATESYTD solo vería el último año)
IF (
    HASONEVALUE ( Dim_Calendario[Año] ),
    [Devengado YTD],
    [Devengado Total]
)
```

### 4.2 Medidas base y semiaditivas (5)

```dax
Devengado Total =
-- Medida aditiva: suma del devengado mensual. Las filas de "Marco anual" tienen Devengado en blanco.
SUM ( Fact_GastoDevengado[Devengado] )
-- Formato: "S/ "#,0
```

```dax
PIM Vigente =
-- Semiaditiva: el PIM es anual. Se quita cualquier filtro de mes/trimestre del calendario y se
-- vuelven a aplicar solo los AÑOS visibles. En un gráfico mensual cada mes muestra el PIM del año,
-- y en un total de varios años se suman los PIM anuales sin duplicarlos.
VAR AniosVisibles = VALUES ( Dim_Calendario[Año] )
RETURN
    CALCULATE (
        SUM ( Fact_GastoDevengado[PIM_Anual] ),
        REMOVEFILTERS ( Dim_Calendario ),
        AniosVisibles
    )
```

```dax
PIA Inicial =
-- Misma lógica semiaditiva que PIM Vigente, aplicada al presupuesto de apertura
VAR AniosVisibles = VALUES ( Dim_Calendario[Año] )
RETURN
    CALCULATE (
        SUM ( Fact_GastoDevengado[PIA_Anual] ),
        REMOVEFILTERS ( Dim_Calendario ),
        AniosVisibles
    )
```

```dax
% Avance Ejecución =
-- KPI K1. Avance acumulado: en el mes M de un año = devengado de enero a M / PIM anual
DIVIDE ( [_Devengado Acumulado Periodo], [PIM Vigente] )
-- Formato: 0.0 %. Formato condicional sugerido: < 70 % rojo · 70–89 % ámbar · ≥ 90 % verde
```

```dax
Saldo Presupuestal =
-- PIM que aún no se devenga en el periodo (base de KPI K2)
VAR PIM = [PIM Vigente]
RETURN
    IF ( NOT ISBLANK ( PIM ), PIM - [_Devengado Acumulado Periodo] )
```

### 4.3 Inteligencia de tiempo sobre `Dim_Calendario` (5)

```dax
Devengado YTD =
-- Acumulado del año calendario hasta la última fecha del contexto
CALCULATE ( [Devengado Total], DATESYTD ( Dim_Calendario[Fecha] ) )
```

```dax
Devengado PY (Año Anterior) =
-- Mismo periodo del contexto, desplazado un año (un mes → el mismo mes del año anterior;
-- un año completo → el año anterior completo)
CALCULATE ( [Devengado Total], SAMEPERIODLASTYEAR ( Dim_Calendario[Fecha] ) )
```

```dax
Devengado SPLY YTD =
-- Acumulado del AÑO ANTERIOR hasta el MISMO MES del año actual, limitado al último mes cerrado.
-- Evita comparar 2026 (enero–corte) con 2025 completo.
VAR FechaCorte     = EOMONTH ( [_Fecha Corte], 0 )
VAR InicioContexto = MIN ( Dim_Calendario[Fecha] )
VAR FinContexto    = MIN ( MAX ( Dim_Calendario[Fecha] ), FechaCorte )
VAR FinPY          = EOMONTH ( FinContexto, -12 )
VAR InicioPY       = DATE ( YEAR ( FinPY ), 1, 1 )
RETURN
    IF (
        InicioContexto <= FechaCorte,
        CALCULATE ( [Devengado Total], DATESBETWEEN ( Dim_Calendario[Fecha], InicioPY, FinPY ) )
    )
```

```dax
Variación Interanual % (YoY) =
-- KPI K6. Compara acumulados equivalentes (YTD frente a SPLY YTD); solo con un año en contexto
VAR Actual   = [Devengado YTD]
VAR Anterior = [Devengado SPLY YTD]
RETURN
    IF (
        HASONEVALUE ( Dim_Calendario[Año] ) && NOT ISBLANK ( Anterior ),
        DIVIDE ( Actual - Anterior, Anterior )
    )
```

```dax
Promedio Móvil 3 Meses =
-- Suaviza el pico de diciembre. Solo devuelve valor si los 3 meses tienen datos (no se promedian meses abiertos)
VAR FinPeriodo    = MAX ( Dim_Calendario[Fecha] )
VAR Ventana       = DATESINPERIOD ( Dim_Calendario[Fecha], FinPeriodo, -3, MONTH )
VAR Total3M       = CALCULATE ( [Devengado Total], Ventana )
VAR MesesConDatos =
    CALCULATE (
        DISTINCTCOUNT ( Fact_GastoDevengado[Fecha] ),
        Ventana,
        Fact_GastoDevengado[TipoRegistro] = "Ejecución"
    )
RETURN
    IF ( MesesConDatos = 3, DIVIDE ( Total3M, 3 ) )
```

### 4.4 Cruce multifuente: gasto, ingreso e inversión (3)

```dax
Recaudación Total =
-- Ingreso recaudado (F2). Responde a Calendario, Entidad, Ubigeo y Fuente/Rubro (dimensiones conformadas)
SUM ( Fact_IngresoRecaudado[Recaudado] )
```

```dax
Ratio Cobertura Ingreso/Gasto =
-- KPI K8 y pregunta P5. El ingreso NO tiene función ni proyecto: si el usuario filtra esas
-- dimensiones, el numerador seguiría siendo el total y la razón engañaría. Por eso se bloquea.
IF (
    ISFILTERED ( Dim_ClasificadorFuncional ) || ISFILTERED ( Dim_Proyecto ),
    BLANK (),
    DIVIDE ( [Recaudación Total], [Devengado Total] )
)
```

```dax
% Ejecución Proyectos de Inversión =
-- KPI K7. Avance de la cartera de inversiones (F1 marcado con CUI; atributos de F3 vía Dim_Proyecto)
VAR DevProyectos = CALCULATE ( [_Devengado Acumulado Periodo], KEEPFILTERS ( Dim_Proyecto[EsProyecto] = TRUE () ) )
VAR PIMProyectos = CALCULATE ( [PIM Vigente],                 KEEPFILTERS ( Dim_Proyecto[EsProyecto] = TRUE () ) )
RETURN
    DIVIDE ( DevProyectos, PIMProyectos )
```

**Resumen para el informe (criterio 4: "explicadas")**

| # | Medida | Grupo | Qué resuelve |
|---:|---|---|---|
| 1 | Devengado Total | Base | Medida aditiva principal |
| 2 | PIM Vigente | Semiaditiva | PIM anual sin multiplicarlo por 12 |
| 3 | PIA Inicial | Semiaditiva | Presupuesto de apertura sin duplicar |
| 4 | % Avance Ejecución | Base / KPI K1 | Avance acumulado sobre el PIM |
| 5 | Saldo Presupuestal | Base / KPI K2 | PIM pendiente de ejecutar |
| 6 | Devengado YTD | Tiempo | Acumulado del año |
| 7 | Devengado PY (Año Anterior) | Tiempo | Mismo periodo del año anterior |
| 8 | Devengado SPLY YTD | Tiempo | Acumulado comparable, limitado al corte |
| 9 | Variación Interanual % (YoY) | Tiempo / KPI K6 | Crecimiento comparable |
| 10 | Promedio Móvil 3 Meses | Tiempo | Tendencia sin el ruido estacional |
| 11 | Recaudación Total | Multifuente | Ingreso del mismo contexto |
| 12 | Ratio Cobertura Ingreso/Gasto | Multifuente / KPI K8 | Dependencia frente a autonomía financiera |
| 13 | % Ejecución Proyectos de Inversión | Multifuente / KPI K7 | Capacidad de inversión |
| aux | _Fecha Corte · _Devengado Acumulado Periodo | Auxiliares | Corte común y numerador seguro |

---

## 5. Implementación predictiva dual sin riesgo de fallo (Criterios 5 y 6 · 7 pts)

### 5.1 Componente A — Serie mensual con pronóstico nativo (ETS)

Power BI incluye un pronóstico de **suavizado exponencial** en el panel *Análisis* del gráfico de líneas. **No requiere Python** y viaja dentro del `.pbix`.

**Requisitos del visual**
- Eje X: `Dim_Calendario[FechaMes]` como **campo, no como jerarquía**, con *Tipo de eje = Continuo*.
- Eje Y: **una sola medida** (`[Devengado Total]`), sin leyenda ni múltiplos pequeños. Si no, la opción *Previsión* no aparece.
- La serie termina en el mes de corte. Gracias al truncado del ETL, no hay meses parciales que arrastren la curva hacia abajo.

**Se usan dos visuales**

Con "ignorar últimos 3 puntos", el pronóstico arranca 3 meses antes del final. Por eso la validación y el pronóstico de 2027 se separan:

| Configuración (Análisis → Previsión) | Visual V1 · Validación (backtesting) | Visual V2 · Pronóstico 2027 |
|---|---|---|
| Unidades | Puntos | Puntos |
| Longitud de la previsión | **3** | **12 + meses que falten para cerrar 2026** (p. ej., con corte en 2026-11: **13** = dic 2026 + ene–dic 2027) |
| Omitir los últimos | **3** puntos | **0** puntos |
| Intervalo de confianza | **95 %** | **95 %** |
| Estacionalidad | **12** puntos (manual; no dejarla en automático) | **12** puntos |
| Título que expresa el hallazgo (exigencia de la guía) | "El modelo reproduce los últimos 3 meses con un error de X %" | "Se proyecta un devengado de S/ X M para 2027, con un pico en diciembre" |

**Cómo calcular el error del backtesting** (el pronóstico nativo no expone sus valores a DAX):
1. En V1, pasar el cursor por los 3 meses ocultos y anotar el valor pronosticado de cada uno (el tooltip lo muestra junto a los límites superior e inferior).
2. Crear con *Introducir datos* la tabla `Tab_Backtest_ETS` con las columnas `FechaMes`, `Real` (el valor de `[Devengado Total]`) y `Pronostico`.
3. Agregar la medida y mostrarla en una tarjeta al lado de V1:

```dax
MAPE Backtest ETS =
-- Error porcentual absoluto medio de los 3 meses de validación
AVERAGEX (
    Tab_Backtest_ETS,
    DIVIDE ( ABS ( Tab_Backtest_ETS[Real] - Tab_Backtest_ETS[Pronostico] ), Tab_Backtest_ETS[Real] )
)
```

> **Limitaciones que hay que declarar (criterio 6).** El pronóstico es univariado: no "sabe" de cambios de gestión, normas ni transferencias extraordinarias. El intervalo del 95 % se amplía conforme avanza el horizonte. Además, se recalcula con los filtros activos: si se filtra solo el GORE, se obtiene el pronóstico del GORE.

### 5.2 Componente B — Regresión multivariable (Semana 15)

#### 5.2.1 Tabla de entrenamiento · grano: unidad ejecutora × año-mes

Se construye como **tabla calculada DAX** a partir del modelo ya cargado, sin volver a leer los CSV. No tiene relaciones; así se evitan dependencias circulares.

| Variable | Rol | Definición | ¿Por qué no hay fuga de información? |
|---|---|---|---|
| `Devengado` | **Y** | Devengado de la UE en el mes | — |
| `Recaudado` | X numérica | Recaudación de la UE en el mismo mes | Es otro flujo (ingreso), no una etapa del gasto |
| `Recaudado_t1` | X numérica | Recaudación del mes anterior | Se conoce antes del devengado |
| `PIM` | X numérica | PIM anual vigente de la UE | Es el marco, no la ejecución (ver la advertencia de abajo) |
| `RatioInversion` | X numérica | PIM de proyectos / PIM total de la UE en el año | Estructura del presupuesto |
| `NivelGobierno` | X categórica | R / M | Atributo fijo |
| `FuentePrincipal` | X categórica | Fuente con mayor PIM de la UE en el año | Estructura del presupuesto |
| `FuncionPrincipal` | X categórica | Función con mayor PIM de la UE en el año | Estructura del presupuesto |
| `Mes` | X categórica | 1–12 (estacionalidad) | Calendario |
| **Excluidas** | — | `Girado` (posterior al devengado); `Compromiso` y `Certificado` (simultáneos, del mismo flujo) | Usarlas sería explicar el devengado con el propio devengado |

> **Advertencia honesta para la sustentación.** El PIM vigente incorpora modificaciones hechas durante el año, algunas posteriores al mes que se predice. Para una versión estrictamente ex ante, se puede reemplazar `PIM` por `PIA` (en el script basta cambiar el nombre en `COLS_NUM`) y comparar los R². Esa comparación sirve como prueba de robustez.

```dax
Reg_Entrenamiento =
VAR Base =
    SUMMARIZECOLUMNS (
        Dim_Entidad_UE[SEC_EJEC],
        Dim_Entidad_UE[NivelGobierno],
        Dim_Calendario[FechaMes],
        "Devengado", [Devengado Total]
    )
VAR ConX =
    ADDCOLUMNS (
        Base,
        "Recaudado",        COALESCE ( [Recaudación Total], 0 ),
        "Recaudado_t1",     COALESCE ( CALCULATE ( [Recaudación Total], PREVIOUSMONTH ( Dim_Calendario[Fecha] ) ), 0 ),
        "PIM",              [PIM Vigente],
        "RatioInversion",   DIVIDE ( CALCULATE ( [PIM Vigente], Dim_Proyecto[EsProyecto] = TRUE () ), [PIM Vigente] ),
        "FuncionPrincipal", CALCULATE ( MAXX ( TOPN ( 1, VALUES ( Dim_ClasificadorFuncional[FUNCION_NOMBRE] ), [PIM Vigente] ),
                                               Dim_ClasificadorFuncional[FUNCION_NOMBRE] ) ),
        "FuentePrincipal",  CALCULATE ( MAXX ( TOPN ( 1, VALUES ( Dim_FuenteRubro[FUENTE_NOMBRE] ), [PIM Vigente] ),
                                               Dim_FuenteRubro[FUENTE_NOMBRE] ) ),
        "Mes",              MONTH ( Dim_Calendario[FechaMes] )
    )
RETURN
    FILTER ( ConX, [Devengado] > 0 && NOT ISBLANK ( [PIM] ) )
-- Tamaño esperado: ~70 UE × ~70 meses ≈ 5 000 filas (muy por debajo del límite que Power BI pasa a un visual de Python)
```

#### 5.2.2 Script de Python (visual de Python de Power BI · también corre fuera de Power BI)

**Instalación previa (solo en la computadora del equipo):** `pip install pandas numpy matplotlib scikit-learn`. Luego, en *Archivo → Opciones → Scripts de Python*, seleccionar el intérprete.

**Campos que se arrastran al visual** (desde `Reg_Entrenamiento`, todos en *No resumir*): `SEC_EJEC`, `FechaMes`, `Devengado`, `Recaudado`, `Recaudado_t1`, `PIM`, `RatioInversion`, `NivelGobierno`, `FuentePrincipal`, `FuncionPrincipal`, `Mes`.


```python
# =============================================================================
# Visual de Python · Regresión lineal multivariable del Devengado mensual
# TF Inteligencia de Negocios · UTP 2026-2 · GORE Ica y municipalidades (Semana 15)
#
# EN POWER BI: Power BI crea automáticamente el DataFrame "dataset" con los campos
#   arrastrados al visual. SEC_EJEC y FechaMes son obligatorios: Power BI elimina
#   filas duplicadas y estas dos columnas hacen única cada fila (grano UE x mes).
# FUERA DE POWER BI: lee "reg_entrenamiento.csv" (exportado desde una tabla del
#   informe con "Exportar datos"), guarda la figura y exporta coeficientes y
#   métricas a CSV para el respaldo nativo. Sin ese archivo usa datos sintéticos
#   solo para comprobar que el script corre.
# Sin fuga de información: no se usan Girado, Compromiso ni Certificado.
# =============================================================================
import os

import numpy as np
import pandas as pd
import matplotlib

EN_POWER_BI = "dataset" in globals()
if not EN_POWER_BI:
    matplotlib.use("Agg")  # sin ventana: la figura se guarda como PNG
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

# ---------------------------------------------------------------- 1. Configuración
COL_Y = "Devengado"
COL_FECHA = "FechaMes"
COLS_NUM = ["Recaudado", "Recaudado_t1", "PIM", "RatioInversion"]  # cambiar "PIM" por "PIA" para la prueba ex ante
COLS_CAT = ["NivelGobierno", "FuentePrincipal", "FuncionPrincipal", "Mes"]
MONTOS_LOG = ["Recaudado", "Recaudado_t1", "PIM", "PIA"]           # montos que se pasan a escala logarítmica
USAR_LOG = True        # log(1+x) reduce el peso de las UE muy grandes (GORE frente a distritos pequeños)
MESES_PRUEBA = 12      # los últimos 12 meses se reservan para validar (separación temporal, sin mezclar)
TOP_COEF = 15


def datos_sinteticos(semilla: int = 7) -> pd.DataFrame:
    """Datos de demostración con la misma estructura que Reg_Entrenamiento."""
    rng = np.random.default_rng(semilla)
    fechas = pd.date_range("2021-01-01", "2026-11-01", freq="MS")
    filas = []
    for i in range(25):
        nivel = "R" if i < 5 else "M"
        pim = rng.uniform(2e7, 3e8) if nivel == "R" else rng.uniform(3e6, 6e7)
        ratio = rng.uniform(0.1, 0.7)
        funcion = rng.choice(["EDUCACION", "SALUD", "TRANSPORTE", "SANEAMIENTO"])
        fuente = rng.choice(["RECURSOS ORDINARIOS", "RECURSOS DETERMINADOS"])
        rec_prev = 0.0
        for f in fechas:
            estacional = 2.2 if f.month == 12 else (0.6 if f.month <= 2 else 1.0)
            rec = max(0.0, pim * 0.01 * rng.lognormal(0, 0.4))
            dev = max(1.0, pim / 12 * estacional * (0.7 + 0.2 * ratio) + 0.8 * rec_prev
                      + rng.normal(0, pim * 0.005))
            filas.append({"SEC_EJEC": f"{i:06d}", "FechaMes": f, "Devengado": dev,
                          "Recaudado": rec, "Recaudado_t1": rec_prev, "PIM": pim,
                          "RatioInversion": ratio, "NivelGobierno": nivel,
                          "FuentePrincipal": fuente, "FuncionPrincipal": funcion,
                          "Mes": f.month})
            rec_prev = rec
    return pd.DataFrame(filas)


# ---------------------------------------------------------------- 2. Datos
if EN_POWER_BI:
    df = dataset.copy()  # noqa: F821  (variable creada por Power BI)
elif os.path.exists("reg_entrenamiento.csv"):
    df = pd.read_csv("reg_entrenamiento.csv")
else:
    df = datos_sinteticos()

df[COL_FECHA] = pd.to_datetime(df[COL_FECHA], errors="coerce", dayfirst=True)
for c in [COL_Y] + COLS_NUM:
    df[c] = pd.to_numeric(df[c], errors="coerce")
for c in ("Recaudado", "Recaudado_t1"):
    if c in df.columns:
        df[c] = df[c].fillna(0)
if "Mes" in df.columns:
    df["Mes"] = pd.to_numeric(df["Mes"], errors="coerce").fillna(0).astype(int).astype(str)
for c in COLS_CAT:
    df[c] = df[c].astype(str).str.strip().replace({"": "SIN DATO", "nan": "SIN DATO", "None": "SIN DATO"})

df = df.dropna(subset=[COL_FECHA, COL_Y] + COLS_NUM)
df = df[df[COL_Y] > 0].sort_values(COL_FECHA).reset_index(drop=True)

# ---------------------------------------------------------------- 3. Variables
y = np.log1p(df[COL_Y]) if USAR_LOG else df[COL_Y]
X_num = df[COLS_NUM].copy()
if USAR_LOG:
    for c in COLS_NUM:
        if c in MONTOS_LOG:
            X_num[c] = np.log1p(X_num[c].clip(lower=0))
X_cat = pd.get_dummies(df[COLS_CAT], drop_first=True, dtype=float)  # categoría base = la primera
X = pd.concat([X_num, X_cat], axis=1)

# Separación temporal: entrenar con el pasado, validar con los últimos meses
ultima = df[COL_FECHA].max()
inicio_prueba = ultima - pd.DateOffset(months=MESES_PRUEBA - 1)
es_prueba = (df[COL_FECHA] >= inicio_prueba).to_numpy()
if es_prueba.sum() < 10 or (~es_prueba).sum() < 30:
    raise ValueError("Muy pocas filas para separar entrenamiento y prueba: revise el filtro del visual.")

# Estandarización de las numéricas con la media y desviación del ENTRENAMIENTO (coeficientes comparables)
media = X.loc[~es_prueba, COLS_NUM].mean()
desv = X.loc[~es_prueba, COLS_NUM].std(ddof=0).replace(0, 1)
X[COLS_NUM] = (X[COLS_NUM] - media) / desv

# ---------------------------------------------------------------- 4. Modelo y métricas
modelo = LinearRegression()
modelo.fit(X[~es_prueba], y[~es_prueba])
pred = pd.Series(modelo.predict(X), index=df.index)

r2_ent = r2_score(y[~es_prueba], pred[~es_prueba])
r2_pru = r2_score(y[es_prueba], pred[es_prueba])
real_soles = df[COL_Y]
pred_soles = (np.expm1(pred) if USAR_LOG else pred).clip(lower=0)
mae_pru = mean_absolute_error(real_soles[es_prueba], pred_soles[es_prueba])

coef = (pd.DataFrame({"Variable": X.columns, "Coeficiente": modelo.coef_})
          .assign(Magnitud=lambda d: d["Coeficiente"].abs())
          .sort_values("Magnitud", ascending=False)
          .drop(columns="Magnitud")
          .reset_index(drop=True))
coef["Efecto"] = np.where(coef["Coeficiente"] > 0, "Aumenta el devengado", "Reduce el devengado")

metricas = pd.DataFrame({
    "Metrica": ["R2 entrenamiento", "R2 prueba", "MAE prueba (S/ por UE-mes)", "Filas entrenamiento",
                "Filas prueba", "Inicio prueba", "Escala", "Intercepto"],
    "Valor": [round(r2_ent, 4), round(r2_pru, 4), round(mae_pru, 2), int((~es_prueba).sum()),
              int(es_prueba.sum()), inicio_prueba.strftime("%Y-%m"), "log(1+x)" if USAR_LOG else "soles",
              round(float(modelo.intercept_), 4)],
})

# ---------------------------------------------------------------- 5. Gráfico
fig, ejes = plt.subplots(1, 3, figsize=(18, 6))

top = coef.head(TOP_COEF).iloc[::-1]
ejes[0].barh(top["Variable"], top["Coeficiente"],
             color=["#2E7D32" if v > 0 else "#C62828" for v in top["Coeficiente"]])
ejes[0].axvline(0, color="grey", linewidth=0.8)
ejes[0].set_title(f"Top {TOP_COEF} coeficientes\n(numéricas estandarizadas"
                  f"{'; Y y montos en log' if USAR_LOG else ''})", fontsize=10)
ejes[0].tick_params(axis="y", labelsize=8)

r_p, p_p = real_soles[es_prueba] / 1e6, pred_soles[es_prueba] / 1e6
lim = float(max(r_p.max(), p_p.max())) * 1.05
ejes[1].scatter(r_p, p_p, s=14, alpha=0.6, color="#1565C0")
ejes[1].plot([0, lim], [0, lim], linestyle="--", color="grey", linewidth=1)
ejes[1].set_xlim(0, lim)
ejes[1].set_ylim(0, lim)
ejes[1].set_xlabel("Real (millones S/)")
ejes[1].set_ylabel("Predicho (millones S/)")
ejes[1].set_title(f"Real vs. predicho · prueba (últimos {MESES_PRUEBA} meses)", fontsize=10)

serie = (pd.DataFrame({"Fecha": df[COL_FECHA], "Real": real_soles, "Predicho": pred_soles})
           .groupby("Fecha").sum() / 1e6)
ejes[2].plot(serie.index, serie["Real"], label="Real", color="#263238")
ejes[2].plot(serie.index, serie["Predicho"], label="Predicho", color="#EF6C00", linestyle="--")
ejes[2].axvspan(inicio_prueba, ultima, color="#FFE0B2", alpha=0.5, label="Periodo de prueba")
ejes[2].set_title("Devengado mensual agregado (millones S/)", fontsize=10)
ejes[2].legend(loc="upper left", fontsize=8)

fig.suptitle(f"Regresión lineal multivariable · R² entrenamiento = {r2_ent:.2f} · R² prueba = {r2_pru:.2f} · "
             f"MAE prueba = S/ {mae_pru / 1e6:,.2f} M por UE-mes · n = {len(df):,}", fontsize=12)
fig.tight_layout(rect=[0, 0, 1, 0.93])

# ---------------------------------------------------------------- 6. Exportación para el respaldo nativo
if not EN_POWER_BI:
    coef.to_csv("coeficientes_regresion.csv", index=False, encoding="utf-8-sig")
    metricas.to_csv("metricas_regresion.csv", index=False, encoding="utf-8-sig")
    fig.savefig("regresion_devengado.png", dpi=150)
    print(metricas.to_string(index=False))
    print(coef.head(TOP_COEF).to_string(index=False))

plt.show()
```

> **Probado:** el script se ejecutó de principio a fin fuera de Power BI con los datos sintéticos (scikit-learn 1.9, pandas 3.0). Generó la figura de 3 paneles y los dos CSV de respaldo. Los R² de esa prueba **no** son resultados del proyecto, porque los datos sintéticos están hechos para ajustar bien; los reales serán más bajos.

**Cómo leer el gráfico en la sustentación**
- **Panel 1:** las barras verdes aumentan el devengado y las rojas lo reducen. Como las variables numéricas están estandarizadas y en escala logarítmica, la **magnitud** indica qué pesa más (por ejemplo, "un mes de diciembre pesa más que la recaudación"). Las variables `Mes_*` se comparan contra enero, que es la categoría base.
- **Panel 2:** cuanto más cerca de la diagonal, mejor predice el modelo meses que **no** usó para entrenar.
- **Panel 3:** la franja naranja es el periodo de prueba. Si la línea punteada sigue a la real dentro de la franja, el modelo generaliza.
- **R² de prueba frente a R² de entrenamiento:** si el de prueba es mucho menor, hay sobreajuste. Eso se declara como limitación.

### 5.3 Plan de respaldo nativo obligatorio (el `.pbix` puntúa aunque el docente no tenga Python)

> **Punto de partida.** El `.pbix` **siempre abre**, porque los datos quedan guardados dentro del archivo y abrirlo no dispara una actualización. Lo único que puede fallar es el visual de Python, que mostraría un aviso de error. Para que ninguna página quede "rota", la regresión se presenta **primero con visuales nativos** y el visual de Python queda como complemento, en una página aparte.

| Elemento | Dónde | Configuración | Qué responde |
|---|---|---|---|
| **Influenciadores clave** (nativo) | Página 3 · "Causas" | *Analizar:* `Reg_Entrenamiento[Devengado]` · *Explicar por:* Recaudado, Recaudado_t1, PIM, RatioInversion, NivelGobierno, FuentePrincipal, FuncionPrincipal, Mes · *Expandir por:* SEC_EJEC y FechaMes (fija el grano UE × mes) | P3: qué factores elevan el devengado y en cuánto |
| **Árbol de descomposición** (nativo) | Página 3 | *Analizar:* `[Saldo Presupuestal]` · *Explicar por:* TipoEntidad → UE_Nombre → FUNCION_NOMBRE → GrupoRecurso → NombreInversion · usar las divisiones de IA "valor alto" | P1 y P4: dónde se concentra lo no ejecutado (drill down) |
| **Tabla estática `Tab_Coeficientes`** | Página 3 | *Inicio → Introducir datos*: pegar `coeficientes_regresion.csv` (Variable, Coeficiente, Efecto). Visual de tabla con barras de datos como formato condicional | Coeficientes del modelo de la Semana 15 **sin necesidad de Python** |
| **Tabla estática `Tab_Metricas`** | Página 3 (tarjetas) | Pegar `metricas_regresion.csv` (Metrica, Valor) | R², MAE, tamaño de las muestras y fecha de inicio de la prueba |
| **Imagen de respaldo** | Página 3 | Insertar `regresion_devengado.png` como imagen | Muestra el gráfico del modelo aunque el visual no se dibuje |
| **Visual de Python** | Página 4 · "Modelo (Python)" | Script de la sección 5.2.2 | Versión interactiva: responde a las segmentaciones |
| **Pronóstico ETS + `MAPE Backtest ETS`** | Página 3 · "Tendencia" | Sección 5.1 (100 % nativo) | P2 y P6 |

**Procedimiento (una sola vez, en la PC del equipo):**
1. Crear un visual de tabla con todas las columnas de `Reg_Entrenamiento`, luego *… → Exportar datos → .csv* y guardarlo como `reg_entrenamiento.csv` (unas 5 000 filas, dentro del límite de exportación).
2. En esa misma carpeta, ejecutar `python regresion_devengado.py`. Se generan `coeficientes_regresion.csv`, `metricas_regresion.csv` y `regresion_devengado.png`.
3. Pegar los dos CSV con **Introducir datos**. No hay que importarlos como archivo: así quedan dentro del `.pbix` y no dependen de una ruta de la computadora.
4. Antes de entregar, abrir el `.pbix` en una computadora **sin Python**. Comprobar que las páginas 1 a 3 se ven completas y que solo la página 4 muestra el aviso del visual.

### 5.4 Trazabilidad con la rúbrica vigesimal

| Criterio (pts) | Evidencia en esta especificación | Qué capturar para el informe |
|---|---|---|
| 1 · Requerimientos y KPI (2) | §1: usuarios, 6 preguntas, 8 KPI con fórmula, unidad, frecuencia, meta y fuente, ordenados por perspectiva BSC | Tabla 1.3 |
| 2 · ETL y calidad (3) | §2: 3 fuentes, Fase 0 de introspección, consolidación por carpeta, unpivot, filtro territorial, corte, verificación de PII, cuadro de calidad conciliado | `f0_MatrizColumnas`, Editor de Power Query (pasos aplicados), `qa_Calidad_Resumen`, `qa_PII` |
| 3 · Modelo dimensional (3) | §3: constelación con calendario marcado, relaciones 1:\* justificadas, solución semiaditiva, diccionario | Vista de modelo + tabla 3.5 |
| 4 · DAX (3) | §4: 13 medidas comentadas (5 de inteligencia de tiempo) + 2 auxiliares | Tabla resumen 4.4 + código |
| 5 · Dashboard (4) | §5.1 y §5.3: pronóstico, influenciadores clave, árbol, jerarquías Año→Trimestre→Mes y Departamento→Provincia→Distrito, formato condicional en el % de avance | Capturas de las páginas 1 a 4 |
| 6 · Análisis (3) | §5.2: regresión sin fuga de información, validación temporal, MAPE del ETS, limitaciones declaradas | Interpretación de los coeficientes + 3 recomendaciones vinculadas a K1, K7 y K8 |
| 7 · Sustentación (2) | §3.2 (guion del modelo) y §5.2.2 (cómo leer el gráfico) | Cada integrante debe poder explicar `fnStgMef`, `PIM Vigente` y el script |
