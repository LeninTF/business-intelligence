// =====================================================================================================
// TF Inteligencia de Negocios · Región Ica 2021–2026 · ETL de Power Query (Iteración 2, Fases 1–3 de la §2)
//
// Fuente única del código M. scripts/fase1/generar_tmdl.py lo convierte en el modelo semántico
// (project/TF_BI.SemanticModel/definition/expressions.tmdl y tables/*.tmdl).
// Reglas del generador:
//   · "// @grupo X" fija el grupo de consultas de los bloques siguientes.
//   · Los comentarios pegados a un bloque "shared" viajan con él.
//   · Se cargan al modelo SOLO las consultas brz_* y qa_*; su lista "Tipos" define las columnas del TMDL.
// Nombres de columna: verificados en la Fase 0 (fase0/esquema_por_archivo.csv). Cambios: fase1/CAMBIOS_ESPECIFICACION.md
// =====================================================================================================
section TF_BI_ETL;

// @grupo 00_Parametros

// Raíz del repositorio en ESTA computadora. Cámbiala al abrir el proyecto en otra PC.
shared pRutaProyecto = "C:\ProyectosGit\business-intelligence" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true];

// "Ica" = lee datos_ica\ (pre-extracción, rápido). "Nacional" = lee datos\ (CSV completos del MEF, muy lento). El código M es el mismo.
shared pOrigenDatos = "Ica" meta [IsParameterQuery = true, List = {"Ica", "Nacional"}, DefaultValue = "Ica", Type = "Text", IsParameterQueryRequired = true];

// pRutaDatos — carpeta base de los CSV según pOrigenDatos (termina en "\")
shared pRutaDatos =
    let
        // Se asegura la barra final para poder concatenar subcarpetas
        Raiz    = if Text.EndsWith(pRutaProyecto, "\") then pRutaProyecto else pRutaProyecto & "\",
        // Ica: pre-extracción hecha por scripts\fase1\extraer_ica.py; Nacional: descarga original del MEF
        Carpeta = if pOrigenDatos = "Ica" then "datos_ica\"
                  else if pOrigenDatos = "Nacional" then "datos\"
                  else error Error.Record("Parámetro inválido", "pOrigenDatos debe ser ""Ica"" o ""Nacional""", pOrigenDatos)
    in
        Raiz & Carpeta;

// pRutaGasto — carpeta de F1 (Gasto devengado)
shared pRutaGasto = pRutaDatos & "F1_Gasto\";

// pRutaIngreso — carpeta de F2 (Ingreso recaudado)
shared pRutaIngreso = pRutaDatos & "F2_Ingreso\";

// pRutaProyectos — carpeta de F3 (Seguimiento de proyectos de inversión)
shared pRutaProyectos = pRutaDatos & "F3_Proyectos\";

// Primer año de la ventana de análisis
shared pAnioInicio = 2021 meta [IsParameterQuery = true, Type = "Number", IsParameterQueryRequired = true];

// Último año de la ventana de análisis
shared pAnioFin = 2026 meta [IsParameterQuery = true, Type = "Number", IsParameterQueryRequired = true];

// Código INEI del departamento de Ica (DEPARTAMENTO_EJECUTORA)
shared pCodigoDepartamento = "11" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true];

// Codificación de los CSV: 65001 = UTF-8 (Fase 0: los 18 archivos son UTF-8 sin BOM)
shared pCodificacion = 65001 meta [IsParameterQuery = true, Type = "Number", IsParameterQueryRequired = true];

// Delimitador de los CSV (Fase 0: coma, comillas dobles, encabezado en la fila 1)
shared pDelimitador = "," meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true];

// Filas de muestra para la introspección de esquema (f0_Esquema)
shared pFilasMuestra = 2000 meta [IsParameterQuery = true, Type = "Number", IsParameterQueryRequired = true];

// Último mes cerrado común a F1 y F2 (decisión D2 de la Fase 0). Formato AAAA-MM; vacío = automático.
shared pCorteManual = "2026-09" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = false];

// Prefijo de todas las columnas de monto del MEF
shared pPrefijoMontos = "MONTO_" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true];

// Valor de TIPO_ACT_PROY que identifica proyectos en F1 (Fase 0: texto "PROYECTO", no "2")
shared pValorTipoProyecto = "PROYECTO" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true];

// pNivelesGobierno — letras iniciales de NIVEL_GOBIERNO que se conservan (R = Gobierno Regional, M = Gobiernos Locales; E = Nacional queda fuera)
shared pNivelesGobierno = {"R", "M"};

// pAniosUsarDiario — años en los que se usaría la variante "-Diario" (Fase 0: no hay archivos Diario)
shared pAniosUsarDiario = {};

// pAliasColumnas — { nombre_alternativo, nombre_estándar }. F2 llama ANO_DOC a lo que F1 y F3 llaman ANO_EJE.
shared pAliasColumnas = {
    {"ANO_DOC", "ANO_EJE"}
};

// pMapaGasto — F1. Izquierda = nombre CANÓNICO (lo usa el resto del código); derecha = nombre FÍSICO verificado en la Fase 0
shared pMapaGasto = [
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
    Mes            = null,               // no existe columna de mes: los meses vienen en 12 columnas
    PrefijoMensual = "MONTO_DEVENGADO",  // detecta MONTO_DEVENGADO_ENERO … _DICIEMBRE (12); _ANUAL queda fuera
    Monto          = null,               // solo se usa cuando Mes <> null
    PIA            = "MONTO_PIA",
    PIM            = "MONTO_PIM",
    NombreMetrica  = "Devengado"
];

// pMapaIngreso — F2 (recaudado en 12 columnas mensuales). PIA y PIM en null por decisión D3.
shared pMapaIngreso = [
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
    PrefijoMensual = "MONTO_RECAUDADO",  // detecta MONTO_RECAUDADO_ENERO … _DICIEMBRE (12); _ANUAL queda fuera
    Monto          = null,
    PIA            = null,               // D3: F2 sí trae MONTO_PIA/MONTO_PIM, pero el modelo no usa el marco de ingresos
    PIM            = null,
    NombreMetrica  = "Recaudado"
];

