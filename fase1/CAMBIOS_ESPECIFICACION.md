# Cambios respecto de la especificación (§2) — Iteración 2: ETL en Power Query

La especificación (`docs/Especificacion_Tecnica_TF_IN_Ica.md`) sigue siendo la guía. Este archivo anota **solo lo
que se hizo distinto** y por qué. Los nombres de columnas verificados en la Fase 0 mandan sobre los supuestos.

- Fuente única del código M: `scripts/fase1/etl.pq`.
- El TMDL del `.pbip` se genera con `python scripts/fase1/generar_tmdl.py`, con Power BI CERRADO.
- Si se edita el M dentro de Power BI, hay que copiar el cambio a `etl.pq`; si no, el próximo `generar_tmdl.py` lo borra.

## 1. Parámetros (00_Parametros)

| Consulta | Qué cambió | Por qué |
|---|---|---|
| `pRutaProyecto` (nuevo) | Ruta absoluta del repositorio. | Cada integrante tiene el repo en otra carpeta; se cambia un solo valor. |
| `pOrigenDatos` (nuevo) | Lista `"Ica"` \| `"Nacional"`. Valor actual: `"Ica"`. | Con `"Ica"` lee `datos_ica\`, unos 30 MB en vez de unos 17 GB. El código M es el mismo en los dos casos y el filtro de Ica **siempre** se aplica en Power Query. |
| `pRutaDatos` (nuevo, calculado) | `pRutaProyecto` + `datos_ica\` o `datos\`. | Une los dos parámetros anteriores. |
| `pRutaGasto`, `pRutaIngreso`, `pRutaProyectos` | Se calculan desde `pRutaDatos`; antes eran rutas fijas `C:\TF_IN\…`. | Las rutas de la especificación no existen en el repo. |
| `pMapaGasto` | `Mes = null`, `Monto = null`, `PrefijoMensual = "MONTO_DEVENGADO"`. | F1 trae los meses en 12 columnas, no en `MES_EJE` (Fase 0). |
| `pMapaIngreso` | `PIA = null`, `PIM = null`; `PrefijoMensual = "MONTO_RECAUDADO"`. | Decisión D3: en ingresos no se usa marco anual. |
| `pMapaPI` | `COSTO_ACTUALIZADO = "COSTO_ACTUAL"`; `DEVENGADO_ANIO = "MONTO_DEVENGADO_ANO_EJE"`; **nueva** clave `EJECUCION_TOTAL = "MONTO_EJECUCION_TOTAL"`; **se quita** `DEV_ACUM_ANT`. | Decisión D4 (a). Fase 0: `EJECUCION_TOTAL = HACE_2 + ANO_ANTERIOR + DEVENGADO_ANO_EJE`. |
| `pAliasColumnas` | Solo `{"ANO_DOC","ANO_EJE"}`. | `FUENTE_FINANC` no existe en ningún archivo. |
| `pCorteManual` | `"2026-09"`. | Decisión D2. |
| `pValorTipoProyecto` | `"PROYECTO"` en lugar de `"2"`. | En F1, `TIPO_ACT_PROY` trae texto. |
| `pCodificacion`, `pDelimitador` | 65001 y `","`. | Los 18 archivos son UTF-8 sin BOM, separados por coma. |

## 2. Funciones (01_Funciones)

| Consulta | Qué cambió | Por qué |
|---|---|---|
| `fnConteosOrigen` (nueva) | Con `pOrigenDatos = "Ica"` lee `datos_ica\manifiesto.csv`. Comprueba que las filas leídas sean iguales a `filas_extraidas`; si no, da el error "Extracción desactualizada". Luego repone los conteos nacionales: Inicial, FueraDeIca y NivelExcluido. | Así la tabla de calidad muestra los "Registros iniciales" nacionales aunque se lea el archivo recortado. |
| `fnStgMef` | `Table.Buffer` en el paso `EnIca`. | Evita volver a leer el CSV en cada paso posterior. |
| `fnEscaneoPII` | Devuelve una tabla con tipos declarados. | Sin detección automática de tipos (§2.0). |
| `fnEsquemaArchivo` | Se incluye, sin carga. | `qa_PII` necesita `f0_Esquema`. |

## 3. Procesamiento, bronce y calidad

| Consulta | Qué cambió | Por qué |
|---|---|---|
| `prc_Proyectos` | F3 se filtra **solo** por departamento de la UE (`DEPARTAMENTO_EJECUTORA = 11`), sin nivel de gobierno. | La especificación no filtra nivel en F3. Por eso entran también UE de nivel E (nacionales) ubicadas en Ica. Revisar en la Iteración 3 si deben quedar. |
| `brz_Gasto_Ica`, `brz_Ingreso_Ica`, `brz_Proyectos_PI` | Al final, una lista `Tipos` con el nombre y tipo de cada columna, luego `SelectColumns` y `TransformColumnTypes`. Los montos son **número decimal** (`double`), no moneda fija. | Así las columnas del TMDL coinciden exactamente con la consulta. Moneda fija (4 decimales) redondearía los montos. |
| `brz_Proyectos_PI` | Columna nueva `EJECUCION_TOTAL`; se quita `DEV_ACUM_ANT`. Se quitan las filas con CUI `"0000000"`. | D4. Un CUI vacío no identifica un proyecto. |
| `f0_Esquema` | Está en el grupo `04_Calidad`, sin carga. Las demás `f0_*` no se incluyen. | `qa_PII` depende de ella. Las otras son de diagnóstico de la Fase 0, que ya se hizo en Python. |
| `qa_PII` | Excluye del escaneo de valores las columnas `MONTO_*` y `COSTO_*`. Agrega una fila "(resumen)". | Los montos de 8 cifras parecían DNI (falsos positivos). La fila de resumen deja constancia aunque no haya hallazgos. |
| Grupos de consultas | `00_Parametros`, `01_Funciones`, `02_Procesamiento`, `03_Bronce`, `04_Calidad`. | Nombres pedidos en la Iteración 2. |

## 4. Ajustes del modelo (TMDL)

- **Detección de tipos desactivada** (`typeDetectionEnabled = false`), como pide §2.0: Power BI no agrega pasos "Tipo cambiado".
- **Fecha/hora automática desactivada** (`__PBI_TimeIntelligenceEnabled = 0`): el modelo tendrá su propio calendario en la Iteración 3.
- Solo se cargan `brz_*`, que van ocultas, y `qa_*`. Todo lo demás es una expresión sin carga.

## 5. Por verificar en Power BI

Esto no se pudo probar sin Power BI:

1. **Privacidad / Formula.Firewall.** Las consultas `prc_*` combinan carpetas, el manifiesto y parámetros calculados. Si aparece "Formula.Firewall", ir a Archivo → Opciones y configuración → Opciones → *Archivo actual* → Privacidad → "Ignorar los niveles de privacidad".
2. Que Power BI acepte el TMDL generado: grupos, metadatos de parámetros y partición M en modo importación.
3. Tiempo de actualización con `pOrigenDatos = "Nacional"`. Puede tardar mucho: F1 pesa unos 2,7 GB por año.
4. Que los totales de `consultas_validacion.dax` sean iguales a los de `totales_esperados.csv`.

## 6. Pendientes para la Iteración 3

| # | Pendiente | Estado |
|---|---|---|
| D4 | `Dim_Proyecto` debe usar `EJECUCION_TOTAL` del último archivo de cada CUI, con el costo como MAX por CUI. Ya no usa `DEV_ACUM_ANT`. | Decidido; falta implementarlo en DAX. |
| D5 | Grupo FONCOR (rubro 15) en el SWITCH de fuente/rubro. | **Por decidir.** |
| D7 | Meta del indicador K4. | **Por decidir.** |
| ETS | Horizonte del pronóstico: **15 meses**, desde 2026-09 hasta diciembre de 2027. | Decidido; falta implementarlo. |
| F3 | `brz_Proyectos_PI` no conserva `ANO_EJE` (año de cada fila dentro del archivo acumulado), solo el año del archivo (`Anio`). Agregarlo si `Dim_Proyecto` lo necesita. | Revisar. |
| F3 | UE de nivel E dentro de F3 (ver sección 3). | Revisar. |
