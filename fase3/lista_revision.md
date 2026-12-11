# Lista de revisión del tablero (Iteración 4 + correcciones A1–A14)

Cómo usarla: abre `project/TF_BI.pbip` en Power BI Desktop (después de regenerar el modelo y el informe), recorre las
páginas en orden y marca cada casilla cuando el visual muestre lo esperado.

- **Estado inicial:** los cuatro segmentadores sin selección (2021–2026, rediseño). Los valores de las páginas 1, 2, 4 y 5 son
  con **Año = 2026**: elegir 2026 antes de compararlos. Los de la página 3 son sin filtro de año.
- **Origen de los valores:** `fase2/totales_esperados_modelo.csv`, validado en Power BI en la Iteración 3. Lo que no
  está en el CSV dice "por verificar en Power BI". "Derivado" indica que el valor se calculó a partir del CSV.
- **Formato (A10):** punto decimal y coma de miles en todo el tablero, en las frases y en los visuales ("62.4 %",
  "S/ 1,647.0 millones"). Los visuales pueden escribir el porcentaje sin espacio ("62.4%").
- **Antes de revisar:** si cambió `scripts/fase1/etl.pq` (A13), pulsar **Inicio → Actualizar** una vez.

## Comprobaciones previas (sin abrir Power BI, ya hechas)
- [x] `powerbi-report-author validate project/TF_BI.Report`: 0 errores. Queda 1 aviso, porque el esquema 3.4.0 de `report.json` todavía no está publicado.
- [x] El generador comprobó que cada tabla, columna, medida y jerarquía existe en los `.tmdl`, y que los anchos fijos de las tablas caben en cada visual.
- [x] Ningún visual se sale del lienzo de 1280 × 720 y ninguno se superpone con otro; solo la franja de fondo de la cabecera queda debajo de otros visuales.

## Común a las páginas 1 a 5
- [ ] **Cabecera:** fondo azul, título en blanco, el periodo (`Título Periodo`: "2021–2026" sin selección, "Año 2026 (ene–set)" con 2026) y corte "2026-09" (`_Fecha Corte`). Por verificar en Power BI.
- [ ] **Segmentador Año:** sin selección al abrir y solo ofrece 2021–2026; los cuatro segmentadores dicen "Todos" (o "All" si Power BI está en inglés, ver A14).
- [ ] **Sincronización:** al cambiar el Año a 2025 en la página 1, las páginas 2 a 5 también muestran 2025 (Ver → Sincronizar segmentaciones).

## Página 1 · Resumen ejecutivo
- [ ] `hallazgo1`: "A setiembre de 2026 el avance es 62.4 %, 2.6 pp por debajo de la meta del mes (65.0 %). El devengado acumulado sube 26.1 % frente al mismo periodo de 2025." (derivado del CSV; la redacción exacta, por verificar)
- [ ] `k1`: **62.4 %** · título "Alerta · meta ≥ 65.0 %" en ámbar. Con Año = 2025: **84.5 %** · "Alerta · meta ≥ 90.0 %".
- [ ] `k2`: **37.6 %** (derivado: 1 − K1) · "Alerta · meta ≤ 35.0 %".
- [ ] `k3`: valor y estado por verificar en Power BI.
- [ ] `k4`: **43.4 %** · "Alerta · meta ≥ 45.0 %" (Estado K4 = 0 en el CSV).
- [ ] `k5`: muestra "—" y el título "No aplica (año en curso)". Sin filtro de Año (2021–2025): valor por verificar en Power BI.
- [ ] `k6`: **26.1 %** · "Cumple · meta ≥ +5.0 %" en verde.
- [ ] `k7`: **52.4 %** · "No cumple · meta ≥ 80.0 %" en rojo.
- [ ] `k8`: valor, meta y estado por verificar en Power BI.
- [ ] `avance_mes`: la línea Avance sube hasta **62.4 %** en Set; la Meta K1 llega a 65.0 % en Set. De octubre a diciembre no hay avance ni meta (A5).
- [ ] `avance_anual`: muestra los 6 años aunque el segmentador diga 2026. Valores: 2021 **78.2 %** · 2022 **71.9 %** · 2023 **77.4 %** · 2024 **83.9 %** · 2025 **84.5 %** · 2026 (ene–set) **62.4 %**. Meta 90 % en los años cerrados y 65 % en 2026.
- [ ] `ytd_sply`: en Set, Año seleccionado **S/ 3,224 M** y Año anterior **S/ 2,556 M**.
- [ ] `ue_riesgo`: solo UE con estado No cumple (avance < 60 %), de menor a mayor avance; avance en rojo. Número de filas por verificar en Power BI.

