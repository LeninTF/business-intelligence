# Reporte de la Fase 0 — Revisión de los CSV reales del MEF (Región Ica, 2021–2026)

**Fecha de ejecución:** 07/12/2026 · **Alcance:** solo Fase 0 (no se tocó `datos/`, ni el `.pbip`, ni se escribió DAX ni ETL).

**Cómo reproducirlo** (desde la raíz del repo; tarda unos 6 minutos):

```
powershell -ExecutionPolicy Bypass -File scripts\fase0\run.ps1
python scripts\fase0\fase0.py --verificar-config     # comprueba que config_propuesta.pq solo use columnas reales
```

El script lee cada CSV en streaming con DuckDB, sin cargarlo entero en memoria. Hace dos pasadas por archivo: una para el perfil y otra para separar las filas de Ica. Todo el análisis posterior se hace sobre esas filas de Ica.

---

## a) Qué se encontró en cada dataset

### Visión general

| | F1 Gasto | F2 Ingreso | F3 Proyectos |
|---|---|---|---|
| Archivos 2021–2026 | 6 de 6 ✓ | 6 de 6 ✓ | 6 de 6 ✓ |
| Tamaño por año | 2,3–2,7 GB | 96–107 MB | 282–320 MB |
| Filas nacionales por año | 2,46–2,81 millones | 176–195 mil | 654–725 mil |
| Columnas | 73 (iguales los 6 años) | 49 (iguales los 6 años) | 35 (iguales los 6 años) |
| Codificación | UTF-8 sin BOM | UTF-8 sin BOM | UTF-8 sin BOM |
| Delimitador / comillas / encabezado | `,` / `"` / fila 1 | igual | igual |
| Columna de año | `ANO_EJE` | **`ANO_DOC`** | `ANO_EJE` (**con varios años por archivo**) |
| Filas de Ica (UE en Ica, niveles R+M) | **333 331** | **30 909** | 124 562 (incluye historia) |

- **No falta ningún año.** No hay archivos "Diario", así que no hay riesgo de sumar dos veces el mismo año.
  Los archivos 2021–2024 no tienen sufijo y los de 2025–2026 terminan en `-Mensual`. La función `fnSeleccionarArchivos` los trata igual a todos, como "Mensual", y funciona bien.
- **Ninguna columna cambia de nombre entre años** dentro de cada dataset (`matriz_columnas.csv`: 0 columnas heterogéneas).
  El único alias necesario es entre datasets: F2 llama `ANO_DOC` a lo que F1 y F3 llaman `ANO_EJE`.
- **Mínimo de 10 000 registros de Ica: se cumple holgadamente** (333 331 filas en F1).

### F1 — Gasto devengado

- Los **meses vienen en 12 columnas**: `MONTO_DEVENGADO_ENERO` … `MONTO_DEVENGADO_DICIEMBRE`. Septiembre se escribe `SEPTIEMBRE`.
  Además hay `MONTO_DEVENGADO_ANUAL`, que es exactamente la suma de los 12 meses en el 100 % de las filas. **No existe una columna de mes (`MES_EJE`).**
- Montos: `MONTO_PIA`, `MONTO_PIM`, `MONTO_CERTIFICADO_ANUAL`, `MONTO_COMPROMETIDO_ANUAL` y `MONTO_GIRADO_ANUAL`. Estos tres últimos son **solo anuales** y siguen excluidos como predictores.
- `TIPO_ACT_PROY` trae **texto**: `"ACTIVIDAD"` o `"PROYECTO"`. El CUI está en `PRODUCTO_PROYECTO` y siempre tiene 7 dígitos.
- Unidades ejecutoras de Ica: **17 del GORE (R) y 44 locales (M)**. Las 44 locales son 43 municipalidades más 1 mancomunidad: *MANSURLA*, que tiene "Ayacucho" en el nombre pero está registrada en Ica.
- Avance (devengado / PIM) de Ica R+M por año:

| Año | PIM (S/ millones) | Devengado (S/ millones) | Avance |
|---|---|---|---|
| 2021 | 2 690 | 2 103 | 78,2 % |
| 2022 | 3 802 | 2 732 | 71,9 % |
| 2023 | 4 282 | 3 315 | 77,4 % |
| 2024 | 4 247 | 3 562 | 83,9 % |
| 2025 | 4 311 | 3 644 | 84,5 % |
| 2026 (a nov.) | 5 166 | 4 013 | 77,7 % |

