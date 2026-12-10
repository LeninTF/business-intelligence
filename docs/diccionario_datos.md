# Diccionario de datos — modelo del tablero (Iteraciones 3 y 4)

Reemplaza el diccionario de la §3.5 de la especificación con los nombres reales del modelo. Lista las columnas
**visibles** y, al final, las ocultas que sirven de llave. Las medidas están en la tabla `_Medidas` (ver §2).

- **Origen** indica de dónde sale cada dato: una columna del MEF (archivo F1, F2 o F3) o una fórmula.
- **Cómo se calculan los campos clave en Power Query** (`brz_*`):
  - `UBIGEO` = código de departamento + provincia + distrito de la unidad ejecutora (UE), cada uno con 2 dígitos.
  - `ClasifFuncKey` = `FUNCION|DIVISION_FUNCIONAL|GRUPO_FUNCIONAL`.
  - `FuenteRubroKey` = `FUENTE_FINANCIAMIENTO|RUBRO`.
  - `CUI_KEY` = `PRODUCTO_PROYECTO` (7 dígitos) si `TIPO_ACT_PROY = "PROYECTO"`; si no, `"SIN_CUI"`.
- **Corte de datos:** setiembre de 2026 (`pCorteManual`). 2026 tiene datos de enero a setiembre.

## 1. Tablas y columnas visibles

### Dim_Calendario (tabla de fechas marcada)
| Columna | Tipo | Descripción | Origen |
|---|---|---|---|
| Fecha | Fecha | Día calendario, 2021-01-01 a 2027-12-31. Llave de la tabla de fechas | `CALENDAR` |
| Año | Entero | Año | `YEAR(Fecha)` |
| MesNombre | Texto | Ene … Dic (se ordena por MesNum) | `SWITCH(MONTH(Fecha))` |
| FechaMes | Fecha | Primer día del mes; eje continuo para el pronóstico | `DATE(Año, Mes, 1)` |
| Trimestre | Texto | T1 … T4 | `"T" & QUARTER(Fecha)` |
| Semestre | Texto | S1 o S2 | `MONTH(Fecha) <= 6` |
| Año Rótulo | Texto | Año para ejes y títulos; el año del corte, si está incompleto, sale como "2026 (ene–set)". Se ordena por Año | Año + mes de corte de `brz_Gasto_Ica` |

Jerarquía **Jerarquía Calendario**: Año → Trimestre → Mes (`MesNombre`).

### Dim_Entidad_UE (dimensión compartida: filtra gasto e ingreso)
| Columna | Tipo | Descripción | Origen |
|---|---|---|---|
| SEC_EJEC | Texto | Código de la unidad ejecutora (llave) | F1/F2 `SEC_EJEC` |
| UE_Nombre | Texto | Nombre de la UE en el año más reciente | F1 `EJECUTORA_NOMBRE` (si falta, F2) |
| Pliego_Nombre | Texto | Pliego presupuestal | F1 `PLIEGO_NOMBRE` |
| Sector_Nombre | Texto | Sector | F1 `SECTOR_NOMBRE` |
| NivelGobierno | Texto | R (regional) o M (local) | Primera letra de F1/F2 `NIVEL_GOBIERNO` |
| NivelGobierno_Nombre | Texto | Nombre del nivel de gobierno | F1 `NIVEL_GOBIERNO_NOMBRE` |
| TipoEntidad | Texto | "Gobierno Regional de Ica" o "Municipalidad" | `NivelGobierno = "R"` |

### Dim_Ubigeo (dimensión compartida)
| Columna | Tipo | Descripción | Origen |
|---|---|---|---|
| UBIGEO | Texto (6) | Código de departamento + provincia + distrito de la sede de la UE (llave) | Fórmula `fnUbigeo` en Power Query |
| Departamento | Texto | Departamento (ICA) | F1/F2 `DEPARTAMENTO_EJECUTORA_NOMBRE` |
| Provincia | Texto | Provincia | F1/F2 `PROVINCIA_EJECUTORA_NOMBRE` |
| Distrito | Texto | Distrito | F1/F2 `DISTRITO_EJECUTORA_NOMBRE` |

Jerarquía **Jerarquía Ubigeo**: Departamento → Provincia → Distrito.

### Dim_ClasificadorFuncional (solo filtra el gasto)
| Columna | Tipo | Descripción | Origen |
|---|---|---|---|
| FUNCION | Texto | Código de función (2 dígitos) | F1 `FUNCION` |
| FUNCION_NOMBRE | Texto | Nombre de la función | F1 `FUNCION_NOMBRE` |
| DIVISION_NOMBRE | Texto | División funcional | F1 `DIVISION_FUNCIONAL_NOMBRE` |
| GRUPO_NOMBRE | Texto | Grupo funcional | F1 `GRUPO_FUNCIONAL_NOMBRE` |
| EsFuncionSocial | Verdadero/Falso | Saneamiento (18), Salud (20), Educación (22) o Protección social (23). Se usa en el KPI K4 | `FUNCION IN {18, 20, 22, 23}` |