## Página 2 · Entidades y territorio
- [ ] `hallazgo2`: número de UE bajo 70 %, UE con menor avance y saldo sin ejecutar. Por verificar en Power BI. Saldo esperado ≈ **S/ 1,942 M** (derivado: PIM 5,166 M − devengado 3,224 M).
- [ ] `tabla_ue` (antes `matriz_ue`): total PIM **S/ 5,166 M**, devengado **S/ 3,224 M**, avance **62.4 %**. Avance y estado coloreados por fila.
- [ ] `tabla_ue` → clic derecho en una UE → **Obtener detalles → 5. Detalle de UE** abre la página 5 filtrada por esa UE.
- [ ] `barras_provincia`: una barra por provincia (5 provincias de Ica), de menor a mayor avance. Con "Rastrear agrupando datos" baja a distrito y al subir muestra ICA (62.4 %). Valores por verificar en Power BI.
- [ ] `jerarquia_ue` (antes `arbol`): total de devengado **S/ 3,224 M**; abre desplegada en Nivel de gobierno → Provincia → Unidad ejecutora.

## Página 3 · Fuentes y transferencias
Valores recalculados con DuckDB desde `datos_ica/`, sin filtro de año. Referencia visual: Frame 01 del prototipo de Figma.
- [ ] Barra de 44 px: título en blanco y dos píldoras ("Periodo: 2021–2026", "Corte (último mes cerrado): 2026-09") con el valor legible.
- [ ] Filtros en una línea, rótulo a la izquierda y lista completa (sin recorte).
- [ ] `transferencias`: **41.9 %** · "Sin meta definida". Con Año = 2026: **39.8 %**.
- [ ] `k8`: **124.0 %** · "Cumple · meta ≥ 123.2 %". Con Año = 2026: **139.7 %**.
- [ ] `k5`: **32.9 %** · "Cumple · meta ≤ 35.0 %". Con Año = 2026: "—" y "No aplica (año en curso)".
- [ ] Insignias `estado_k8` y `estado_k5`: píldora con fondo claro del mismo color que el texto.
- [ ] `composicion`: muestra los 6 años; tonos vecinos fáciles de distinguir; etiquetas solo en Canon (**18.6 · 39.4 · 35.8 · 32.6 · 32.4 · 31.4 %**) y Recursos ordinarios (**50.2 · 40.4 · 45.6 · 41.3 · 42.5 · 39.6 %**). Los colores coinciden con la leyenda escrita encima.
- [ ] `k8_anual`: **121.4 · 120.8 · 119.7 · 123.4 · 120.6 · 139.7 %**; 2026 en tono claro. **Escala:** la línea de meta (123.2 %) debe pasar casi por el borde de la columna 2024 y por encima de 2021, 2022, 2023 y 2025; si no, las dos escalas no coinciden.
- [ ] `k8_anual` y `k5_anual`: rótulo "Meta K8" / "Meta K5" al final de la línea, sin fondo ni línea guía.
- [ ] `recaudado_devengado`: líneas rectas con relleno tenue y los nombres al final. Picos: recaudado **S/ 5,261 M** (Ene) y **S/ 2,748 M** (Jul); devengado **S/ 2,534 M** (Dic). Con "Rastrear agrupando datos hacia arriba" pasa a trimestre y año.
- [ ] `k5_anual`: **34.4 · 35.1 · 36.9 · 29.6 · 29.9 %** y 2026 vacía; la meta (35 %) pasa por debajo del borde de 2022 y 2023 y por encima de 2021, 2024 y 2025.
- [ ] Al hacer clic en el fondo de una tarjeta, el valor no desaparece (orden de capas fijo).

