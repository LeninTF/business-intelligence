# Análisis de la predicción · Devengado de la Región Ica 2026–2027

Criterio 6 de la rúbrica (análisis, 3 puntos). Página 7 del tablero, "Predicción 2026–2027".

- **Datos:** devengado mensual de las unidades ejecutoras (UE) de Ica, niveles Regional (R) y Local (M). Va de 2021-01
  a 2026-09 (corte D2): 69 meses.
- **De dónde sale cada número:**
  - regresión: `fase4/coeficientes_regresion.csv`, `fase4/metricas_regresion.csv`, `fase4/robustez_pia.csv` y
    `fase4/correlaciones_fuga.csv`, que escribe `scripts/fase4/regresion_devengado.py`;
  - serie histórica: `fase4/serie_mensual.csv`, igual a `[Devengado Total]` por mes;
  - pronóstico ETS: solo existe dentro de Power BI (visuales V1 y V2). Los 3 valores de V1 se copiaron el 11/12/2026 a
    `fase4/backtest_ets.csv` y los 15 de V2 (con sus límites) a `fase4/ets_v2_powerbi.csv`.
- **Cómo leer los valores del ETS en Power BI:**
  1. Abrir la página 7 sin filtros en Nivel, Provincia y Grupo.
  2. Pasar el mouse por cada mes pronosticado de V2 (oct-2026 a dic-2027). La descripción emergente muestra el valor
     pronosticado y los límites superior e inferior del IC 95 %.
  3. Anotar los 15 meses en una hoja y sumar:
     - **cierre de 2026** = devengado real ene–set (S/ 3,224.1 M) + pronóstico de oct, nov y dic;
     - **2027** = suma de los 12 meses de 2027.
  4. Para el intervalo del total, sumar los límites inferiores y los superiores de esos meses. Ese rango es
     **conservador**: es más ancho que el verdadero IC 95 % de la suma, porque supone que todos los meses fallan hacia el
     mismo lado.

---

## 1. Qué muestra el pronóstico (ETS nativo, P2)

**Contexto histórico** (`fase4/serie_mensual.csv`, en millones de soles):

| Año | Devengado anual | Ene–set | Oct–dic | Diciembre | Peso de diciembre |
|---|---|---|---|---|---|
| 2021 | 2,102.7 | 1,379.0 | 723.7 | 392.0 | 18.6 % |
| 2022 | 2,732.2 | 1,772.4 | 959.8 | 463.9 | 17.0 % |
| 2023 | 3,315.1 | 2,090.9 | 1,224.1 | 679.6 | 20.5 % |
| 2024 | 3,561.7 | 2,506.3 | 1,055.4 | 489.8 | 13.8 % |
| 2025 | 3,644.2 | 2,556.1 | 1,088.2 | 509.1 | 14.0 % |
| 2026 | — | **3,224.1** | (pronóstico) | (pronóstico) | — |

- El gasto crece todos los años, pero cada vez menos: +30 % en 2022 y solo +2 % en 2025.
- En 2026 el acumulado ene–set ya sube 26.1 % frente a ene–set de 2025, igual que K6 en la página 1.
- Diciembre siempre es el mes más alto: entre 14 % y 21 % del año en un solo mes.

**Pronóstico del tablero (visual V2: 15 meses, estacionalidad 12, IC 95 %):**

| Periodo | Pronóstico | IC 95 % (conservador) |
|---|---|---|
| Oct–dic 2026 | S/ 1,460.1 M | S/ 1,198.1 M – S/ 1,722.1 M |
| **Cierre 2026** (3,224.1 real + oct–dic) | **S/ 4,684.2 M** | S/ 4,422.2 M – S/ 4,946.2 M |
| Diciembre 2026 | S/ 675.5 M | S/ 585.6 M – S/ 765.4 M |
| **Total 2027** | **S/ 5,124.7 M** | S/ 3,867.1 M – S/ 6,382.3 M |
| Diciembre 2027 (pico esperado) | S/ 711.9 M (711,851,342) | S/ 595.4 M – S/ 828.3 M |

