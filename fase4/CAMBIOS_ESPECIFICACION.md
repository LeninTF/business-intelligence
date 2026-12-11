# Cambios respecto de la especificación · Iteración 5 (predicción, §5)

Compara lo construido con `docs/Especificacion_Tecnica_TF_IN_Ica.md` §5 y anota lo que queda por verificar en Power BI.
`powerbi-report-author validate`: 0 errores y 1 aviso (el esquema 3.4.0 de `report.json`, igual que antes).

## 1. Flujo

Paso 1. Datos y regresión, fuera de Power BI, con un solo comando:

```
powershell -ExecutionPolicy Bypass -File scripts\fase4\run.ps1
```

Ejecuta dos scripts:

| Script | Qué hace | Escribe en `fase4/` |
|---|---|---|
| `reg_entrenamiento.py` | Réplica de `Reg_Entrenamiento` con DuckDB desde `datos_ica/` | `reg_entrenamiento.csv`, `totales_esperados_pred.csv`, `serie_mensual.csv` |
| `regresion_devengado.py` | Regresión | `coeficientes_regresion.csv`, `metricas_regresion.csv`, `regresion_devengado.png`, `robustez_pia.csv`, `correlaciones_fuga.csv`, `ets_statsmodels.csv` |

Paso 2. Modelo: `python scripts/fase1/generar_tmdl.py`. Además de lo de antes, escribe `Tab_Coeficientes`,
`Tab_Metricas` y `Tab_Backtest_ETS` como DATATABLE desde los CSV de `fase4/`.

Paso 3. Informe: `python scripts/fase3/generar_informe.py`. Escribe la página 7, registra la imagen y copia el script de
Python dentro del visual.

Power BI debe estar cerrado en los pasos 2 y 3.

## 2. Diferencias con la especificación

| # | Especificación | Implementado | Motivo |
|---|---|---|---|
| 1 | §5.2.1: `Recaudado_t1 = CALCULATE([Recaudación Total], PREVIOUSMONTH(Dim_Calendario[Fecha]))` | `CALCULATE([Recaudación Total], Dim_Calendario[FechaMes] = EDATE(MesFila, -1))`, con el mes de la fila guardado en una variable | Los filtros de `CALCULATE` se evalúan **antes** de la transición de contexto: `PREVIOUSMONTH` no veía el mes de la fila y daba vacío. |
| 2 | §5.2.1: `RatioInversion = DIVIDE(…)` | `COALESCE(DIVIDE(…), 0)` | Las UE sin proyectos daban vacío y el script descarta las filas con X vacías. |
| 3 | §5.2.1: `Mes` = `MONTH(…)` (número) | Texto "01"…"12" | Es categórica (estacionalidad). Como número, *Influenciadores clave* la trataría como continua. El script la convierte igual. |
| 4 | §5.2.1: columnas de la tabla | Se agregó `PIA` | Para la prueba de robustez (PIM → PIA). No está entre las X del modelo principal. |
| 5 | §5.2.2: script en `docs/` | `scripts/fase4/regresion_devengado.py`, adaptado: lee `fase4/reg_entrenamiento.csv`, sin datos sintéticos. Métricas R², MAE, RMSE y WAPE en soles (más el R² en log) para entrenamiento y prueba. Además: robustez con PIA, correlaciones de fuga y contraste ETS con statsmodels | Lo pidió el prompt. Sin MAPE en la regresión: hay UE-mes con devengado muy pequeño. |
| 6 | §5.3: exportar la tabla desde Power BI y pegar los CSV con *Introducir datos* | La réplica DuckDB escribe el CSV y `generar_tmdl.py` escribe las tablas como DATATABLE | Se regeneran con un comando y quedan versionadas. `fase4/consultas_validacion_pred.dax` comprueba que Power BI y el CSV coinciden. |
| 7 | §5.1: `Tab_Backtest_ETS` con *Introducir datos* (FechaMes, Real, Pronostico) | DATATABLE desde `fase4/backtest_ets.csv` (FechaMes, Pronostico). Real = medida `Real Backtest ETS` (devengado de Ica sin filtros, con TREATAS) | El real no se copia a mano. El equipo solo copia los 3 pronósticos de V1 al CSV y regenera. |
| 8 | §5.1: V2 con longitud "12 + meses para cerrar 2026" | 15 (oct-2026 a dic-2027) | Corte 2026-09 (D2). |
| 9 | §5.1 y §5.3: pronóstico, influenciadores y regresión en las páginas 3 y 4 | Todo en la **página 7**, de 1280 × 1640 (se recorre hacia abajo). Sin segmentador de Año (`omitir`); Nivel, Provincia y Grupo sincronizados | D9 dejó la predicción para una página propia. Una sola página alta evita repartir el respaldo nativo y el visual de Python. |
| 10 | §5.3: árbol de descomposición de saldo en la página de causas | No se agregó | A4 lo reemplazó por la matriz de la página 2, que responde lo mismo (P1). |
| 11 | §5.3: visual de Python en una página aparte | En la misma página 7, al final | El respaldo nativo (barras, tarjetas, imagen, influenciadores) está arriba y siempre se ve. Si falta Python, solo el último visual muestra un aviso. |
| 12 | Configuración de la previsión en PBIR | El catálogo de `powerbi-report-author` muestra `forecast.transform` con tipo "unknown". Por eso primero se configuró a mano en V1 (11/12/2026) y después el generador copia **la forma exacta que guardó Desktop** (clave `pronostico: {longitud, omitir}`; Unit 7, IC 0.95, estacionalidad 12). | Regla: no adivinar propiedades PBIR. V2 no llegó a guardarse desde Desktop: usa la misma forma con 15 y 0 (por verificar en Power BI que se dibuje). `conservar` sigue disponible para otros objetos. |