// pMapaPI — F3. Cada archivo trae la historia del proyecto (una fila por ANO_EJE y por fuente/rubro).
shared pMapaPI = [
    CUI               = "PRODUCTO_PROYECTO",
    SEC_EJEC          = "SEC_EJEC",
    NOMBRE_INVERSION  = "PRODUCTO_PROYECTO_NOMBRE",
    COSTO_ACTUALIZADO = "COSTO_ACTUAL",             // se repite en cada fila del mismo CUI: en DAX usar MAX, nunca SUM
    PIM               = "MONTO_PIM",
    DEVENGADO_ANIO    = "MONTO_DEVENGADO_ANO_EJE",
    EJECUCION_TOTAL   = "MONTO_EJECUCION_TOTAL",    // D4: = HACE_2_ANOS + ANO_ANTERIOR + DEVENGADO_ANO_EJE (100 % de filas)
    DEPTO             = "DEPARTAMENTO_EJECUTORA"    // filtra Ica antes de cargar
];

// @grupo 01_Funciones

// fnNormalizarNombre — encabezado en MAYÚSCULAS, sin tildes, Ñ→N, separadores → "_" y sin BOM
shared fnNormalizarNombre =
    (nombre as text) as text =>
    let
        // Quita el BOM (como carácter o como texto mal decodificado)
        SinBOM    = Text.Replace(Text.Replace(nombre, Character.FromNumber(65279), ""), "ï»¿", ""),
        Mayus     = Text.Upper(Text.Trim(SinBOM)),
        // Tildes y separadores a una forma única
        Pares     = {{"Á","A"},{"É","E"},{"Í","I"},{"Ó","O"},{"Ú","U"},{"Ü","U"},{"Ñ","N"},
                     {" ","_"},{"-","_"},{".","_"},{"/","_"}},
        SinTildes = List.Accumulate(Pares, Mayus, (s, p) => Text.Replace(s, p{0}, p{1})),
        // Colapsa "__" repetidos
        SinDobles = List.Accumulate({1..3}, SinTildes, (s, _) => Text.Replace(s, "__", "_"))
    in
        SinDobles;

// fnLeerCsv — lee un CSV del MEF como texto, promueve encabezados, normaliza nombres y aplica los alias
shared fnLeerCsv =
    (contenido as binary) as table =>
    let
        // Sin detección de tipos: todo llega como texto y se tipa al final de cada consulta
        Crudo       = Csv.Document(contenido, [Delimiter = pDelimitador, Encoding = pCodificacion, QuoteStyle = QuoteStyle.Csv]),
        Encabezados = Table.PromoteHeaders(Crudo, [PromoteAllScalars = true]),
        Normalizado = Table.TransformColumnNames(Encabezados, fnNormalizarNombre),
        Columnas    = Table.ColumnNames(Normalizado),
        // Solo se renombra el alias si el nombre estándar no existe ya (p. ej. ANO_DOC → ANO_EJE en F2)
        AliasValido = List.Select(pAliasColumnas, each List.Contains(Columnas, _{0}) and not List.Contains(Columnas, _{1})),
        Estandar    = Table.RenameColumns(Normalizado, AliasValido)
    in
        Estandar;

// fnSeleccionarArchivos — exactamente UN CSV por año de la ventana; prioriza "-Mensual" (o "-Diario" en pAniosUsarDiario)
shared fnSeleccionarArchivos =
    (carpeta as text, patron as text, anioIni as number, anioFin as number, aniosDiario as list) as table =>
    let
        Exclusiones  = {"Diccionario", "Trimestral"},
        Todos        = Folder.Files(carpeta),
        // Solo CSV del dataset (por patrón en el nombre), sin diccionarios ni trimestrales
        SoloCsv      = Table.SelectRows(Todos, each Text.Lower([Extension]) = ".csv"
                           and Text.Contains([Name], patron, Comparer.OrdinalIgnoreCase)
                           and not List.AnyTrue(List.Transform(Exclusiones, (x) => Text.Contains([Name], x, Comparer.OrdinalIgnoreCase)))),
        // El año sale de los 4 primeros caracteres del nombre (p. ej. 2024-Gasto-Devengado.csv)
        ConAnio      = Table.AddColumn(SoloCsv, "Anio", each try Number.From(Text.Start([Name], 4)) otherwise null, type nullable number),
        EnVentana    = Table.SelectRows(ConAnio, each [Anio] <> null and [Anio] >= anioIni and [Anio] <= anioFin),
        // Sin sufijo (2021–2024) o "-Mensual" (2025–2026) cuentan como Mensual
        ConVariante  = Table.AddColumn(EnVentana, "Variante", each
                           if Text.Contains([Name], "-Diario", Comparer.OrdinalIgnoreCase) then "Diario" else "Mensual", type text),
        ConPrioridad = Table.AddColumn(ConVariante, "Prioridad", each
                           if [Variante] = (if List.Contains(aniosDiario, [Anio]) then "Diario" else "Mensual") then 1 else 2, Int64.Type),
        // Un archivo por año: el de mayor prioridad
        Elegidos     = Table.Group(ConPrioridad, {"Anio"},
                           {{"Archivo", each Table.First(Table.Sort(_, {{"Prioridad", Order.Ascending}})), type record}}),
        Expandido    = Table.FromRecords(Elegidos[Archivo]),
        // Si falta un año, se detiene con un error claro (no se cargan datos incompletos)
        Faltantes    = List.Difference({anioIni..anioFin}, Expandido[Anio]),
        Resultado    = if List.IsEmpty(Faltantes)
                       then Table.Sort(Expandido, {{"Anio", Order.Ascending}})
                       else error Error.Record("Archivos faltantes", "Faltan CSV en " & carpeta & " (ver años en Detail)", Faltantes)
    in
        Resultado;