**Cómo leerlo:**
- Cierre de 2026: S/ 4,684.2 M, **28.5 % más** que 2025 (S/ 3,644.2 M), en línea con K6 (+26.1 % ene–set).
- 2027: S/ 5,124.7 M, 9.4 % más que el cierre pronosticado de 2026. Diciembre de 2027 pesa 13.9 % del año.
- Los meses de 2027 van de S/ 296.6 M (enero, el más bajo) a S/ 711.9 M (diciembre).
- Frente a `statsmodels`: cierre 2026 de 4,684.2 contra 4,536.9 M (+3 %) y 2027 de 5,124.7 contra 5,170.3 M (−1 %).
- V2 repite el patrón de siempre: meses parejos y un salto en diciembre.
- El intervalo se abre conforme se aleja del corte. Por eso un valor de fines de 2027 es mucho menos seguro que uno de
  octubre de 2026.
- Para la sustentación sirve comparar el cierre de 2026 pronosticado con los cierres de 2024 y 2025 (S/ 3,561.7 M y
  S/ 3,644.2 M). Queda por encima, así que el pronóstico confirma lo que dice K6: 2026 va más rápido que los años anteriores.

**Contraste fuera de Power BI (solo referencia; no está en el tablero).** Se corrió un ETS de `statsmodels` (error,
tendencia y estacionalidad aditivos, estacionalidad 12) sobre la misma serie (`fase4/ets_statsmodels.csv`). Da:
- cierre de 2026 ≈ S/ 4,536.9 M (3,224.1 real + 1,312.8 de oct–dic);
- 2027 ≈ S/ 5,170.3 M, con un pico en diciembre de 2027 de S/ 647.1 M.

El ETS de Power BI no es exactamente este modelo, así que sus cifras pueden diferir. En diciembre de 2027, V2 da S/ 711.9 M
frente a S/ 647.1 M de `statsmodels` (+10 %), dentro de su IC 95 %: el mismo orden de magnitud. El contraste solo sirve para
comprobar que el orden de magnitud de V2 es razonable.

## 2. Qué tan bueno fue en la prueba

**Pronóstico ETS (V1: oculta jul, ago y set de 2026 y los vuelve a predecir):**

| Mes | Real (S/) | Pronóstico V1 (S/) | Error |
|---|---|---|---|
| 2026-07 | 365,117,414.74 | 341,201,629 | −23,915,786 (6.6 %) |
| 2026-08 | 496,004,243.40 | 343,357,273 | −152,646,970 (30.8 %) |
| 2026-09 | 327,830,057.20 | 339,434,262 | +11,604,205 (3.5 %) |
| **MAPE** | | | **13.6 %** |

- Los valores reales salen de la medida `Real Backtest ETS` y de `fase4/totales_esperados_pred.csv` (prueba 4).
- Los pronósticos son la línea "Forecast 1" de V1 (descripción emergente, Ica sin filtros), copiados en
  `fase4/backtest_ets.csv`. La tarjeta `MAPE Backtest ETS` debe mostrar 13.6 % (por verificar en Power BI).
- El ETS de Power BI pronosticó casi plano (≈ S/ 340 M cada mes). Acertó julio y setiembre, pero no el salto de agosto,
  que concentra casi todo el error.
- Aquí sí se puede usar el MAPE, porque el devengado mensual de toda Ica nunca es 0.
- Como referencia, el ETS de `statsmodels` tuvo un MAPE de **20.1 %** en esos mismos 3 meses:
  - pronosticó 445.0, 405.0 y 393.9 millones;
  - los reales fueron 365.1, 496.0 y 327.8 millones.

  Agosto de 2026 fue un mes atípico, alto para un mes que no es diciembre, y ningún modelo univariado lo anticipa.

**Regresión lineal multivariable** (`fase4/metricas_regresion.csv`):
- Grano: UE × mes, 4,193 filas.
- Entrenamiento: 2021-01 a 2025-09, 3,466 filas.
- Prueba: 2025-10 a 2026-09 (los últimos 12 meses), 727 filas.

| Métrica (en soles) | Entrenamiento | Prueba |
|---|---|---|
| R² | 0.67 | **0.61** |
| WAPE (error absoluto / devengado real) | 31.4 % | **37.1 %** |
| MAE (por UE y mes) | S/ 1.29 M | S/ 2.20 M |
| RMSE (por UE y mes) | S/ 4.08 M | S/ 7.01 M |
| R² en escala logarítmica (la que ajusta el modelo) | 0.90 | 0.89 |

- **En palabras simples:**
  - En meses que el modelo no vio, explica el 61 % de las diferencias de devengado entre UE y meses.
  - Su error total equivale al 37 % del devengado real.
  - Se usa WAPE y no MAPE porque hay UE-mes con devengado muy pequeño, en los que un error en soles chico da un
    porcentaje enorme.
