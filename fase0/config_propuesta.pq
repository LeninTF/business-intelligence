// =====================================================================================================
// Fase 0 · Configuración propuesta con nombres VERIFICADOS en los 18 CSV reales (2021–2026)
// Claves idénticas a la especificación (§2.1). Solo cambian los valores (nombres físicos normalizados).
// Comprobación automática:  python scripts/fase0/fase0.py --verificar-config
// Evidencia: fase0/esquema_por_archivo.csv, matriz_columnas.csv, filtro_ica.csv, diagnostico_pim.csv,
//            corte_2026.csv, proyectos_f3.csv  ·  Explicación: fase0/REPORTE_FASE0.md
// Para usarlo: copiar cada bloque "shared X = ...;" (sin la palabra shared) en la consulta X de 00_Parametros.
// =====================================================================================================
section Fase0;

// pMapaGasto — F1. Las 73 columnas son iguales en los 6 años.
shared pMapaGasto = [
    Claves = [
        SEC_EJEC               = "SEC_EJEC",
        EJECUTORA_NOMBRE       = "EJECUTORA_NOMBRE",
        PLIEGO_NOMBRE          = "PLIEGO_NOMBRE",
        SECTOR_NOMBRE          = "SECTOR_NOMBRE",
        NIVEL_GOBIERNO         = "NIVEL_GOBIERNO",            // valores reales: "R", "M", "E"
        NIVEL_GOBIERNO_NOMBRE  = "NIVEL_GOBIERNO_NOMBRE",
        DEPTO_UE               = "DEPARTAMENTO_EJECUTORA",    // código "11" = ICA (recomendado, ver filtro_ica.csv)
        DEPTO_UE_NOMBRE        = "DEPARTAMENTO_EJECUTORA_NOMBRE",
        PROV_UE                = "PROVINCIA_EJECUTORA",
        PROV_UE_NOMBRE         = "PROVINCIA_EJECUTORA_NOMBRE",
        DIST_UE                = "DISTRITO_EJECUTORA",
        DIST_UE_NOMBRE         = "DISTRITO_EJECUTORA_NOMBRE",
        FUNCION                = "FUNCION",                   // texto de 2 dígitos con cero: "03", "18", "20"...
        FUNCION_NOMBRE         = "FUNCION_NOMBRE",
        DIVISION_FUNCIONAL     = "DIVISION_FUNCIONAL",
        DIVISION_FUNCIONAL_NOMBRE = "DIVISION_FUNCIONAL_NOMBRE",
        GRUPO_FUNCIONAL        = "GRUPO_FUNCIONAL",
        GRUPO_FUNCIONAL_NOMBRE = "GRUPO_FUNCIONAL_NOMBRE",
        FUENTE                 = "FUENTE_FINANCIAMIENTO",     // códigos 1..5 (sin cero a la izquierda)
        FUENTE_NOMBRE          = "FUENTE_FINANCIAMIENTO_NOMBRE",
        RUBRO                  = "RUBRO",                     // texto de 2 dígitos: "00", "07", "08", "09", "18"...
        RUBRO_NOMBRE           = "RUBRO_NOMBRE",
        TIPO_ACT_PROY          = "TIPO_ACT_PROY",             // ⚠️ en F1 trae TEXTO: "ACTIVIDAD" / "PROYECTO" (no "2")
        CUI                    = "PRODUCTO_PROYECTO",         // 7 dígitos en todos los proyectos de Ica
        CUI_NOMBRE             = "PRODUCTO_PROYECTO_NOMBRE"
    ],
    Mes            = null,               // CAMBIO: no existe MES_EJE; los meses vienen en 12 columnas
    PrefijoMensual = "MONTO_DEVENGADO",  // detecta exactamente 12 columnas (…_ENERO … _SEPTIEMBRE … _DICIEMBRE); _ANUAL queda fuera
    Monto          = null,               // CAMBIO: solo aplica cuando Mes <> null
    PIA            = "MONTO_PIA",
    PIM            = "MONTO_PIM",
    NombreMetrica  = "Devengado"
];