## 3. Generadores

- **`generar_tmdl.py`:**
  - `TABLAS_CSV`: las tablas DATATABLE desde `fase4/`. Un CSV vacío en una celda se escribe `BLANK ()`.
  - Revisa también las referencias de `fase4/consultas_validacion_pred.dax`.
- **`generar_informe.py`:**
  - tipos nuevos: `card` (tarjeta clásica, A1-bis), `image`, `pythonVisual` y `keyDriversVisual`;
  - claves de visual: `eje_continuo`, `tamano_valor`, `conservar` y `pronostico`;
  - claves de página: `alto` y `omitir`;
  - las imágenes se registran en `RegisteredResources` con un hash en el nombre, igual que el tema.
- **`scripts/fase2/totales_esperados_modelo.py`:** la construcción de `bg`/`bi` pasó a la función `construir()`, que
  reutiliza la fase 4. `bg` tiene tres columnas más (nivel, nombre de función, nombre de fuente) y PIA. La fase 2 no
  cambia sus resultados.

## 4. Resultados (de los CSV)

| Indicador | Valor |
|---|---|
| Filas de `Reg_Entrenamiento` | 4,193 (61 UE, 69 meses) |
| Entrenamiento / prueba | 3,466 / 727 filas (prueba: 2025-10 a 2026-09) |
| R² prueba (soles) / WAPE prueba | **0.61 / 37.1 %** |
| R² entrenamiento / WAPE entrenamiento | 0.67 / 31.4 % |
| Robustez con PIA: R² prueba / WAPE prueba | 0.42 / 45.7 % |
| Correlación máxima de una X con Y | 0.91 (PIM en log) → ninguna sobre 0.95, sin alerta de fuga |
| Variables de mayor peso | Mes = diciembre (×6.1 frente a enero), PIM (elasticidad ≈ 0.99); recaudación ≈ 0 |
| Contraste ETS statsmodels: MAPE de la prueba de 3 meses | 20.1 % (solo referencia) |

El análisis completo está en `docs/analisis_prediccion.md`.

## 5. Por verificar en Power BI (no se pudo abrir Desktop)

- Que `Reg_Entrenamiento` dé 4,193 filas y las sumas de `fase4/totales_esperados_pred.csv`
  (`fase4/consultas_validacion_pred.dax`). Lo más delicado:
  - `FuncionPrincipal` y `FuentePrincipal` (TOPN con empates);
  - `Recaudado_t1` (EDATE).
- `DATATABLE` con `BLANK ()` en `Tab_Backtest_ETS`. Si Desktop no lo acepta, avisar: se cambia a una tabla construida
  con `{ … }`.
- **Visual de Python:** el script se guardó en `objects.script.source` con `provider = 'Python'`. El catálogo da
  `source` como "unknown". Si el visual sale sin script, pegarlo a mano (paso 8 de la guía) y enviar el `visual.json`
  guardado.
- **Imagen:** `image.sourceFile` con `ResourcePackageItem` (RegisteredResources, PackageType 1). Si no se ve,
  insertarla a mano (paso 7 de la guía) y enviar el `visual.json`.
- **Influenciadores clave:** con Analizar = suma de `Devengado` y Expandir por SEC_EJEC y FechaMes. Revisar que no pida
  cambiar el tipo de análisis.
- **Página alta** (1640 px) con `FitToWidth`.
- Que el segmentador de Año no aparezca y que Nivel, Provincia y Grupo se sincronicen.

## 6. Pendientes

- ~~Completar `fase4/backtest_ets.csv` con los 3 pronósticos de V1~~ (hecho el 11/12/2026: MAPE 13.6 %).
- ~~Completar los valores de V2 en `docs/analisis_prediccion.md`~~ (hecho: `fase4/ets_v2_powerbi.csv`; cierre 2026 S/ 4,684.2 M, 2027 S/ 5,124.7 M).
- ~~Fijar la previsión en el YAML~~ (hecho: clave `pronostico`). Verificar en Power BI que V2 dibuje los 15 meses.
- Antes de la sustentación: volver a descargar F1 y F2 (D2), ejecutar `scripts\fase4\run.ps1`, regenerar y actualizar los
  números de este documento y del análisis.