// fnTipoInferido — tipo sugerido a partir de una muestra (los CSV llegan sin tipos)
shared fnTipoInferido =
    (valores as list) as text =>
    let
        Texto   = List.Transform(List.RemoveNulls(valores), each Text.Trim(Text.From(_))),
        NoVacio = List.Select(Texto, each _ <> ""),
        EsNum   = List.AllTrue(List.Transform(NoVacio, each (try Number.From(_, "en-US") otherwise null) <> null)),
        // Un código con cero inicial (p. ej. "03") debe quedar como texto
        CeroIzq = List.AnyTrue(List.Transform(NoVacio, each Text.Length(_) > 1 and Text.StartsWith(_, "0") and not Text.StartsWith(_, "0."))),
        EsFecha = List.AllTrue(List.Transform(NoVacio, each (try Date.From(_, "es-PE") otherwise null) <> null))
    in
        if List.IsEmpty(NoVacio) then "vacía en la muestra"
        else if EsNum and CeroIzq then "texto (código con ceros a la izquierda)"
        else if EsNum then "número decimal"
        else if EsFecha then "fecha"
        else "texto";

// fnMesDesdeNombre — 1..12 si la columna es mensual (p. ej. MONTO_DEVENGADO_ENERO o MONTO_RECAUDADO_01); si no, null
shared fnMesDesdeNombre =
    (nombreColumna as text, prefijo as nullable text) as nullable number =>
    let
        n          = Text.Upper(nombreColumna),
        // El MEF escribe SEPTIEMBRE; se acepta también SETIEMBRE
        Tokens     = {{"ENERO",1},{"FEBRERO",2},{"MARZO",3},{"ABRIL",4},{"MAYO",5},{"JUNIO",6},{"JULIO",7},
                      {"AGOSTO",8},{"SETIEMBRE",9},{"SEPTIEMBRE",9},{"OCTUBRE",10},{"NOVIEMBRE",11},{"DICIEMBRE",12}},
        PorNombre  = List.First(List.Select(Tokens, (t) => Text.Contains(n, t{0})), null),
        PorNumero  = try Number.From(Text.End(n, 2)) otherwise null,
        Separador  = Text.Length(n) > 3 and List.Contains({"_", "M"}, Text.At(n, Text.Length(n) - 3))
    in
        // _ANUAL no contiene mes ni termina en número: devuelve null y queda fuera del unpivot
        if prefijo = null or not Text.StartsWith(n, Text.Upper(prefijo)) then null
        else if PorNombre <> null then PorNombre{1}
        else if Separador and PorNumero <> null and PorNumero >= 1 and PorNumero <= 12 then PorNumero
        else null;

// fnANumero — texto a número con punto decimal (en-US); vacío o no numérico → null
shared fnANumero =
    (valor as any) as nullable number =>
        if valor = null then null
        else if Value.Is(valor, type number) then valor
        else let t = Text.Trim(Text.From(valor)) in
             if t = "" then null else try Number.From(t, "en-US") otherwise null;

// fnUltimoNoCero — valor vigente de una medida semiaditiva: el último mes con valor distinto de cero
shared fnUltimoNoCero =
    (t as table, colValor as text, colMes as nullable text) as number =>
    let
        // Con meses en columnas (colMes = null, patrón P0) se toma el primer valor no cero de la línea
        Valores = if colMes = null then Table.Column(t, colValor)
                  else Table.Column(Table.Sort(t, {{colMes, Order.Descending}}), colValor),
        NoCero  = List.Select(Valores, each _ <> null and _ <> 0)
    in
        if List.IsEmpty(NoCero) then 0 else List.First(NoCero);

// fnEsIca — ¿la unidad ejecutora está en Ica? Acepta código ("11", "110101") o nombre ("ICA")
shared fnEsIca =
    (codigo as any, nombre as any) as logical =>
    let
        c         = Text.Upper(Text.Trim(Text.From(codigo ?? ""))),
        n         = Text.Upper(Text.Trim(Text.From(nombre ?? ""))),
        Digitos   = Text.Select(c, {"0".."9"}),
        // Los 2 primeros dígitos son el departamento
        PorCodigo = Digitos <> "" and Text.PadStart(Text.Start(Digitos, 2), 2, "0") = pCodigoDepartamento,
        PorNombre = c = "ICA" or n = "ICA"
    in
        PorCodigo or PorNombre;

// fnUbigeo — ubigeo de 6 dígitos (departamento + provincia + distrito)
shared fnUbigeo =
    (dep as any, prov as any, dist as any) as text =>
    let
        // Cada parte a 2 dígitos ("1" → "01"); las partes vacías se omiten
        Dos = (v as any) as nullable text =>
            let t = Text.Select(Text.From(v ?? ""), {"0".."9"})
            in if t = "" then null else Text.End(Text.PadStart(t, 2, "0"), 2)
    in
        Text.Combine(List.RemoveNulls({Dos(dep), Dos(prov), Dos(dist)}), "");

// fnCorte — último mes cerrado: el manual (pCorteManual) si existe; si no, el menor entre el último mes con datos y el mes anterior a hoy
shared fnCorte =
    (ultimoMesDatos as date) as date =>
    let
        MesCerrado = Date.StartOfMonth(Date.AddMonths(Date.From(DateTime.LocalNow()), -1)),
        Automatico = List.Min({Date.StartOfMonth(ultimoMesDatos), MesCerrado}),
        Manual     = Text.Trim(pCorteManual ?? "")
    in
        if Manual = "" then Automatico
        else #date(Number.From(Text.Start(Manual, 4)), Number.From(Text.End(Manual, 2)), 1);

// fnRenombrarSeguro — renombra ignorando pares idénticos (evita errores del tipo "X → X")
shared fnRenombrarSeguro =
    (t as table, pares as list) as table =>
        Table.RenameColumns(t, List.Select(pares, each _{0} <> _{1}));