## Página 4 · Gasto social e inversión
- [ ] `hallazgo4`: "El gasto social es el 43.4 % del devengado (meta 45.0 %: Alerta). Los proyectos de inversión ejecutan el 52.4 % de su PIM (meta 80.0 %: No cumple)."
- [ ] `k4_anual`: muestra los 6 años: **57.3 % · 47.9 % · 43.8 % · 44.5 % · 43.6 % · 43.4 %**, con la línea de meta en 45 %.
- [ ] `funcion`: barras de mayor a menor devengado (en millones); se puede bajar a división y grupo. Valores por verificar en Power BI.
- [ ] `k4` y `k7`: iguales a las tarjetas de la página 1 (**43.4 %** Alerta; **52.4 %** No cumple).
- [ ] `dispersion`: un punto por CUI con gasto en 2026; al cambiar Año o Provincia cambian los puntos. El subtítulo dice cuántos proyectos hay; el número, por verificar en Power BI.
- [ ] `brecha`: ordenada de mayor a menor brecha; solo proyectos (sin "SIN_CUI"). Valores por verificar en Power BI.

## Página 5 · Detalle de UE (oculta; solo con Obtener detalles)
- [ ] No aparece en la lista de páginas en modo lectura.
- [ ] Al llegar desde la página 2, el nombre de la UE se ve en la franja y los segmentadores conservan sus valores ("mantener todos los filtros").
- [ ] La franja dice "Unidad ejecutora: <nombre>". `serie_ue`, `fuente_ue` y `proyectos_ue` muestran solo esa UE. Valores por verificar en Power BI.
- [ ] El botón **← Atrás** (Ctrl + clic en Desktop) vuelve a la página de origen.

## Página 6 · Calidad de datos y notas
- [ ] Sin segmentadores. La cabecera muestra el título y el corte, sin el periodo.
- [ ] `qa_resumen`: una fila por fuente (F1, F2, F3) con el balance iniciales + ajustes − eliminados = finales; **Control = 0** en las tres. Valores por verificar en Power BI (ver `fase1/`).
- [ ] `qa_pii`: sin correos ni DNI (0 en ambas columnas).
- [ ] `notas`: fuente MEF, fecha de descarga 07/12/2026, corte 2026-09, exclusión del Gobierno Nacional (S/ 1,647 M), MANSURLA, Ley 29733 y la nota de proyectos acumulados.

## Accesibilidad
- [ ] Cada visual tiene texto alternativo (Formato → General → Texto alternativo).
- [ ] La tecla Tab recorre la página en este orden: cabecera, segmentadores, hallazgo y luego los visuales de arriba abajo y de izquierda a derecha.
- [ ] El estado de los KPI se lee como texto ("Cumple", "Alerta", "No cumple"), no solo como color.

## Correcciones A1–A14 (revisar después de regenerar y actualizar)

Pasos previos: Power BI cerrado → `python scripts/fase1/generar_tmdl.py` → `python scripts/fase3/generar_informe.py` →
abrir `project/TF_BI.pbip` → **Inicio → Actualizar** (por A13). Todo lo de esta sección está por verificar en Power BI.