- Sobre el **patrón del PIM** (`diagnostico_pim.csv`): todas las líneas son **P0** ("meses en columnas: PIM una vez por línea").
  Hay entre 2 y 3 líneas por año con más de una fila, pero **ninguna tiene dos PIM distintos**. Por eso `fnUltimoNoCero` no pierde nada: la diferencia es 0 en los 6 años. Tampoco hay duplicados exactos ni montos que no sean números.

### F2 — Ingreso recaudado

- Los meses también vienen en 12 columnas: `MONTO_RECAUDADO_ENERO` … `_DICIEMBRE`, más `MONTO_RECAUDADO_ANUAL`, que coincide con la suma de los meses en el 100 % de las filas.
- **Sí trae `MONTO_PIA` y `MONTO_PIM`.** La especificación supuso que no se usarían y por eso los dejó en `null`.
- No trae función ni proyecto. Unidades ejecutoras de Ica: 61 (62 en 2021).
- El recaudado puede ser negativo (devoluciones), como ya preveía la especificación.

### F3 — Seguimiento de proyectos de inversión

- Columnas útiles:

| Para qué | Columna real |
|---|---|
| CUI | `PRODUCTO_PROYECTO` (7 dígitos; `TIPO_ACT_PROY = "2"` y `TIPO_ACT_PROY_NOMBRE = "PROYECTO"` en todas las filas de Ica) |
| Costo | **`COSTO_ACTUAL`** |
| Ejecución de años anteriores | `MONTO_EJECUCION_HASTA_HACE_2_ANOS`, `MONTO_EJECUCION_ANO_ANTERIOR` |
| PIA / PIM del año | `MONTO_PIA`, `MONTO_PIM` |
| Devengado del año | **`MONTO_DEVENGADO_ANO_EJE`** |
| Devengado acumulado | **`MONTO_EJECUCION_TOTAL`** |
| Territorio | `DEPARTAMENTO_EJECUTORA`, `DEPARTAMENTO_META` |
| **Estado del proyecto / avance físico** | **No existen.** El avance solo puede ser financiero (`EJECUCION_TOTAL / COSTO_ACTUAL`) |

- **Cada archivo es un histórico, no una foto de un solo año.** Por ejemplo, el archivo "2026" trae, para cada CUI, una fila por cada año en que ese proyecto tuvo ejecución (`ANO_EJE` va de 2005 a 2026), dividida además por fuente y rubro. El dinero de cada año va en la columna que le corresponde:
  - el año del archivo, en `MONTO_PIM` y `MONTO_DEVENGADO_ANO_EJE`;
  - el año anterior, en `MONTO_EJECUCION_ANO_ANTERIOR`;
  - los años más antiguos, en `MONTO_EJECUCION_HASTA_HACE_2_ANOS`.

  Solo entre el 12 % y el 14 % de las filas de Ica son del año del archivo.
- Comprobado en el 100 % de las filas de Ica: `EJECUCION_TOTAL = HACE_2_ANOS + ANO_ANTERIOR + DEVENGADO_ANO_EJE`.
- **`COSTO_ACTUAL` se repite** en todas las filas de un mismo CUI. Si se suma, el costo sale unas 2,2 veces mayor. Hay que usar MAX, como ya hace `Dim_Proyecto`.
- El archivo 2026 **no** trae todos los proyectos antiguos: de los 1 778 CUI del archivo 2021, 1 411 ya no aparecen en el de 2026. Por eso hay que cargar los 6 archivos y quedarse con el último en que aparece cada CUI, que es lo que hace `Dim_Proyecto`. Los montos históricos de un mismo CUI coinciden entre archivos: se compararon 981 CUI y hubo 0 diferencias.
- **Cruce F1 → F3 por CUI: 100 % de pareja en los 6 años**, tanto en el mismo año como con el mismo `SEC_EJEC`: 1 619, 2 303, 2 498, 2 711, 2 455 y 1 935 CUI.

### Filtro territorial (`filtro_ica.csv`)

| Candidata (F1, R+M, 2021–2026) | Filas | Devengado (S/) |
|---|---|---|
| UE en Ica (`DEPARTAMENTO_EJECUTORA = "11"`) | **333 331** | 19 368,9 millones |
| Meta en Ica (`DEPARTAMENTO_META = "11"`) | 333 269 | 19 365,9 millones |
| Solo UE (la meta está fuera de Ica) | 62 | 3,0 millones |
| Solo meta (la UE está fuera de Ica) | 0 | 0 |