- **Dónde falla:**
  - Subestima los meses muy grandes, sobre todo de las UE grandes del GORE (gráfico "real vs. predicho").
  - En la suma regional queda por debajo de lo real en 2026 (gráfico de la serie): el salto de 2026 (+26 %) es mayor que
    lo que explican el PIM y la estacionalidad de años anteriores.
- **Sin fuga de información:** ninguna X tiene correlación con Y mayor de 0.95 (`fase4/correlaciones_fuga.csv`).
  - La más alta es el PIM en escala log (0.91), que mide el tamaño de la UE.
  - Girado, Compromiso y Certificado no se usan.

## 3. Qué variables pesan más y qué significan para la gestión

El modelo trabaja en escala logarítmica: cada coeficiente se lee como un **cambio porcentual** del devengado mensual
(`CambioPct` en `Tab_Coeficientes`). Las categorías se comparan con una base:
- Mes: enero;
- Función: Agropecuaria;
- Fuente: Donaciones y transferencias;
- Nivel: Local.

| Variable | Coeficiente | Efecto en el devengado mensual | Lectura para la gestión |
|---|---|---|---|
| Mes: diciembre | 1.81 | **×6.1 (+511 %) frente a enero** | La variable que más pesa. El "gasto de fin de año" es estructural (K5, P2). |
| PIM del año | 1.42 | +315 % por cada desviación (PIM ×4.2). Elasticidad ≈ **0.99** | Si el PIM de una UE se duplica, su devengado mensual casi se duplica. El tamaño del presupuesto manda. |
| Meses de feb a nov | 0.60 a 1.09 | +83 % (febrero) a +196 % (noviembre) frente a enero | Enero es el mes más lento: el año arranca tarde. Noviembre ya anticipa el cierre. |
| Función: Educación / Salud | 0.47 / 0.41 | +59 % / +50 % frente a Agropecuaria | Las UE cuyo PIM se concentra en funciones sociales devengan más cada mes: planillas y bienes con flujo regular. |
| Función: Orden público y seguridad | −0.28 | −25 % | Ejecución más lenta. |
| Fuente principal: Recursos ordinarios | −0.20 | −18 % frente a Donaciones y transferencias | |
| Ratio de inversión | −0.17 | −15 % por cada 29 puntos más de PIM en proyectos | Cuanto más del presupuesto está en proyectos, más lenta es la ejecución mensual (lo mismo que muestra K7). |
| Nivel: Regional | 0.11 | +12 % frente a Local | Ya controlando por tamaño, el GORE devenga un poco más por sol de PIM. |
| Recaudado del mes | 0.018 | +1.8 % por desviación (recaudado ×19). Elasticidad ≈ **0.006** | Prácticamente nulo. |
| Recaudado del mes anterior | 0.013 | +1.3 % por desviación (×30). Elasticidad ≈ **0.004** | Prácticamente nulo. |

**Respuesta a P3.** Controlando por PIM, función, fuente, nivel de gobierno y mes, la recaudación del mes y la del mes
anterior **casi no explican** el devengado mensual de las UE de Ica:
- duplicar la recaudación se asocia con menos de 1 % más de devengado;
- el gasto lo marcan el tamaño del presupuesto y el calendario.

Esto coincide con la página 3: cerca del 40 % del gasto viene de transferencias (FONCOMUN, FONCOR y canon), no de lo
que cada UE recauda.

## 4. PIM frente a PIA (prueba de robustez)

El PIM incluye modificaciones que se aprueban durante el año, algunas posteriores al mes que se predice. El PIA se
conoce desde enero, así que con él el modelo es estrictamente "ex ante" (`fase4/robustez_pia.csv`):

| Modelo | R² entrenamiento | R² prueba | WAPE prueba | MAE prueba |
|---|---|---|---|---|
| Con PIM (principal) | 0.67 | **0.61** | **37.1 %** | S/ 2.20 M |
| Con PIA (robustez) | 0.61 | 0.42 | 45.7 % | S/ 2.71 M |

- Con el PIA el modelo pierde 19 puntos de R² en la prueba, pero todavía explica el 42 %. La conclusión se mantiene:
  pesan el tamaño del presupuesto y el mes, y la recaudación casi nada.
- La diferencia indica cuánto de la capacidad de predicción viene de las **modificaciones presupuestarias**
  (créditos suplementarios, transferencias de partidas) que se suman al PIA durante el año.