// fnConteosOrigen — (nuevo) con pOrigenDatos = "Ica" el archivo ya viene filtrado: toma del manifiesto de la extracción
// las filas del CSV NACIONAL, para que el cuadro de calidad siga mostrando los registros iniciales reales.
shared fnConteosOrigen =
    (conteos as record, nombreArchivo as text) as record =>
    let
        EsIca      = pOrigenDatos = "Ica",
        // datos_ica\manifiesto.csv lo escribe scripts\fase1\extraer_ica.py
        Manifiesto = if not EsIca then null else
                     Table.PromoteHeaders(Csv.Document(File.Contents(pRutaDatos & "manifiesto.csv"),
                         [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]), [PromoteAllScalars = true]),
        Filas      = if not EsIca then null else Table.SelectRows(Manifiesto, each [archivo] = nombreArchivo),
        Fila       = if not EsIca then null
                     else if Table.RowCount(Filas) = 1 then Filas{0}
                     else error Error.Record("Manifiesto", "El archivo " & nombreArchivo & " no figura en datos_ica\manifiesto.csv. Vuelva a correr scripts\fase1\run.ps1", nombreArchivo),
        Origen     = if not EsIca then null else Number.From(Fila[filas_origen]),
        UeIca      = if not EsIca then null else Number.From(Fila[filas_ue_ica]),
        Extraidas  = if not EsIca then null else Number.From(Fila[filas_extraidas]),
        // Control: lo leído por Power Query debe ser exactamente lo que el script dice que extrajo
        Control    = if not EsIca then true
                     else if conteos[Inicial] = Extraidas then true
                     else error Error.Record("Extracción desactualizada", nombreArchivo & ": Power Query leyó " & Text.From(conteos[Inicial])
                         & " filas y el manifiesto dice " & Text.From(Extraidas) & ". Vuelva a correr scripts\fase1\run.ps1", nombreArchivo)
    in
        if not EsIca then conteos
        else if Control then conteos & [
            InicialArchivo = conteos[Inicial],
            Inicial        = Origen,
            // Los filtros de Power Query ya no eliminan nada en el archivo de Ica; se suma por si acaso
            FueraDeIca     = Origen - UeIca + conteos[FueraDeIca],
            NivelExcluido  = UeIca - Extraidas + Record.FieldOrDefault(conteos, "NivelExcluido", 0)]
        else conteos;

// fnStgMef — transforma UN CSV anual del MEF (F1 o F2) y devuelve [Datos = tabla, Conteos = registro]
shared fnStgMef =
    (contenido as binary, anio as number, nombreArchivo as text, mapa as record) as record =>
    let
        // ---------- 1. Lectura, normalización y nombres canónicos ----------
        Crudo        = fnLeerCsv(contenido),
        nInicial     = Table.RowCount(Crudo),
        // Pares {físico, canónico}; MissingField.Error detiene la carga si falta una columna mapeada
        Pares        = List.Select(List.Zip({Record.FieldValues(mapa[Claves]), Record.FieldNames(mapa[Claves])}),
                           each _{0} <> null and _{0} <> _{1}),
        Canonico     = Table.RenameColumns(Crudo, Pares, MissingField.Error),
        ColsClave    = List.Select(Record.FieldNames(mapa[Claves]), (c) => Record.Field(mapa[Claves], c) <> null),
        // ---------- 2. Filtro territorial: UE en Ica (D1) + niveles R/M ----------
        // Se guarda en memoria lo de Ica para no volver a leer el CSV en los pasos siguientes
        EnIca        = Table.Buffer(Table.SelectRows(Canonico, each fnEsIca([DEPTO_UE], [DEPTO_UE_NOMBRE]?))),
        nIca         = Table.RowCount(EnIca),
        EnNivel      = Table.SelectRows(EnIca, each List.Contains(pNivelesGobierno,
                           Text.Start(Text.Upper(Text.Trim(Text.From([NIVEL_GOBIERNO] ?? ""))), 1))),
        nNivel       = Table.RowCount(EnNivel),
        // Duplicados exactos (todas las columnas iguales); Fase 0: no hay, se deja como control
        SinDup       = Table.Distinct(EnNivel),
        nDup         = nNivel - Table.RowCount(SinDup),
        // Llaves como texto sin espacios sobrantes (conserva ceros a la izquierda)
        Limpio       = Table.TransformColumns(SinDup,
                           List.Transform(ColsClave, (c) => {c, (v) => Text.Trim(Text.From(v ?? "")), type text})),
        // ---------- 3. Estructura temporal: meses en filas o en columnas ----------
        MesesEnFilas = mapa[Mes] <> null,
        // F1 y F2 traen 12 columnas mensuales: se detectan por PrefijoMensual (el _ANUAL queda fuera)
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
                // Línea presupuestal = todas las columnas que no son montos (clasificadores completos)
                ColsDetalle = List.Difference(Table.ColumnNames(Validado), ColsMonto & List.RemoveNulls({mapa[Mes]})),
                Tipado      = Table.TransformColumns(Validado,
                                  {{mapa[PIA], fnANumero, type nullable number}, {mapa[PIM], fnANumero, type nullable number}}
                                  & (if MesesEnFilas then {{mapa[Mes], fnANumero, type nullable number}} else {})),
                // Patrón P0 (Fase 0): PIM una vez por línea; fnUltimoNoCero toma el valor no cero
                PorLinea    = Table.Group(Tipado, ColsDetalle, {
                                  {"PIA_Anual", each fnUltimoNoCero(_, mapa[PIA], mapa[Mes]), type number},
                                  {"PIM_Anual", each fnUltimoNoCero(_, mapa[PIM], mapa[Mes]), type number}}),
                // Entre líneas el PIM sí es aditivo: se suma al grano de las claves del modelo
                PorClave    = Table.Group(PorLinea, ColsClave, {
                                  {"PIA_Anual", each List.Sum([PIA_Anual]), type number},
                                  {"PIM_Anual", each List.Sum([PIM_Anual]), type number}}),
                ConFecha    = Table.AddColumn(PorClave, "Fecha", each #date(anio, 12, 1), type date),
                ConTipo     = Table.AddColumn(ConFecha, "TipoRegistro", each "Marco anual", type text)
            in
                Table.SelectRows(ConTipo, each [PIA_Anual] <> 0 or [PIM_Anual] <> 0),
        // ---------- 5. Ejecución mensual (aditiva) con unpivot de las 12 columnas ----------
        EjecLarga    = if MesesEnFilas then
                           fnRenombrarSeguro(Table.SelectColumns(Validado, ColsClave & {mapa[Mes], mapa[Monto]}),
                                             {{mapa[Mes], "MES"}, {mapa[Monto], "MONTO"}})
                       else
                           let
                               Sel    = Table.SelectColumns(Validado, ColsClave & ColsMes),
                               // Cada columna mensual se vuelve una fila (COLUMNA_MES, MONTO)
                               Unp    = Table.UnpivotOtherColumns(Sel, ColsClave, "COLUMNA_MES", "MONTO"),
                               ConMes = Table.AddColumn(Unp, "MES", each fnMesDesdeNombre([COLUMNA_MES], mapa[PrefijoMensual]))
                           in
                               Table.RemoveColumns(ConMes, {"COLUMNA_MES"}),
        EjecTipada   = Table.TransformColumns(EjecLarga, {{"MES", fnANumero, type nullable number}, {"MONTO", fnANumero, type nullable number}}),
        nFilasMes    = Table.RowCount(EjecTipada),
        // Montos 0 o nulos no aportan al hecho; los negativos (devoluciones) se conservan
        EjecValida   = Table.SelectRows(EjecTipada, each [MES] <> null and [MES] >= 1 and [MES] <= 12 and [MONTO] <> null and [MONTO] <> 0),
        nCeros       = nFilasMes - Table.RowCount(EjecValida),
        // Grano del hecho: claves × mes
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
        [Datos = Datos, Conteos = Conteos];

// fnEscaneoPII — busca en los VALORES patrones de correo (@) y de DNI (8 dígitos exactos)
shared fnEscaneoPII =
    (t as table) as table =>
    let
        Filas = List.Transform(Table.ColumnNames(t), (c) =>
            let v = List.Transform(List.RemoveNulls(Table.Column(t, c)), each Text.Trim(Text.From(_)))
            in [Columna          = c,
                ValoresConArroba = List.Count(List.Select(v, each Text.Contains(_, "@"))),
                ValoresTipoDNI   = List.Count(List.Select(v, each Text.Length(_) = 8 and Text.Select(_, {"0".."9"}) = _))]),
        Tabla = Table.FromRecords(Filas, type table [Columna = text, ValoresConArroba = Int64.Type, ValoresTipoDNI = Int64.Type])
    in
        // Solo las columnas con algún hallazgo
        Table.SelectRows(Tabla, each [ValoresConArroba] > 0 or [ValoresTipoDNI] > 0);

// fnFilasCalidad — conciliación paso a paso por archivo (formato largo); los conteos salen de fnStgMef
shared fnFilasCalidad =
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
                // Meses posteriores al corte que brz_* elimina
                Abiertos = Table.RowCount(Table.SelectRows(d, each [TipoRegistro] = "Ejecución" and [Fecha] > Corte)),
                Marco    = if r[Anio] > Date.Year(Corte) then 0 else c[FilasMarcoAnual],
                Final    = c[FilasAgregadas] - Abiertos + Marco
            in
                // La suma de los pasos 1 a 10 es igual al paso 11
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
            {"Orden", Int64.Type}, {"Paso", type text}, {"Motivo", type text}, {"Registros", Int64.Type}});