- [x] ~~**A1 · Cabecera:** en las páginas 1 a 5 se lee, en blanco sobre la franja azul, "Periodo filtrado / Año 2026 (ene–set)" y "Corte de datos (último mes cerrado) / 2026-09". En la página 6 solo el corte. No hay recuadros blancos.~~ Falló en la revisión: ver A1-bis.
- [ ] **A2 · Conteos en 0:** Año = 2024 y Nivel = Gobiernos Regionales → la tarjeta K3 muestra un porcentaje (0.0 % si ninguna UE está bajo 70 %), no "Sin dato" ni "—". La frase de la página 2 empieza con un número ("0 de 17 UE…" o similar), nunca con "de". Probar también Año = 2026 sin filtros: ninguna frase de las páginas 1 a 4 tiene huecos ("el  del", "meta :").
- [ ] **A3 · Tabla de UE (página 2):** cada fila muestra PIM y devengado en soles con coma de miles; se ven las 6 columnas, incluida "Estado K1", sin barra de desplazamiento horizontal; la fila Total abajo.
- [x] ~~**A4 · Matriz nivel → provincia → UE (página 2):** al abrir la página ya se ven los tres niveles desplegados (Local y Regional, sus provincias y sus UE). Los botones + y − contraen y expanden. Si abre contraída: clic derecho → Expandir → Todo, guardar, y avisar (hay que copiar el estado al YAML).~~ Falló en la revisión: ver A4-bis.
- [ ] **A5 · Gráficos por año:** `avance_anual`, `k4_anual`, `k5_anual` y `k8_anual` muestran solo 2021–2026 (sin 2027). Columnas con etiqueta blanca dentro; la meta es una línea discontinua sin etiquetas ni marcadores; nada se superpone. `avance_anual`, `k4_anual` y `k5_anual` con eje de 0 % a 100 %; `avance_anual` ya no se ve plano. El segmentador de Año no ofrece 2027.
- [ ] **A6 · Subtítulos:** ningún visual muestra un subtítulo en inglés ("… and … by …"). Solo hay subtítulos en español en: UE que no cumplen K1, dispersión, brecha, proyectos de la UE y balance de calidad.
- [ ] **A7 · Líneas rectas:** `avance_mes`, `ytd_sply`, `recaudado_devengado`, `serie_ue` y la meta de los combinados unen los puntos con segmentos rectos.
- [ ] **A8 · Dispersión (página 4):** eje Y en % ("50.0%"), eje X en millones con escala logarítmica y títulos de eje en español; los puntos se reparten a lo ancho. Al pasar el mouse por un punto: CUI, Proyecto (nombre), costo, avance y devengado del periodo.
- [ ] **A9 · Textos completos:** los rótulos de las tarjetas ("K1 · Avance", "K3 · UE < 70 %", "K5 · Gasto en T4"…) y sus títulos de estado se leen enteros; la frase de la página 3 se lee completa (uno o dos renglones).
- [ ] **A10 · Decimales:** frases y visuales con punto decimal y coma de miles: hallazgo 1 "62.4 %", tarjeta K1 "62.4%", hallazgo 2 "S/ 1,942.x millones", nota del Gobierno Nacional "S/ 1,647.0 millones", títulos de tarjeta "meta ≥ 65.0 %".
- [ ] **A11 · Tablas vacías:** elegir filtros con los que ninguna UE quede bajo la meta (por ejemplo, Año = 2025 y una sola provincia; probar hasta que no queden filas) → la tabla de UE en riesgo queda sin filas y su subtítulo dice "Ninguna UE por debajo de la meta en el periodo filtrado". Con un filtro sin proyectos, las tablas de proyectos dicen "Ningún proyecto de inversión con gasto en el periodo filtrado".
- [ ] **A12 · Detalle de UE:** (1) en modo lectura la página 5 no aparece en la lista de páginas; (2) abrirla directamente (pestaña en Desktop): la franja dice "Llegue aquí con clic derecho → Obtener detalles sobre una UE…" y los tres visuales están vacíos, sin totales; (3) desde la tabla de UE de la página 2, Obtener detalles en una UE: los tres visuales muestran solo esa UE (comparar su devengado con la fila de la tabla).
- [ ] **A13 · Balance de calidad (página 6):** tres filas (F1, F2, F3). En cada una, Iniciales + Ajustes − (los cinco eliminados) = Finales y **Control = 0**. Los conteos llevan coma de miles. F1 ya no muestra "eliminados" mayores que "iniciales" en una sola columna: los montos en cero se ven aparte y el unpivot como ajuste positivo.
- [ ] **A14 · Textos en inglés:** con Power BI en inglés, "All" y "Filter" siguen; con los pasos de `docs/guia_tablero.md` (idioma de la aplicación = Español) pasan a "Todos"/"Filtro" y el punto decimal se mantiene. Ningún monto muestra "bn".

## Segunda revisión: A1-bis, A4-bis y menores (después de regenerar)

- [ ] **A1-bis · Cabecera (páginas 1 a 7):** no hay recuadros blancos. Sobre la franja azul se lee en gris claro "Periodo filtrado" con el valor en blanco ("Año 2026 (ene–set)") y "Corte de datos (último mes cerrado)" con "2026-09". En la página 6 solo el corte. Ahora es una tarjeta clásica: el valor va arriba y la etiqueta debajo, centrados.
- [ ] **A4-bis · Matriz (página 2):** al abrir la página, sin tocar nada, se ven Gobiernos Locales y Regionales, sus provincias y sus UE. Las tres columnas de valores (Devengado, PIM, Avance) tienen el mismo ancho y la de nombres es más ancha. Si abre contraída: clic derecho → Expandir → Todo, guardar y enviar el `visual.json` de `entidades/visuals/jerarquia_ue`.
- [ ] **Ícono de filtros:** al pasar el mouse por las tablas y la matriz (páginas 1, 2, 4, 5, 6 y 7), la cabecera del visual ya no muestra el ícono de embudo ("Filter"). Se ve en modo lectura o en el servicio; en Desktop, en modo edición, puede seguir apareciendo.
- [ ] **Estado K1 (tabla de UE, página 2):** "No cumple" cabe en un renglón.

