# Cambios respecto de la especificación (§3 y §4) — Iteración 3: modelo y medidas

Fuentes versionadas del modelo (las únicas que se editan):
- `modelo/tablas_calculadas.dax`
- `modelo/relaciones.txt`
- `modelo/medidas.dax`
- `scripts/fase1/etl.pq` (Power Query)

Un solo comando regenera todo el modelo: `python scripts/fase1/generar_tmdl.py`, con **Power BI CERRADO**. Antes de escribir, el generador comprueba que cada `Tabla[Columna]` usada en el DAX exista y que cada `[Medida]` exista.

## 1. Tablas (§3.4)

| Tabla | Qué cambió | Por qué |
|---|---|---|
| Todas | Se crean como **tablas calculadas en TMDL**, no a mano en Power BI. La tabla `_Medidas` es `ROW("Medidas", 0)` con la columna oculta; la §4 la creaba con "Introducir datos". | Así se regeneran con un comando y quedan en git. |
| Dim_Calendario | Se marca como tabla de fechas en el TMDL (`dataCategory: Time` + `isKey` en Fecha). `MesNombre` se ordena por `MesNum`. `MesNum` y `AñoMes` quedan ocultas. | Lo pedía la §3.4 como paso manual. |
| Dim_Proyecto | Las claves son **solo los CUI del gasto** (`brz_Gasto_Ica[CUI_KEY]`, incluido `SIN_CUI`), sin unirlas con las de F3. Las filas de F3 se toman por CUI, sin filtrar por UE. `DevengadoAcumulado` = **suma** de `EJECUCION_TOTAL` del último archivo del CUI (antes `DEV_ACUM_ANT + DEVENGADO_ANIO`). | D4. Así salen los CUI de UE del Gobierno Nacional que traía F3. Como el costo es del proyecto completo, el acumulado también: si otra UE ejecuta parte del mismo CUI, su ejecución se suma. Resultado: 6 074 CUI, todos con datos en F3. |
| Dim_FuenteRubro | Grupo nuevo **"FONCOR"** (rubro 15). Columna nueva **EsTransferencia** (rubros 07, 15 y 18). | D5 (pregunta P5). |
| Dim_ClasificadorFuncional, Dim_FuenteRubro | Se mantienen los códigos de la §3.4; se comprobaron en `fase0/codigos_*.csv`. | Ya no hace falta "verificar los códigos en los datos". |
| Dim_ClasificadorFuncional, Dim_Proyecto | La llave se arma con `DISTINCT(SELECTCOLUMNS(brz_Gasto_Ica, "Llave", brz_Gasto_Ica[Llave]))` y no con `DISTINCT(brz_Gasto_Ica[Llave])`, como en las demás dimensiones. | Con `DISTINCT(columna)`, Power BI nombra la columna "brz_Gasto_Ica[Llave]" y la relación no carga: error *"Relationship … uses an invalid column ID"*, que vio el equipo al abrir el `.pbip`. Corregido en el commit `ba9d912`. |
| Hechos | Todas sus columnas están ocultas; los visuales usan medidas. | Pedido en T2. |
| Tipos | Los montos son decimales (`double`), no "decimal fijo". | Igual que las `brz_*` (Iteración 2). |
| Jerarquías | **No se crearon** (Año → Trimestre → Mes; Departamento → Provincia → Distrito; Función → División → Grupo). | No las pedía esta iteración. Se arman en minutos al hacer el tablero (Iteración 4). |

## 2. Relaciones (§3.1)

Son las 10 de la §3.1, sin cambios. No hay ninguna ambigua, así que ninguna quedó inactiva. Ver `docs/modelo_relaciones.md`.

## 3. Medidas (§4)

| Medida | Qué cambió | Por qué |
|---|---|---|
| Devengado YTD | Queda en BLANK si el contexto empieza después del corte (por ejemplo, octubre de 2026). | Sin esto, DATESYTD repetiría el acumulado de setiembre en octubre–diciembre como si fueran datos reales. |
| Saldo Presupuestal | Queda en BLANK después del corte. | Si no, mostraría el PIM completo como "saldo" en meses sin datos. |
| Variación Interanual % (YoY) | También exige que el YTD actual no esté en blanco. | Por lo mismo. |
| Formatos | Moneda `\S\/\ #,##0` (equivale a `"S/ "#,##0`); porcentajes `0.0 %`; estados `0`. | En TMDL, un valor que empieza con comillas se lee como texto entre comillas. El modelo sigue con la cultura en-US, así que el separador decimal será el que use la configuración regional de Power BI. **Por verificar en Power BI.** |
| Resto | Igual que en la §4. | — |