// fnEsquemaArchivo — esquema de una muestra del CSV (lo usa f0_Esquema, del que depende qa_PII)
shared fnEsquemaArchivo =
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
        ConTotal;

// @grupo 02_Procesamiento

// prc_Gasto (sin carga) — F1: un CSV por año, filtrado a Ica y con meses en filas
shared prc_Gasto =
    let
        Archivos  = fnSeleccionarArchivos(pRutaGasto, "Gasto-Devengado", pAnioInicio, pAnioFin, pAniosUsarDiario),
        // Cada archivo produce [Datos, Conteos]; los conteos se completan con el manifiesto si se lee datos_ica
        Procesado = Table.AddColumn(Archivos, "Resultado", each
                        let
                            Nombre = [Name],
                            R      = fnStgMef([Content], [Anio], Nombre, pMapaGasto)
                        in
                            [Datos = R[Datos], Conteos = fnConteosOrigen(R[Conteos], Nombre)], type record)
    in
        Table.SelectColumns(Procesado, {"Name", "Anio", "Variante", "Resultado"});

// prc_Ingreso (sin carga) — F2: mismo proceso que el gasto, sin marco anual (PIA/PIM en null)
shared prc_Ingreso =
    let
        Archivos  = fnSeleccionarArchivos(pRutaIngreso, "Ingreso-Recaudado", pAnioInicio, pAnioFin, pAniosUsarDiario),
        Procesado = Table.AddColumn(Archivos, "Resultado", each
                        let
                            Nombre = [Name],
                            R      = fnStgMef([Content], [Anio], Nombre, pMapaIngreso)
                        in
                            [Datos = R[Datos], Conteos = fnConteosOrigen(R[Conteos], Nombre)], type record)
    in
        Table.SelectColumns(Procesado, {"Name", "Anio", "Variante", "Resultado"});