Jerarquía **Jerarquía Funcional**: Función (`FUNCION_NOMBRE`) → División (`DIVISION_NOMBRE`) → Grupo (`GRUPO_NOMBRE`).

### Dim_FuenteRubro (dimensión compartida)
| Columna | Tipo | Descripción | Origen |
|---|---|---|---|
| FUENTE | Texto | Código de la fuente de financiamiento | F1/F2 `FUENTE_FINANCIAMIENTO` |
| FUENTE_NOMBRE | Texto | Nombre de la fuente | F1/F2 `FUENTE_FINANCIAMIENTO_NOMBRE` |
| RUBRO | Texto | Código del rubro (2 dígitos) | F1/F2 `RUBRO` |
| RUBRO_NOMBRE | Texto | Nombre del rubro | F1/F2 `RUBRO_NOMBRE` |
| GrupoRecurso | Texto | 00 Recursos ordinarios · 07 FONCOMUN · 08 Impuestos municipales · 09 Recursos directamente recaudados · 15 FONCOR · 18 Canon, sobrecanon, regalías y participaciones · el resto, Otros | `SWITCH(RUBRO)` (D5) |
| EsTransferencia | Verdadero/Falso | FONCOMUN, FONCOR o Canon (pregunta P5) | `RUBRO IN {07, 15, 18}` (D5) |

### Dim_Proyecto (solo filtra el gasto)
| Columna | Tipo | Descripción | Origen |
|---|---|---|---|
| CUI_KEY | Texto (7) | Código Único de Inversiones; "SIN_CUI" agrupa las actividades (llave) | F1 `PRODUCTO_PROYECTO` |
| EsProyecto | Verdadero/Falso | Falso solo para "SIN_CUI" | `CUI_KEY <> "SIN_CUI"` |
| NombreInversion | Texto | Nombre según el último archivo de F3 en que aparece el CUI; si no, según F1 | F3 `PRODUCTO_PROYECTO_NOMBRE` / F1 `PRODUCTO_PROYECTO_NOMBRE` |
| AnioUltimoReporte | Entero | Año del último archivo de F3 en que aparece el CUI | `MAX(Anio)` de F3 por CUI |
| CostoActualizado | Decimal (S/) | Costo actualizado de la inversión. No se suma entre filas del mismo CUI | F3 `COSTO_ACTUAL`, **MAX** por CUI en su último archivo (D4) |
| DevengadoAcumulado | Decimal (S/) | Ejecución histórica acumulada del proyecto | F3 `MONTO_EJECUCION_TOTAL`, **suma** de las filas del CUI en su último archivo (D4) |
| AvanceFinancieroAcum | Decimal (%) | Avance financiero del proyecto | `DevengadoAcumulado / CostoActualizado` |
| BrechaCostoDevengado | Decimal (S/) | Lo que falta ejecutar (pregunta P4) | `CostoActualizado − DevengadoAcumulado` |
| RangoCosto | Texto | < S/ 1 M · 1–10 M · 10–50 M · ≥ 50 M · Sin dato | `SWITCH` sobre CostoActualizado |

### Fact_GastoDevengado y Fact_IngresoRecaudado
Todas sus columnas están **ocultas**. Para los visuales se usan las medidas de `_Medidas`. Cada hecho es una copia de su `brz_*` con solo las llaves y los montos.

| Tabla | Columna (oculta) | Tipo | Descripción | Origen |
|---|---|---|---|---|
| Fact_GastoDevengado | Fecha | Fecha | Mes de ejecución. En el marco anual: diciembre, o setiembre en 2026 | Power Query (unpivot) |
| Fact_GastoDevengado | SEC_EJEC · UBIGEO · ClasifFuncKey · FuenteRubroKey · CUI_KEY | Texto | Llaves hacia las dimensiones | `brz_Gasto_Ica` |
| Fact_GastoDevengado | TipoRegistro | Texto | "Ejecución" (mensual) o "Marco anual" (PIA/PIM) | Power Query |
| Fact_GastoDevengado | Devengado | Decimal (S/) | Devengado del mes (aditivo) | F1 `MONTO_DEVENGADO_ENERO … _DICIEMBRE` |
| Fact_GastoDevengado | PIA_Anual · PIM_Anual | Decimal (S/) | Presupuesto anual, una vez por clave y año (semiaditivo) | F1 `MONTO_PIA` · `MONTO_PIM` |
| Fact_IngresoRecaudado | Fecha · SEC_EJEC · UBIGEO · FuenteRubroKey | Fecha / Texto | Mes y llaves | `brz_Ingreso_Ica` |
| Fact_IngresoRecaudado | Recaudado | Decimal (S/) | Recaudado del mes (puede ser negativo por devoluciones) | F2 `MONTO_RECAUDADO_ENERO … _DICIEMBRE` |

### Columnas ocultas de las dimensiones
- `Dim_Calendario[MesNum]` y `Dim_Calendario[AñoMes]`: sirven para ordenar.
- `Dim_Entidad_UE[UBIGEO_UE]`: solo informativa; la relación con el ubigeo pasa por los hechos.
- `Dim_Ubigeo[CodProvincia]`.
- `Dim_ClasificadorFuncional[ClasifFuncKey]` y `Dim_FuenteRubro[FuenteRubroKey]`: llaves compuestas.