// pMapaIngreso — F2. Las 49 columnas son iguales en los 6 años. El año viene como ANO_DOC (alias abajo).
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
    PrefijoMensual = "MONTO_RECAUDADO",  // detecta exactamente 12 columnas; MONTO_RECAUDADO_ANUAL queda fuera
    Monto          = null,
    PIA            = null,               // ⚠️ POR CONFIRMAR: F2 SÍ trae MONTO_PIA y MONTO_PIM; se dejan en null como decidió la especificación
    PIM            = null,               // ⚠️ POR CONFIRMAR: (ver decisión D3 del reporte)
    NombreMetrica  = "Recaudado"
];

// pMapaPI — F3. Las 35 columnas son iguales en los 6 años.
// OJO: cada archivo trae varias filas por CUI, una por año de ejecución (ANO_EJE desde 2005), divididas por fuente/rubro.
shared pMapaPI = [
    CUI               = "PRODUCTO_PROYECTO",          // en F3 TIPO_ACT_PROY = "2" ("PROYECTO") en todas las filas de Ica
    SEC_EJEC          = "SEC_EJEC",
    NOMBRE_INVERSION  = "PRODUCTO_PROYECTO_NOMBRE",
    COSTO_ACTUALIZADO = "COSTO_ACTUAL",               // CAMBIO de nombre. Se repite en cada fila del CUI: usar MAX, nunca SUM
    DEV_ACUM_ANT      = "MONTO_EJECUCION_ANO_ANTERIOR", // ⚠️ POR CONFIRMAR: no existe una sola columna con el acumulado al año anterior.
                                                    //    Verificado en 100 % de filas: EJECUCION_TOTAL = HACE_2_ANOS + ANO_ANTERIOR + DEVENGADO_ANO_EJE.
                                                    //    Con este valor Dim_Proyecto SUBESTIMA el acumulado (falta MONTO_EJECUCION_HASTA_HACE_2_ANOS).
                                                    //    Recomendado (decisión D4): mapear MONTO_EJECUCION_TOTAL y usarlo directo en Dim_Proyecto.
    PIM               = "MONTO_PIM",
    DEVENGADO_ANIO    = "MONTO_DEVENGADO_ANO_EJE",    // CAMBIO de nombre
    DEPTO             = "DEPARTAMENTO_EJECUTORA"      // CAMBIO: F3 sí trae departamento; filtra Ica antes de cargar (≈ 97 % menos filas)
];

// pAliasColumnas: { alternativo, estándar }. Sin columnas heterogéneas entre años (matriz_columnas.csv).
shared pAliasColumnas = {
    {"ANO_DOC", "ANO_EJE"}          // F2 usa ANO_DOC; F1 y F3 usan ANO_EJE. Se quitó {"FUENTE_FINANC", ...}: no existe en ningún archivo
};

// pCorteManual: último mes completo COMÚN a F1 y F2 (corte_2026.csv).
// F1 tiene datos completos hasta 2026-11; F2 tiene octubre a medias (1117 filas con monto vs ≈1700 de los meses previos) y nada en noviembre.
shared pCorteManual = "2026-09";   // ⚠️ POR CONFIRMAR con una nueva descarga de F2 antes de la sustentación

// ---- Otros parámetros de §2.1 que la Fase 0 también verificó (solo informativo, no forman parte de lo pedido) ----
// pValorTipoProyecto  "PROYECTO"   ← CAMBIO: el supuesto "2" es falso en F1 (sí vale en F3, que no usa este parámetro)
// pCodificacion       65001        ← confirmado: los 18 archivos son UTF-8 válido, sin BOM
// pDelimitador        ","          ← confirmado; comillas dobles; encabezado en la fila 1
// pNivelesGobierno    {"R", "M"}   ← confirmado ("E" = Gobierno Nacional queda fuera)
// pRutaGasto/Ingreso/Proyectos     ← las carpetas reales son datos\F1_Gasto\, datos\F2_Ingreso\, datos\F3_Proyectos\