// prc_Proyectos (sin carga) — F3: cada archivo trae la historia de los proyectos; se filtra por UE en Ica
shared prc_Proyectos =
    let
        m        = pMapaPI,
        Archivos = fnSeleccionarArchivos(pRutaProyectos, "Seguimiento-PI", pAnioInicio, pAnioFin, {}),
        Leidos   = Table.AddColumn(Archivos, "Resultado", each
            let
                AnioArchivo = [Anio],
                Nombre      = [Name],
                Crudo   = fnLeerCsv([Content]),
                // Renombra físico → canónico (COSTO_ACTUAL → COSTO_ACTUALIZADO, etc.)
                Pares   = List.Select(List.Zip({Record.FieldValues(m), Record.FieldNames(m)}), each _{0} <> null and _{0} <> _{1}),
                Ren     = Table.RenameColumns(Crudo, Pares, MissingField.Error),
                // Filtro territorial por departamento de la UE (la especificación no filtra nivel en F3)
                EnIca   = if m[DEPTO] = null then Ren else Table.SelectRows(Ren, each fnEsIca([DEPTO], null)),
                // Solo las columnas mapeadas (lista blanca: privacidad por diseño)
                Sel     = Table.SelectColumns(EnIca, List.Select(Record.FieldNames(m), (c) => Record.Field(m, c) <> null and c <> "DEPTO")),
                ConAnio = Table.AddColumn(Sel, "Anio", each AnioArchivo, Int64.Type),
                Conteos = [Inicial = Table.RowCount(Crudo), FueraDeIca = Table.RowCount(Crudo) - Table.RowCount(EnIca)]
            in
                [Datos = ConAnio, Conteos = fnConteosOrigen(Conteos, Nombre)])
    in
        Table.SelectColumns(Leidos, {"Name", "Anio", "Resultado"});

// @grupo 03_Bronce

// brz_Gasto_Ica (CARGA: sí · oculta) — consolida los 6 años, corta al último mes cerrado y arma las llaves del modelo
shared brz_Gasto_Ica =
    let
        Datos     = Table.Combine(List.Transform(prc_Gasto[Resultado], each [Datos])),
        UltimoMes = List.Max(Table.SelectRows(Datos, each [TipoRegistro] = "Ejecución")[Fecha]),
        // pCorteManual = "2026-09" → 2026-09-01
        Corte     = fnCorte(UltimoMes),
        // Se eliminan los meses abiertos posteriores al corte (el marco anual se conserva)
        Truncado  = Table.SelectRows(Datos, each [Anio] <= Date.Year(Corte)
                        and ([TipoRegistro] = "Marco anual" or [Fecha] <= Corte)),
        // El marco anual del año en curso se fecha en el mes de corte (los años cerrados quedan en diciembre)
        Redatado  = Table.ReplaceValue(Truncado, each [Fecha],
                        each if [TipoRegistro] = "Marco anual" and [Anio] = Date.Year(Corte) then Corte else [Fecha],
                        Replacer.ReplaceValue, {"Fecha"}),
        // Llaves para las dimensiones de la Iteración 3
        ConUbigeo = Table.AddColumn(Redatado, "UBIGEO", each fnUbigeo([DEPTO_UE], [PROV_UE]?, [DIST_UE]?), type text),
        ConClasif = Table.AddColumn(ConUbigeo, "ClasifFuncKey", each
                        Text.Combine(List.RemoveNulls({[FUNCION], [DIVISION_FUNCIONAL]?, [GRUPO_FUNCIONAL]?}), "|"), type text),
        ConFuente = Table.AddColumn(ConClasif, "FuenteRubroKey", each Text.Combine(List.RemoveNulls({[FUENTE], [RUBRO]?}), "|"), type text),
        // CUI de 7 dígitos solo para proyectos (TIPO_ACT_PROY = "PROYECTO"); las actividades van a "SIN_CUI"
        ConCUI    = Table.AddColumn(ConFuente, "CUI_KEY", each
                        if [TIPO_ACT_PROY] = pValorTipoProyecto and [CUI] <> "" then Text.PadStart([CUI], 7, "0") else "SIN_CUI", type text),
        // Esquema final: nombre y tipo de cada columna que se carga (el TMDL declara exactamente estas)
        Tipos = {
            {"Fecha", type date}, {"Anio", Int64.Type}, {"TipoRegistro", type text},
            {"Devengado", type number}, {"PIA_Anual", type number}, {"PIM_Anual", type number},
            {"SEC_EJEC", type text}, {"EJECUTORA_NOMBRE", type text}, {"PLIEGO_NOMBRE", type text}, {"SECTOR_NOMBRE", type text},
            {"NIVEL_GOBIERNO", type text}, {"NIVEL_GOBIERNO_NOMBRE", type text},
            {"DEPTO_UE", type text}, {"DEPTO_UE_NOMBRE", type text}, {"PROV_UE", type text}, {"PROV_UE_NOMBRE", type text},
            {"DIST_UE", type text}, {"DIST_UE_NOMBRE", type text}, {"UBIGEO", type text},
            {"FUNCION", type text}, {"FUNCION_NOMBRE", type text}, {"DIVISION_FUNCIONAL", type text}, {"DIVISION_FUNCIONAL_NOMBRE", type text},
            {"GRUPO_FUNCIONAL", type text}, {"GRUPO_FUNCIONAL_NOMBRE", type text}, {"ClasifFuncKey", type text},
            {"FUENTE", type text}, {"FUENTE_NOMBRE", type text}, {"RUBRO", type text}, {"RUBRO_NOMBRE", type text}, {"FuenteRubroKey", type text},
            {"TIPO_ACT_PROY", type text}, {"CUI", type text}, {"CUI_NOMBRE", type text}, {"CUI_KEY", type text}
        },
        Sel       = Table.SelectColumns(ConCUI, List.Transform(Tipos, each _{0})),
        Tipado    = Table.TransformColumnTypes(Sel, Tipos)
    in
        Tipado;

