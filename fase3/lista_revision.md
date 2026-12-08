# Lista de revisión del tablero (Iteración 4)

Cómo usarla: abre `project/TF_BI.pbip` en Power BI Desktop (después de regenerar el modelo y el informe), recorre las
páginas en orden y marca cada casilla cuando el visual muestre lo esperado.

- **Estado inicial:** Año = 2026; Nivel de gobierno, Provincia y Grupo de recurso sin selección.
- **Origen de los valores:** `fase2/totales_esperados_modelo.csv`, validado en Power BI en la Iteración 3. Lo que no
  está en el CSV dice "por verificar en Power BI". "Derivado" indica que el valor se calculó a partir del CSV.
- **Formato:** las frases de hallazgo usan coma decimal ("62,4 %"). Los visuales muestran el número con el formato
  regional de tu Power BI (puede salir "62.4%").

## Comprobaciones previas (sin abrir Power BI, ya hechas)
- [x] `powerbi-report-author validate project/TF_BI.Report`: 0 errores. Queda 1 aviso, porque el esquema 3.4.0 de `report.json` todavía no está publicado.
- [x] El generador comprobó que cada tabla, columna, medida y jerarquía existe en los `.tmdl`.
- [x] Ningún visual se sale del lienzo de 1280 × 720 y ninguno se superpone con otro; solo la franja de fondo de la cabecera queda debajo de otros visuales.

## Común a las páginas 1 a 5
- [ ] **Cabecera:** fondo azul, título en blanco, "Año 2026 (ene–set)" (`Título Periodo`) y corte "2026-09" (`_Fecha Corte`). Por verificar en Power BI.
- [ ] **Segmentador Año:** muestra 2026 seleccionado; los otros tres segmentadores dicen "Todos".
- [ ] **Sincronización:** al cambiar el Año a 2025 en la página 1, las páginas 2 a 5 también muestran 2025 (Ver → Sincronizar segmentaciones).

## Página 1 · Resumen ejecutivo
- [ ] `hallazgo1`: "A setiembre de 2026 el avance es 62,4 %, 2,6 pp por debajo de la meta del mes (65,0 %). El devengado acumulado sube 26,1 % frente al mismo periodo de 2025." (derivado del CSV; la redacción exacta, por verificar)
- [ ] `k1`: **62,4 %** · título "Alerta · meta ≥ 65,0 %" en ámbar. Con Año = 2025: **84,5 %** · "Alerta · meta ≥ 90,0 %".
- [ ] `k2`: **37,6 %** (derivado: 1 − K1) · "Alerta · meta ≤ 35,0 %".
- [ ] `k3`: valor y estado por verificar en Power BI.
- [ ] `k4`: **43,4 %** · "Alerta · meta ≥ 45,0 %" (Estado K4 = 0 en el CSV).
- [ ] `k5`: muestra "—" y el título "No aplica (año en curso)". Sin filtro de Año (2021–2025): valor por verificar en Power BI.
- [ ] `k6`: **26,1 %** · "Cumple · meta ≥ +5,0 %" en verde.
- [ ] `k7`: **52,4 %** · "No cumple · meta ≥ 80,0 %" en rojo.
- [ ] `k8`: valor, meta y estado por verificar en Power BI.
- [ ] `avance_mes`: la línea Avance sube hasta **62,4 %** en Set; la Meta K1 llega a 65,0 % en Set. De octubre a diciembre no hay avance y la meta se queda en 65,0 %.
- [ ] `avance_anual`: muestra los 6 años aunque el segmentador diga 2026. Valores: 2021 **78,2 %** · 2022 **71,9 %** · 2023 **77,4 %** · 2024 **83,9 %** · 2025 **84,5 %** · 2026 (ene–set) **62,4 %**. Meta 90 % en los años cerrados y 65 % en 2026.
- [ ] `ytd_sply`: en Set, Año seleccionado **S/ 3 224 M** y Año anterior **S/ 2 556 M**.
- [ ] `ue_riesgo`: solo UE con estado No cumple (avance < 60 %), de menor a mayor avance; avance en rojo. Número de filas por verificar en Power BI.