- El código y el nombre siempre coinciden (`"11" = "ICA"`), sin ninguna incoherencia. Por eso la función `fnEsIca` funciona tal como está.
- En F3 pasa lo mismo: 124 562 filas por UE frente a 124 298 por meta; 300 filas son solo de UE y 36 solo de meta, estas últimas sin montos.
- **Recomendación: usar la UE (`DEPARTAMENTO_EJECUTORA`)**, como dice la especificación. Contiene prácticamente todo lo de la meta y es la única opción que existe también en F2.
- Aparte: el Gobierno Nacional (nivel E) también ejecuta en Ica: 9 703 filas y S/ 1 647 millones entre 2021 y 2026. El filtro R/M lo deja fuera a propósito.

### Corte 2026 (`corte_2026.csv`)

- **F1:** datos completos hasta **2026-11**. Diciembre está en 0, lo normal porque el mes aún no termina.
- **F2:** el último mes con montos es **2026-10, pero está a medias**: 1 117 filas con monto frente a unas 1 700 en los meses anteriores, y el total es apenas el 25 % de octubre de 2025. Noviembre está en 0.
- **Propuesta: `pCorteManual = "2026-09"`**, el último mes completo en ambas fuentes.
  Nota: la regla automática del script ("completo si llega al 50 % del mismo mes de 2025") también marca marzo y junio de F2 como "no". Es un falso aviso por estacionalidad: esos meses tienen un número normal de filas (≈ 1 780). Solo importa el final de la serie.

### Datos personales (`escaneo_pii.csv`, Ley 29733)

- Se revisaron los nombres de las columnas con los patrones de `qa_PII` (DNI, APELLIDO, CORREO, etc.): **ninguna coincide.**
- Se revisaron los valores de todas las filas de Ica y de las primeras 200 000 filas nacionales de cada archivo: **0 valores con forma de DNI y 0 correos.**
- Hubo coincidencias de "teléfono" o "persona" en `META_NOMBRE`, `PRODUCTO_PROYECTO_NOMBRE`, `ACTIVIDAD_ACCION_OBRA_NOMBRE` y `EJECUTORA_NOMBRE`. **Se revisaron a mano y son todas falsos positivos**: nombres de lugares ("SECTOR DON PRADA", "AA.HH. SR. DE LOS MILAGROS", "BODEGA DON …"), el servicio "EMISIÓN DEL DNI" y obras como "TELÉFONO SATELITAL" o "SEÑAL CELULAR".
- Por prudencia, en `esquema_por_archivo.csv` se omitieron los ejemplos de esas columnas.
- Las columnas de montos no se revisaron por valor, porque un importe de 8 cifras parecería un DNI.
- **Conclusión: 0 columnas con datos personales.**

---

## b) Supuestos de la especificación que resultaron falsos