## Página 7 · Predicción 2026–2027 (Iteración 5)

Antes: Python configurado (*Archivo → Opciones → Scripts de Python*) (la previsión de V1 y V2 ya la escribe el generador;
si no aparece, pasos manuales en `docs/guia_tablero.md`, página 7). Valores esperados: `fase4/totales_esperados_pred.csv` y
`fase4/metricas_regresion.csv`.

- [ ] **Página y cabecera:** la página se recorre hacia abajo (1280 × 1640, ajustada al ancho). Misma cabecera azul que las otras páginas (A1-bis).
- [ ] **Segmentadores:** no hay segmentador de Año: en su lugar, el aviso "Sin filtro de Año". Nivel, Provincia y Grupo muestran lo mismo que en la página 1; al cambiar Nivel en la página 1, aquí también cambia.
- [ ] **Frase (`hallazgo7`), en un solo renglón:** "Regresión: R² 60.6 % y WAPE 37.1 % en los 12 meses de prueba; pesan más «Mes: 12» y «PIM del año». Pronóstico ETS: MAPE 13.6 % en jul–set 2026."
- [ ] **V1:** línea del devengado mensual de 2021-01 a 2026-09 en millones, con eje de fechas continuo. La previsión (longitud 3, omitir 3, estacionalidad 12, IC 95 %) ya viene del generador: la línea de pronóstico empieza en jul-2026 con su banda sombreada.
- [ ] **Tabla de la prueba:** 3 filas (2026-07, 2026-08, 2026-09). Real: **S/ 365,117,415 · S/ 496,004,243 · S/ 327,830,057**. Pronóstico: **S/ 341,201,629 · S/ 343,357,273 · S/ 339,434,262**.
- [ ] **Tarjeta MAPE:** **13.6 %** (6.6 %, 30.8 % y 3.5 % en jul, ago y set). Como referencia, el ETS de statsmodels dio 20.1 %.
- [ ] **V2:** pronóstico de oct-2026 a dic-2027 (15 meses) con banda del 95 %, pico en diciembre de 2026 y de 2027. Con Nivel = Gobiernos Regionales, el pronóstico cambia (solo GORE).
- [ ] **Nota:** un renglón: "Regresión: muestra asociaciones, no prueba causalidad…".
- [ ] **Coeficientes:** 27 barras, de mayor a menor peso. Arriba "Mes: 12" (1.810) y "PIM del año" (1.423). En rojo (reduce), entre otras, "Función: ORDEN PUBLICO Y SEGURIDAD" (−0.285) y "Ratio de inversión" (−0.168). Al pasar el mouse por "Mes: 12": cambio del devengado **511.0 %**.
- [ ] **Tarjetas:** R² prueba **0.61** · WAPE prueba **37.1 %** · MAE prueba **S/ 2.20 M** (completo, sin "…") · R² entrenamiento **0.67**.
- [ ] **Influenciadores clave:** muestra influenciadores del devengado (se espera PIM alto y Mes = 12 entre los primeros). Si dice que no hay suficientes datos o pide otro tipo de análisis, anotar el mensaje.
- [ ] **Imagen:** la figura de 3 paneles (coeficientes, real vs. predicho, serie mensual) con el título "R² prueba = 0.61 · WAPE prueba = 37.1 %…".
- [ ] **Visual de Python (PC con Python):** dibuja la misma figura que la imagen y con los mismos números. No cambia con los segmentadores.
- [ ] **PC sin Python:** ver `fase4/PRUEBA_SIN_PYTHON.md`. Solo el visual de Python muestra un aviso; todo lo demás se ve.
- [ ] **Validaciones:** las 5 consultas de `fase4/consultas_validacion_pred.dax` dan lo mismo que `fase4/totales_esperados_pred.csv` (4,193 filas; suma de devengado S/ 18,584,670,608.92).
- [ ] **Accesibilidad:** cada visual nuevo tiene texto alternativo; la tecla Tab recorre de arriba abajo.