### Medidas de KPI agregadas

- **Valores nuevos:**
  - `% Saldo No Ejecutado` (K2)
  - `% UE con Avance Bajo` (K3)
  - `% Gasto Social` (K4)
  - `% Devengado T4` (K5)
  - `Cobertura Recaudación Propia` (K8)
- **Valores que ya existían:**
  - K1 = `% Avance Ejecución`
  - K6 = `Variación Interanual % (YoY)`
  - K7 = `% Ejecución Proyectos de Inversión`
- **Por cada KPI** se agregan `Meta Kx` y `Estado Kx`.

| KPI | Regla elegida | Motivo |
|---|---|---|
| Estado (todos) | 1 = cumple la meta. 0 = alerta: le faltan menos de **5 puntos porcentuales**. −1 = no cumple. En los KPI donde "menos es mejor" (K2, K3, K5) la regla se invierte. | La §1.3 no define la banda de alerta; se eligió la más simple. Se cambia en un solo número por medida. |
| Meta K1 | 40 % a junio y 90 % a diciembre. Entre esos meses la meta crece en línea recta según el último mes del contexto (por ejemplo, setiembre = 65 %); antes de junio, 40 % × mes / 6. Con varios años: 90 %. | La §1.3 da dos hitos, no una meta mensual. |
| Meta K2 | 1 − Meta K1: 10 % al cierre. | El saldo es el complemento del avance. |
| K3 | Solo cuenta las UE con PIM > 0. | Una UE sin PIM tiene avance en blanco, y DAX lo compararía como "< 70 %". |
| K5 | Solo años cerrados (antes del año del corte); usa filtros de columna en lugar de `ALLEXCEPT`. | La §1.3 dice "solo años cerrados". |
| Meta K7 | 80 % fijo. Es una meta "al cierre", así que en años en curso el estado se lee con cuidado. | La §1.3 no da un hito intermedio. |
| Meta K8 | Cobertura de 2021–2025 juntos (con los demás filtros del contexto) + 2 puntos. | "Línea base 2021–2025 + 2 pp" de la §1.3. |
| Meta K4 | 45 %. | D7. |

## 4. Validación

- `scripts/fase2/totales_esperados_modelo.py` reconstruye las `brz_*` desde `datos_ica/`. Usa la misma réplica del ETL de la Iteración 2 y le aplica las reglas del modelo.
- Además comprueba que el devengado por año sea igual al de `fase1/totales_esperados.csv`. Cuadra.
- Los resultados están en `fase2/totales_esperados_modelo.csv`.
- **Avance 2021–2025 = Fase 0** (78,2 %; 71,9 %; 77,4 %; 83,9 %; 84,5 %). En 2026 el avance es **62,4 %**, no el 77,7 % del reporte de la Fase 0, porque la Fase 0 llegaba a noviembre y el corte ahora es setiembre.

**Verificado en Power BI por el equipo, después de la corrección de `ba9d912`:**
1. El TMDL de las tablas calculadas, las medidas y las relaciones carga sin errores.
2. Las consultas de `fase2/consultas_validacion_modelo.dax` dan los valores del CSV.

**Nota sobre la prueba 5:** la fila de control `_Fecha Corte` sale como **46266**, que es el número de serie de la fecha 2026-09-01. Sale como número porque la consulta junta todas las filas en una sola columna y las demás filas son montos. La etiqueta de esa fila ya lo aclara (commit `7bfde09`).

## 5. Pendientes

### Iteración 4 (tablero)
- Páginas y visuales de la §1.2:
  - P1–P6;
  - tarjetas con `Estado Kx` y formato condicional (1 verde, 0 ámbar, −1 rojo);
  - el árbol de descomposición.
- Jerarquías de Calendario, Ubigeo y Función.
- Revisar las metas con la línea base 2021–2025 (lo recomienda la §1.3). Por ejemplo, K4 está en "alerta" desde 2023: 43–44 % frente a la meta de 45 %.
- Decidir si el tablero muestra 2026 como "ene–set" en los títulos.

### Iteración 5 (predicción, §5)
- `Reg_Entrenamiento` (UE × mes), script de regresión, `Tab_Coeficientes`, `Tab_Metricas` y `Tab_Backtest_ETS`.
- Pronóstico ETS con un **horizonte de 15 meses**, desde el corte (2026-09) hasta diciembre de 2027. `Dim_Calendario` ya llega a 2027-12-31.
- Recordatorio: Girado, Compromiso y Certificado **no** se usan como predictores.