// brz_Ingreso_Ica (CARGA: sí · oculta) — mismo corte; el recaudado puede ser negativo (devoluciones) y se conserva
shared brz_Ingreso_Ica =
    let
        Datos     = Table.Combine(List.Transform(prc_Ingreso[Resultado], each [Datos])),
        Corte     = fnCorte(List.Max(Datos[Fecha])),
        // F2 llega hasta un octubre 2026 incompleto: se corta en pCorteManual
        Truncado  = Table.SelectRows(Datos, each [Fecha] <= Corte),
        ConUbigeo = Table.AddColumn(Truncado, "UBIGEO", each fnUbigeo([DEPTO_UE], [PROV_UE]?, [DIST_UE]?), type text),
        ConFuente = Table.AddColumn(ConUbigeo, "FuenteRubroKey", each Text.Combine(List.RemoveNulls({[FUENTE], [RUBRO]?}), "|"), type text),
        // Esquema final: nombre y tipo de cada columna que se carga
        Tipos = {
            {"Fecha", type date}, {"Anio", Int64.Type}, {"TipoRegistro", type text}, {"Recaudado", type number},
            {"SEC_EJEC", type text}, {"EJECUTORA_NOMBRE", type text}, {"NIVEL_GOBIERNO", type text},
            {"DEPTO_UE", type text}, {"DEPTO_UE_NOMBRE", type text}, {"PROV_UE", type text}, {"PROV_UE_NOMBRE", type text},
            {"DIST_UE", type text}, {"DIST_UE_NOMBRE", type text}, {"UBIGEO", type text},
            {"FUENTE", type text}, {"FUENTE_NOMBRE", type text}, {"RUBRO", type text}, {"RUBRO_NOMBRE", type text}, {"FuenteRubroKey", type text}
        },
        Sel       = Table.SelectColumns(ConFuente, List.Transform(Tipos, each _{0})),
        Tipado    = Table.TransformColumnTypes(Sel, Tipos)
    in
        Tipado;

// brz_Proyectos_PI (CARGA: sí · oculta) — F3 de las UE de Ica; el filtro fino por UE del gasto se aplica en DAX (Dim_Proyecto)
shared brz_Proyectos_PI =
    let
        Datos  = Table.Combine(List.Transform(prc_Proyectos[Resultado], each [Datos])),
        // CUI de 7 dígitos y SEC_EJEC sin espacios, para cruzar con brz_Gasto_Ica
        Llaves = Table.TransformColumns(Datos, {
                     {"CUI",      each Text.PadStart(Text.Trim(Text.From(_ ?? "")), 7, "0"), type text},
                     {"SEC_EJEC", each Text.Trim(Text.From(_ ?? "")), type text}}),
        Montos = Table.TransformColumns(Llaves,
                     List.Transform({"COSTO_ACTUALIZADO", "PIM", "DEVENGADO_ANIO", "EJECUCION_TOTAL"}, (c) => {c, fnANumero, type nullable number})),
        // CUI vacío no identifica un proyecto
        Valido = Table.SelectRows(Montos, each [CUI] <> "0000000"),
        // Esquema final: nombre y tipo de cada columna que se carga
        Tipos = {
            {"Anio", Int64.Type}, {"CUI", type text}, {"SEC_EJEC", type text}, {"NOMBRE_INVERSION", type text},
            {"COSTO_ACTUALIZADO", type number}, {"PIM", type number}, {"DEVENGADO_ANIO", type number}, {"EJECUCION_TOTAL", type number}
        },
        Sel    = Table.SelectColumns(Valido, List.Transform(Tipos, each _{0})),
        Tipado = Table.TransformColumnTypes(Sel, Tipos)
    in
        Tipado;

// @grupo 04_Calidad

// f0_Esquema (sin carga) — una fila por (archivo, columna); qa_PII lo usa para revisar nombres de columna
shared f0_Esquema =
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
        Table.RenameColumns(Unido, {{"Name", "Archivo"}});

// qa_PII (CARGA: sí) — (a) nombres de columna sospechosos; (b) valores con patrón de correo o DNI en una muestra de cada fuente
shared qa_PII =
    let
        Patrones  = {"DNI", "DOC_IDENT", "NRO_DOC", "APELLIDO", "NOMBRES", "TELEFONO", "CELULAR", "CORREO", "EMAIL", "DIRECCION", "DOMICILIO", "FECHA_NAC"},
        PorNombre = Table.SelectRows(f0_Esquema, each List.AnyTrue(List.Transform(Patrones, (p) => Text.Contains([NombreNormalizado], p)))),
        A         = Table.AddColumn(Table.SelectColumns(PorNombre, {"Fuente", "Archivo", "NombreNormalizado"}), "Hallazgo",
                        each "Nombre de columna sospechoso (no entra a bronce por la lista blanca)", type text),
        Muestras  = {
            {"F1 Gasto",     fnSeleccionarArchivos(pRutaGasto,     "Gasto-Devengado",   pAnioFin, pAnioFin, pAniosUsarDiario){0}[Content]},
            {"F2 Ingreso",   fnSeleccionarArchivos(pRutaIngreso,   "Ingreso-Recaudado", pAnioFin, pAnioFin, pAniosUsarDiario){0}[Content]},
            {"F3 Proyectos", fnSeleccionarArchivos(pRutaProyectos, "Seguimiento-PI",    pAnioFin, pAnioFin, {}){0}[Content]}},
        // Los montos no se revisan: un importe entero de 8 cifras daría un falso "DNI" (Fase 0)
        SinMontos = (t as table) as table => Table.SelectColumns(t, List.Select(Table.ColumnNames(t),
                        each not Text.StartsWith(_, pPrefijoMontos) and not Text.StartsWith(_, "COSTO_"))),
        B         = Table.Combine(List.Transform(Muestras, (s) =>
                        Table.AddColumn(fnEscaneoPII(SinMontos(Table.FirstN(fnLeerCsv(s{1}), 20000))), "Fuente", each s{0}, type text))),
        BHallazgo = Table.AddColumn(B, "Hallazgo", each "Valor con patrón de correo o DNI: revisar a mano", type text),
        // Fila de resumen: deja evidencia aunque no haya hallazgos
        Resumen   = #table(type table [Fuente = text, Hallazgo = text], {{"(resumen)",
                        "Columnas con nombre sospechoso: " & Text.From(Table.RowCount(A))
                        & " · columnas con valores tipo correo o DNI en la muestra: " & Text.From(Table.RowCount(B))}}),
        Unido     = Table.Combine({A, BHallazgo, Resumen}),
        // Esquema final: nombre y tipo de cada columna que se carga
        Tipos = {
            {"Fuente", type text}, {"Archivo", type text}, {"NombreNormalizado", type text}, {"Columna", type text},
            {"ValoresConArroba", Int64.Type}, {"ValoresTipoDNI", Int64.Type}, {"Hallazgo", type text}
        },
        Sel       = Table.SelectColumns(Unido, List.Transform(Tipos, each _{0}), MissingField.UseNull),
        Tipado    = Table.TransformColumnTypes(Sel, Tipos)
    in
        Tipado;