## Página 2 · Entidades y territorio
- [ ] `hallazgo2`: número de UE bajo 70 %, UE con menor avance y saldo sin ejecutar. Por verificar en Power BI. Saldo esperado ≈ **S/ 1 942 M** (derivado: PIM 5 166 M − devengado 3 224 M).
- [ ] `matriz_ue`: total PIM **S/ 5 166 M**, devengado **S/ 3 224 M**, avance **62,4 %**. Avance y estado coloreados por fila.
- [ ] `matriz_ue` → clic derecho en una UE → **Obtener detalles → 5. Detalle de UE** abre la página 5 filtrada por esa UE.
- [ ] `barras_provincia`: una barra por provincia (5 provincias de Ica), de menor a mayor avance. Con "Rastrear agrupando datos" baja a distrito y al subir muestra ICA (62,4 %). Valores por verificar en Power BI.
- [ ] `arbol`: raíz **S/ 3 224 M**. Al pulsar "+" se abre por Nivel de gobierno → Provincia → Unidad ejecutora → Función.

## Página 3 · Fuentes y transferencias
- [ ] `hallazgo3`: "Las transferencias … financian el 39,8 % del devengado." (derivado: 4,75 % + 3,68 % + 31,4 %). La parte de K8, por verificar; la frase de K5 no aparece con 2026.
- [ ] `composicion`: muestra los 6 años. En 2026: Canon **31,4 %**, FONCOMUN **4,8 %**, FONCOR **3,7 %**. En 2021 y 2022 FONCOR es **0 %**; su pico es 2024, con **8,9 %**.
- [ ] `k8_anual`: columnas por año y una línea plana con la meta (línea base 2021–2025 + 2 pp). Valores por verificar en Power BI.
- [ ] `transferencias`: **39,8 %** (derivado).
- [ ] `recaudado_devengado`: totales de 2026: recaudado **S/ 2 691 M**, devengado **S/ 3 224 M** (cobertura 83,5 %). El eje está en meses; con "Rastrear agrupando datos hacia arriba" pasa a trimestre y año.
- [ ] `k5_anual`: columnas 2021–2025 y 2026 vacía; meta 35 %. Valores por verificar en Power BI.

## Página 4 · Gasto social e inversión
- [ ] `hallazgo4`: "El gasto social es el 43,4 % del devengado (meta 45,0 %: Alerta). Los proyectos de inversión ejecutan el 52,4 % de su PIM (meta 80,0 %: No cumple)."
- [ ] `k4_anual`: muestra los 6 años: **57,3 % · 47,9 % · 43,8 % · 44,5 % · 43,6 % · 43,4 %**, con la línea de meta en 45 %.
- [ ] `funcion`: barras de mayor a menor devengado (en millones); se puede bajar a división y grupo. Valores por verificar en Power BI.
- [ ] `k4` y `k7`: iguales a las tarjetas de la página 1 (**43,4 %** Alerta; **52,4 %** No cumple).
- [ ] `dispersion`: un punto por CUI con gasto en 2026; al cambiar Año o Provincia cambian los puntos. Número de puntos por verificar en Power BI.
- [ ] `brecha`: ordenada de mayor a menor brecha; solo proyectos (sin "SIN_CUI"). Valores por verificar en Power BI.

## Página 5 · Detalle de UE (oculta; solo con Obtener detalles)
- [ ] No aparece en la lista de páginas en modo lectura.
- [ ] Al llegar desde la página 2, el nombre de la UE se ve en la franja y los segmentadores conservan sus valores ("mantener todos los filtros").
- [ ] `serie_ue`, `fuente_ue` y `proyectos_ue` muestran solo esa UE. Valores por verificar en Power BI.
- [ ] El botón **← Atrás** (Ctrl + clic en Desktop) vuelve a la página de origen.

## Página 6 · Calidad de datos y notas
- [ ] Sin segmentadores. La cabecera muestra el título y el corte, sin el periodo.
- [ ] `qa_resumen`: una fila por fuente (F1, F2, F3) con registros iniciales, eliminados y finales. Valores por verificar en Power BI (ver `fase1/`).
- [ ] `qa_pii`: sin correos ni DNI (0 en ambas columnas).
- [ ] `notas`: fuente MEF, fecha de descarga 07/12/2026, corte 2026-09, exclusión del Gobierno Nacional (S/ 1 647 M), MANSURLA, Ley 29733 y la nota de proyectos acumulados.

## Accesibilidad
- [ ] Cada visual tiene texto alternativo (Formato → General → Texto alternativo).
- [ ] La tecla Tab recorre la página en este orden: cabecera, segmentadores, hallazgo y luego los visuales de arriba abajo y de izquierda a derecha.
- [ ] El estado de los KPI se lee como texto ("Cumple", "Alerta", "No cumple"), no solo como color.