### Tablas de la predicción (Iteración 5; sin relaciones)

Los segmentadores no las filtran. Detalle en `fase4/CAMBIOS_ESPECIFICACION.md`.

| Tabla | Origen | Grano | Columnas |
|---|---|---|---|
| `Reg_Entrenamiento` | DAX (`modelo/tablas_calculadas.dax`); réplica en `scripts/fase4/reg_entrenamiento.py` | UE × mes hasta el corte, con devengado > 0 y PIM | SEC_EJEC, NivelGobierno (R/M), FechaMes, **Devengado (Y)**, Recaudado, Recaudado_t1 (mes anterior), PIM, PIA (solo robustez), RatioInversion (PIM de proyectos / PIM), FuncionPrincipal y FuentePrincipal (mayor PIM de la UE en el año), Mes ("01"…"12") |
| `Tab_Coeficientes` | DATATABLE desde `fase4/coeficientes_regresion.csv` | Una fila por coeficiente (27) | Variable, Tipo, Coeficiente, CambioPct (% de cambio del devengado), Magnitud (valor absoluto), Efecto |
| `Tab_Metricas` | DATATABLE desde `fase4/metricas_regresion.csv` | Métrica × conjunto (12) | Metrica (R2, MAE, RMSE, WAPE, R2 en log, Filas), Conjunto (Entrenamiento / Prueba), Valor |
| `Tab_Backtest_ETS` | DATATABLE desde `fase4/backtest_ets.csv` (lo completa el equipo) | Mes de prueba del ETS (3) | FechaMes (2026-07 a 2026-09), Pronostico (copiado de V1) |

## 2. Medidas (tabla `_Medidas`)

| Carpeta | Medida | Formato | Qué calcula |
|---|---|---|---|
| Base | Devengado Total | S/ | Suma del devengado |
| Base | PIM Vigente · PIA Inicial | S/ | Presupuesto anual. Es semiaditivo: cada mes muestra el monto del año completo |
| Base | % Avance Ejecución (K1) | % | Devengado acumulado del periodo / PIM |
| Base | Saldo Presupuestal | S/ | PIM − devengado acumulado |
| Tiempo | Devengado YTD | S/ | Acumulado del año; en blanco después del corte |
| Tiempo | Devengado PY (Año Anterior) | S/ | Mismo periodo del año anterior |
| Tiempo | Devengado SPLY YTD | S/ | Acumulado del año anterior hasta el mismo mes (limitado al corte) |
| Tiempo | Variación Interanual % (YoY) (K6) | % | YTD contra SPLY YTD |
| Tiempo | Promedio Móvil 3 Meses | S/ | Promedio de los últimos 3 meses con datos |
| Cruce | Recaudación Total | S/ | Suma del recaudado |
| Cruce | Ratio Cobertura Ingreso/Gasto | % | Recaudación / devengado. Queda en blanco si se filtra Función o Proyecto |
| Cruce | % Ejecución Proyectos de Inversión (K7) | % | Devengado de proyectos / PIM de proyectos |
| KPI | % Saldo No Ejecutado (K2) · % UE con Avance Bajo (K3) · % Gasto Social (K4) · % Devengado T4 (K5) · Cobertura Recaudación Propia (K8) | % | Valor de cada KPI que no estaba en la §4 |
| KPI | Meta K1 … Meta K8 | % | Meta de la §1.3 (K4 = 45 %, decisión D7) |
| KPI | Estado K1 … Estado K8 | 0 | 1 = cumple · 0 = alerta (a menos de 5 puntos de la meta) · −1 = no cumple |
| Visual | Color Estado K1 … K8 · Texto Estado K1 … K8 · Rótulo Estado K1 … K8 | Texto | Semáforo: color hexadecimal, "Cumple / Alerta / No cumple" y estado + meta para el título de las tarjetas |
| Visual | Título Periodo · Hallazgo Pág 1 … 4 | Texto | Periodo filtrado y frase dinámica de cada página |
| Visual | % Transferencias | % | Devengado con FONCOMUN, FONCOR y canon / devengado (P5) |
| Visual | Texto Corte · Hallazgo Pág 7 | Texto | Corte "2026-09" para la cabecera (A1-bis) y frase de la página 7 |
| Predicción | Real Backtest ETS | S/ | Devengado real de Ica (sin filtros) en los meses de `Tab_Backtest_ETS` |
| Predicción | MAPE Backtest ETS | % | Error porcentual medio del ETS en los 3 meses de prueba (vacío hasta copiar los pronósticos de V1) |
| Predicción | R² Prueba · R² Entrenamiento · WAPE Prueba · MAE Prueba · RMSE Prueba | 0.00 · % · S/ M | Métricas de la regresión, leídas de `Tab_Metricas` |
| Auxiliares (ocultas) | _Fecha Corte · _Devengado Acumulado Periodo | — | Fecha de corte común y numerador del avance |

La fórmula y la descripción de cada medida están en `modelo/medidas.dax`. Las descripciones también se ven en Power BI al pasar el mouse sobre la medida.