// qa_Calidad (CARGA: sí) — detalle completo por archivo (anexo del informe). F1 y F2 con fnFilasCalidad; F3 aquí (A13):
// iniciales − fuera de Ica − nivel − CUI vacío = filas de brz_Proyectos_PI (F3 no hace unpivot ni agregación).
// Los pasos usan el mismo Orden que fnFilasCalidad, así qa_Calidad_Resumen agrupa las tres fuentes igual.
shared qa_Calidad =
    let
        F3     = Table.FromRecords(List.Combine(List.Transform(Table.ToRecords(prc_Proyectos), (r) =>
                     let
                         c     = r[Resultado][Conteos],
                         EnIca = Table.RowCount(r[Resultado][Datos]),
                         Final = Table.RowCount(Table.SelectRows(brz_Proyectos_PI, each [Anio] = r[Anio])),
                         Fila  = (orden as number, paso as text, motivo as text, n as number) as record =>
                                     [Fuente = "F3 · Seguimiento de proyectos de inversión", Archivo = r[Name], Anio = r[Anio],
                                      Orden = orden, Paso = paso, Motivo = motivo, Registros = n]
                     in {
                         Fila(1,  "Registros iniciales",   "Filas del CSV nacional (sin filtrar)", c[Inicial]),
                         Fila(2,  "(−) Eliminados",        "Unidad ejecutora fuera del departamento de Ica", -c[FueraDeIca]),
                         Fila(3,  "(−) Eliminados",        "Nivel de gobierno no incluido", -Record.FieldOrDefault(c, "NivelExcluido", 0)),
                         Fila(5,  "(=) Subtotal",          "Filas de Ica", EnIca),
                         Fila(7,  "(−) Eliminados",        "CUI vacío (no identifica un proyecto)", -(EnIca - Final)),
                         Fila(11, "(=) Registros finales", "Filas cargadas al modelo (brz_Proyectos_PI)", Final)}))),
        Unido  = Table.Combine({
                     fnFilasCalidad("F1 · Gasto devengado mensual", prc_Gasto),
                     fnFilasCalidad("F2 · Ingreso recaudado mensual", prc_Ingreso),
                     F3}),
        // Esquema final: nombre y tipo de cada columna que se carga
        Tipos = {
            {"Fuente", type text}, {"Archivo", type text}, {"Anio", Int64.Type}, {"Orden", Int64.Type},
            {"Paso", type text}, {"Motivo", type text}, {"Registros", Int64.Type}
        },
        Sel    = Table.SelectColumns(Unido, List.Transform(Tipos, each _{0})),
        Tipado = Table.TransformColumnTypes(Sel, Tipos)
    in
        Tipado;

// qa_Calidad_Resumen (CARGA: sí) — balance por fuente (A13): iniciales → ajustes estructurales → eliminados por motivo
// → finales, con control. Antes una sola columna "eliminados" sumaba filas del CSV (fuera de Ica, nivel, duplicados) con
// filas-mes posteriores al unpivot de 12 meses (montos en cero, meses abiertos); por eso superaba a los iniciales.
// Ahora cada motivo va en su columna y el unpivot figura como ajuste (+), así el balance se lee en una misma unidad.
shared qa_Calidad_Resumen =
    let
        Suma    = (t as table, ordenes as list) as number =>
                      List.Sum(Table.SelectRows(t, each List.Contains(ordenes, [Orden]))[Registros]) ?? 0,
        Resumen = Table.Group(qa_Calidad, {"Fuente"}, {
            {"Registros iniciales",                 each Suma(_, {1}),        Int64.Type},
            {"(±) Ajustes: unpivot y agregación",   each Suma(_, {6, 8, 10}), Int64.Type},
            {"(−) Fuera de Ica",                    each -Suma(_, {2}),       Int64.Type},
            {"(−) Nivel no incluido",               each -Suma(_, {3}),       Int64.Type},
            {"(−) Duplicados",                      each -Suma(_, {4}),       Int64.Type},
            {"(−) Monto en cero o CUI vacío",       each -Suma(_, {7}),       Int64.Type},
            {"(−) Meses después del corte",         each -Suma(_, {9}),       Int64.Type},
            {"Registros finales",                   each Suma(_, {11}),       Int64.Type}}),
        // Control: iniciales + ajustes − eliminados − finales. Debe ser 0 en las tres fuentes.
        Control = Table.AddColumn(Resumen, "Control (debe ser 0)", each
                      [Registros iniciales] + [#"(±) Ajustes: unpivot y agregación"]
                      - [#"(−) Fuera de Ica"] - [#"(−) Nivel no incluido"] - [#"(−) Duplicados"]
                      - [#"(−) Monto en cero o CUI vacío"] - [#"(−) Meses después del corte"] - [Registros finales], Int64.Type),
        // Esquema final: nombre y tipo de cada columna que se carga
        Tipos = {
            {"Fuente", type text}, {"Registros iniciales", Int64.Type}, {"(±) Ajustes: unpivot y agregación", Int64.Type},
            {"(−) Fuera de Ica", Int64.Type}, {"(−) Nivel no incluido", Int64.Type}, {"(−) Duplicados", Int64.Type},
            {"(−) Monto en cero o CUI vacío", Int64.Type}, {"(−) Meses después del corte", Int64.Type},
            {"Registros finales", Int64.Type}, {"Control (debe ser 0)", Int64.Type}
        },
        Sel     = Table.SelectColumns(Control, List.Transform(Tipos, each _{0})),
        Tipado  = Table.TransformColumnTypes(Sel, Tipos)
    in
        Tipado;