| # | Supuesto | Realidad | Qué cambiar (sección · consulta o medida) |
|---|---|---|---|
| 1 | F1 tiene una columna de mes `MES_EJE` | No existe: los meses vienen en 12 columnas | §2.1 `pMapaGasto`: `Mes = null`, `Monto = null`, `PrefijoMensual = "MONTO_DEVENGADO"`. `fnStgMef` usa el camino del unpivot, y `f0_DiagnosticoPIM` da **P0** (ya contemplado en §2.3) |
| 2 | `pValorTipoProyecto = "2"` | En F1 el valor es `"PROYECTO"` (el `"2"` solo existe en F3) | §2.1 `pValorTipoProyecto = "PROYECTO"`. Si no se cambia, **todo el gasto queda como `SIN_CUI`** en `brz_Gasto_Ica[CUI_KEY]`, y fallan `Dim_Proyecto`, la medida `[% Ejecución Proyectos de Inversión]` (K7) y `RatioInversion` (§5.2) |
| 3 | F3 tiene `COSTO_ACTUALIZADO` | Se llama `COSTO_ACTUAL` | §2.1 `pMapaPI.COSTO_ACTUALIZADO` |
| 4 | F3 tiene `DEVENGADO_ACUMULADO_ANIO_ANTERIOR` | No existe. El acumulado al año anterior = `HACE_2_ANOS + ANO_ANTERIOR` | §2.1 `pMapaPI.DEV_ACUM_ANT` (⚠️) y §3.4 `Dim_Proyecto` (`DevAcum`, `AvanceFinancieroAcum`, `BrechaCostoDevengado`). Ver la decisión D4 |
| 5 | F3 tiene `MONTO_DEVENGADO` | Se llama `MONTO_DEVENGADO_ANO_EJE` | §2.1 `pMapaPI.DEVENGADO_ANIO` |
| 6 | F3 no trae departamento (`DEPTO = null`) | Trae `DEPARTAMENTO_EJECUTORA` y `DEPARTAMENTO_META` | §2.1 `pMapaPI.DEPTO = "DEPARTAMENTO_EJECUTORA"`. `prc_Proyectos` filtra Ica antes de cargar y deja ~3 % de las filas |
| 7 | F3 es "una foto anual por archivo" | Cada archivo trae la historia del proyecto, con una fila por `ANO_EJE` y por fuente/rubro | §2.4 `prc_Proyectos` y `brz_Proyectos_PI` (el comentario). La lógica de `Dim_Proyecto` (último archivo por CUI, `MAXX` del costo, `SUMX` de la ejecución) **sirve**, siempre que se suma la ejecución correcta (D4) |
| 8 | Alias `{"FUENTE_FINANC", "FUENTE_FINANCIAMIENTO"}` | `FUENTE_FINANC` no existe en ningún archivo | §2.1 `pAliasColumnas`: se elimina. Queda solo `{"ANO_DOC", "ANO_EJE"}`, que sí es correcto |
| 9 | Rutas `C:\TF_IN\datos\F1_gasto\` … | Las carpetas reales son `datos\F1_Gasto\`, `datos\F2_Ingreso\` y `datos\F3_Proyectos\` | §2.0 paso 1 y §2.1 `pRutaGasto`, `pRutaIngreso`, `pRutaProyectos` |
| 10 | `pCorteManual = ""` | F1 y F2 no terminan en el mismo mes | §2.1 `pCorteManual = "2026-09"` (D2) |
| 11 | "43 municipalidades" (§1.1) | 44 UE locales: 43 municipalidades más la mancomunidad MANSURLA | Solo el texto de §1.1 (D6) |

**Supuestos que resultaron correctos:**
- Las claves de F1 y F2 (`SEC_EJEC`, `FUNCION`, `RUBRO`, `DEPARTAMENTO_EJECUTORA`…).
- `pCodificacion = 65001`, `pDelimitador = ","` y `pNivelesGobierno = {"R","M"}`.
- Que F2 trae el recaudado en 12 columnas.
- Que `fnMesDesdeNombre` reconoce `SEPTIEMBRE` y deja fuera `_ANUAL` (detecta exactamente 12 columnas en F1 y F2).
- Los códigos de `EsFuncionSocial`: `18` SANEAMIENTO, `20` SALUD, `22` EDUCACIÓN y `23` PROTECCIÓN SOCIAL. Juntas suman el **45,7 %** del devengado 2021–2026.
- Los códigos del `SWITCH` de `Dim_FuenteRubro`: `00` RO, `07` FONCOMUN, `08` Impuestos municipales, `09` RDR y `18` Canon (`codigos_rubro.csv`).

---

## c) Decisiones pendientes para el equipo

| # | Decisión | Opciones | Recomendación |
|---|---|---|---|
| D1 | Columna para el filtro de Ica | UE o meta | **UE** (`DEPARTAMENTO_EJECUTORA`): tiene 62 filas más que la meta, la meta no tiene nada que la UE no tenga, y es la única que existe en F2 |
| D2 | Mes de corte 2026 | `"2026-09"` ahora, o descargar F2 otra vez y pasar a `"2026-10"` u `"2026-11"` | **`"2026-09"`** por ahora. Antes de la sustentación, descargar F2 de nuevo y correr otra vez `run.ps1` |
| D3 | Usar el PIA/PIM de ingresos de F2 | Dejarlos en `null` o mapearlos | **Dejarlos en `null`**: ningún KPI ni pregunta los necesita. Mapearlos agregaría filas de "Marco anual" a `brz_Ingreso_Ica` |
| D4 | Devengado acumulado de F3 | (a) Agregar a `pMapaPI` la clave `EJECUCION_TOTAL = "MONTO_EJECUCION_TOTAL"` y en `Dim_Proyecto` usar `DevAcum = SUMX(FotoK, [EJECUCION_TOTAL])`; (b) dos claves (`HACE_2_ANOS` y `ANO_ANTERIOR`) y sumarlas | **(a)**: es una sola columna y su cuadre se comprobó en el 100 % de las filas. Mientras tanto, la configuración trae `DEV_ACUM_ANT = "MONTO_EJECUCION_ANO_ANTERIOR"` marcado con ⚠️ porque **subestima** el acumulado |
| D5 | Rubro `15` FONCOR (S/ 824 millones de devengado; existe desde 2023) | Dejarlo en "Otros" o darle un grupo | **Grupo propio "FONCOR"** (o unirlo a "Canon…" como transferencia), porque P5 trata justamente de la dependencia de las transferencias. Los rubros `19` (crédito) y `13` (donaciones) pueden quedar en "Otros" |
| D6 | Mancomunidad MANSURLA (UE local registrada en Ica) | Incluirla o excluirla | **Incluirla** (el criterio es "UE registrada en Ica") y mencionarlo en la sustentación |
| D7 | Meta del KPI K4 (≥ 40 %) | — | La línea base ya es 45,7 %. Conviene recalibrar la meta, como sugiere §1.3 |

---

## d) Riesgos para las siguientes fases

1. **Peso de F1 en Power Query.** Son 6 archivos de unos 2,6 GB. Aunque `brz_Gasto_Ica` lee cada archivo una sola vez, Power Query tiene que recorrer los ~16 GB para quedarse con el ~2 % que es de Ica. Cada actualización puede tardar muchos minutos. Hay que medirlo en la Fase 1 con el equipo del docente en mente.
2. **Grano de F3.** Si en algún sitio se **suma** `COSTO_ACTUAL`, o se usan todas las filas sin quedarse con el último archivo por CUI, el costo y el avance salen inflados (unas 2,2 veces). Además, la configuración actual subestima el acumulado hasta que se resuelva D4.
3. **El corte entre fuentes.** F2 va dos meses por detrás de F1. Los cruces (K8, la regresión de §5.2 con el recaudado del mes) solo son válidos hasta el corte común. Si `pCorteManual` queda vacío, cada fuente corta en un mes distinto.
4. **PIM y devengado en filas distintas.** Fila por fila, alrededor del 50 % del devengado está en filas con PIM = 0. Al nivel de las claves del modelo (`SEC_EJEC`, función, fuente/rubro, CUI…) ese porcentaje es **0 %**. Por eso el avance **no** debe calcularse por fila. Tampoco hay que agregar columnas más finas (meta, específica) a las claves sin repetir esta revisión.
5. **Tipos de datos.** DuckDB infiere `SEC_EJEC` y `PRODUCTO_PROYECTO` como números. Deben mantenerse como **texto**, como pide la especificación al desactivar "Detectar tipos de columna".
6. **PIM negativo.** Hay pocas filas: 5 en F1 2023, 2 en F1 2025 y 1 en F2 2024. Son ajustes reales; basta con no filtrarlos ni tomar su valor absoluto.
7. **Datos vivos.** Los archivos 2025–2026 cambian con cada descarga. Después de cada descarga hay que correr otra vez `run.ps1` y `--verificar-config`.
8. **Exclusión del Gobierno Nacional.** Deja fuera S/ 1 647 millones que se ejecutan en Ica. Es una decisión de alcance que conviene explicar en la sustentación.

---

## Archivos de esta fase

| Archivo | Tarea |
|---|---|
| `CLAUDE.md` (raíz) | T0 · contexto y reglas permanentes |
| `fase0/inventario_archivos.csv` | T1 + T2 · inventario y lectura técnica |
| `fase0/esquema_por_archivo.csv` | T3 · esquema por archivo y columna |
| `fase0/matriz_columnas.csv` | T4 · columnas × años |
| `fase0/filtro_ica.csv` | T5 · candidatas para el filtro territorial |
| `fase0/diagnostico_pim.csv` | T6 · patrón PIA/PIM y formato de meses |
| `fase0/corte_2026.csv` | T7 · totales mensuales 2026 y corte propuesto |
| `fase0/proyectos_f3.csv` | T8 · CUI, cruce F1↔F3, cuadre de montos y grano |
| `fase0/codigos_rubro.csv`, `fase0/codigos_funcion.csv` | T9 · códigos para validar los SWITCH |
| `fase0/escaneo_pii.csv` | T10 · revisión de datos personales |
| `fase0/config_propuesta.pq` | T11 · `pMapaGasto`, `pMapaIngreso`, `pMapaPI`, `pAliasColumnas`, `pCorteManual` |
| `scripts/fase0/fase0.py`, `run.ps1`, `requirements.txt` | Script reproducible |