- En Ica esas modificaciones son grandes: en la tabla de entrenamiento, el PIM suma S/ 278.0 mil millones frente a
  S/ 178.1 mil millones de PIA, un 56 % más (UE-mes).
- Para planificar en enero conviene el modelo con PIA. Para explicar lo ejecutado, el modelo con PIM.

## 5. Limitaciones

- **Estacionalidad de diciembre.** El pico de diciembre es grande y su tamaño varía mucho de un año a otro (14 % a 21 %
  del año). El ETS lo repite como un promedio. Un diciembre atípico, como el de 2023, cae fuera de lo esperado. El IC
  95 % de diciembre es el más ancho.
- **2026 está incompleto.**
  - La serie termina en set-2026.
  - El cierre de 2026 combina 9 meses reales con 3 pronosticados, justo los de mayor gasto.
  - La prueba de la regresión incluye 9 meses de 2026, un año que crece más rápido que los anteriores; por eso el R² de
    prueba (0.61) es menor que el de entrenamiento (0.67).
- **El MEF actualiza los datos.**
  - Los montos de meses recientes pueden cambiar en descargas posteriores (regularizaciones, anulaciones).
  - Antes de la sustentación conviene volver a descargar F1 y F2 (D2, D8), regenerar todo y actualizar las cifras
    marcadas.
- **La regresión no es causal.** Mide asociaciones entre UE y meses. Que el PIM "pese" no significa que aumentar el PIM
  haga gastar más: las UE grandes tienen PIM grande y gasto grande a la vez. La nota de la página 7 lo dice.
- **Exclusión del Gobierno Nacional.** Ministerios y programas nacionales también gastan en Ica (S/ 1,647.0 M entre
  2021 y 2026) y no están en la serie. El pronóstico es del gasto regional y municipal, no del gasto público total en Ica.
- **El pronóstico es univariado.** El ETS solo mira la historia del devengado. No sabe de cambios de gestión (las nuevas
  autoridades de 2027), normas ni transferencias extraordinarias. Además se recalcula con los segmentadores: con
  Nivel = Regional se obtiene el pronóstico del GORE.
- **Grano de la regresión.** No entran los UE-mes sin PIM ni con devengado ≤ 0 (2 reversiones, −S/ 4.7 M). Las UE muy
  pequeñas tienen errores relativos grandes, por eso se informa WAPE.

## 6. Recomendaciones para el GORE Ica y las municipalidades

1. **Programar el gasto mensual para bajar el pico de diciembre** (K5, P2).
   - Diciembre multiplica por 6 el devengado de enero y el ETS proyecta otro pico en diciembre de 2027.
   - El GORE y las municipalidades deberían fijar en enero una programación mensual de devengado (certificaciones y
     contratos desde el primer trimestre) y revisarla cada mes contra la banda de V2.
   - Meta: K5 ≤ 35 %.
2. **Incorporar las modificaciones presupuestarias en el primer semestre** (K1, K2, P3).
   - El PIM es el factor numérico que más pesa, y la brecha PIM–PIA (56 %) muestra que gran parte del presupuesto llega
     tarde.
   - Los saldos de balance y los créditos suplementarios incorporados en el segundo semestre inflan el PIM cuando ya no
     hay tiempo de ejecutarlo: baja K1 y sube K2.
   - Gestionarlos antes de junio da meses de ejecución.
3. **Seguimiento mensual de la cartera de inversiones** (K7, P4).
   - El ratio de inversión resta 15 % de devengado mensual por cada 29 puntos de PIM en proyectos, y K7 está en "no
     cumple" (52.4 %).
   - La OPMI y las unidades de obras deberían revisar cada mes los proyectos con mayor brecha (página 4) y reprogramar
     los que no avanzan.
4. **No esperar que más recaudación propia se traduzca en más gasto** (K8, P5).
   - La recaudación del mes y la del mes anterior casi no mueven el devengado.
   - Para las municipalidades, que dependen del canon y del FONCOMUN, la planificación debe seguir el calendario de esas
     transferencias.
   - La recaudación propia (K8) sirve sobre todo para ganar autonomía, no para acelerar la ejecución.
5. **Usar el pronóstico como alerta temprana** (P6, K1, K3).
   - Cada mes, comparar el devengado real con la banda del IC 95 % de V2.
   - Si un mes cae por debajo del límite inferior, la región va a cerrar por debajo de lo esperado.
   - Con los segmentadores de Nivel y Provincia se ubica dónde está el atraso, y con la tabla de UE de la página 2,
     quién.
