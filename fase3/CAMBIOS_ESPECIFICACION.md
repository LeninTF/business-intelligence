# Cambios respecto de la especificación · Iteración 4 (tablero)

Compara lo construido con `docs/Especificacion_Tecnica_TF_IN_Ica.md` (§1.2 y §5) y anota lo que queda pendiente para
la Iteración 5.

## 1. Flujo nuevo

- **Fuentes:** `informe/paginas.yaml` (páginas y visuales) e `informe/tema.json` (tema).
- **Comando:** `python scripts/fase3/generar_informe.py`, con Power BI **cerrado**. Hace cuatro cosas:
  1. comprueba en los `.tmdl` que existan todas las tablas, columnas, medidas y jerarquías;
  2. comprueba que ningún visual se salga del lienzo ni se superponga con otro;
  3. reescribe `project/TF_BI.Report/definition/pages/` y registra el tema en `report.json`;
  4. ejecuta `powerbi-report-author validate`.
- **Nombres estables:** las carpetas de página y de visual se llaman como el `id` del YAML (`resumen/visuals/k1`). Los
  filtros tienen un nombre derivado del id (`Filter` + hash), así que los diffs se leen y el drill-through no se rompe.
- **Esquemas:**
  - Se mantienen las versiones que ya tenía el proyecto: `page` 2.1.0, `pagesMetadata` 1.1.0 y `report` 3.4.0.
  - Los visuales usan `visualContainer` 2.13.0, la última versión publicada; no había visuales de los que copiarla.
  - El esquema `report` 3.4.0 todavía no está publicado, por eso `validate` deja un aviso.

## 2. Diferencias con la especificación

| # | Especificación | Implementado | Motivo |
|---|---|---|---|
| 1 | §1.2: P1, P4 y P5 en la página 2; P2 y P3 en la página 3 | Páginas: 1 Resumen (P6, K1–K8) · 2 Entidades y territorio (P1) · 3 Fuentes y transferencias (P5, K8, K5) · 4 Gasto social e inversión (K4, K7, P4) · 5 Detalle de UE (drill-through) · 6 Calidad y notas | La §1.2 asignaba páginas pensando en la predicción. La predicción pasa a la Iteración 5 y tendrá su propia página. |
| 2 | P2 completa (estacionalidad + pronóstico 2027 con IC 95 %) | Solo la parte descriptiva: K5 por año y la serie mensual recaudado/devengado | El pronóstico ETS es de la Iteración 5. |
| 3 | P3 (regresión + influenciadores clave) | No está en el tablero; solo figura en la trazabilidad | Es de la Iteración 5. |
| 4 | §5.4: jerarquías Año → Trimestre → Mes y Departamento → Provincia → Distrito | Se agregaron, junto con Función → División → Grupo, en `modelo/tablas_calculadas.dax` (nueva directiva `-- @jerarquia`). Se usan en: recaudado vs devengado (pág. 3), barras por provincia (pág. 2) y devengado por función (pág. 4). | Rúbrica, criterio 5. |
| 5 | Tarjetas con `Estado Kx` y formato condicional | La tarjeta nativa (`cardVisual`) no deja dar formato por separado a varias etiquetas dentro de la misma tarjeta. El estado y la meta van en el **título** de la tarjeta (medida `Rótulo Estado Kx`), con color por valor de campo (`Color Estado Kx`). | Es el camino documentado para título dinámico y color de título; las etiquetas de referencia necesitan selectores que no se pueden verificar sin Desktop. |
| 6 | (no estaba) | Medidas nuevas en la carpeta **Visual**: `Color Estado K1…K8`, `Texto Estado K1…K8`, `Rótulo Estado K1…K8`, `Título Periodo`, `Hallazgo Pág 1…4` y `% Transferencias`. Columna `Dim_Calendario[Año Rótulo]` ("2026 (ene–set)"), ordenada por `Año`. | Apoyos del tablero. `% Transferencias` responde la parte "% de transferencias" de P5 y la reutiliza `Hallazgo Pág 3`. |
| 7 | (no estaba) | No se crearon `Costo Proyecto` ni `Avance Financiero Proyecto`. La dispersión y la tabla de brecha usan las columnas de `Dim_Proyecto` con suma (un CUI = una fila), más el filtro de visual `[Devengado Total]` no vacío. | El prompt pedía crearlas "si la dispersión lo necesita", y no hizo falta. |
| 8 | Formato de las frases con `"es-PE"` | `FORMAT(…, "0.0 %", "es-ES")` | En Windows, es-PE usa **punto** decimal ("62.4 %"). es-ES da "62,4 %". En el formato, el punto es el separador decimal y la configuración regional decide cómo se muestra. Por verificar en Power BI. |
| 9 | Línea de meta en los gráficos combinados | Eje secundario desactivado (`valueAxis.secShow = false`) | Así la meta usa la misma escala que las columnas. |
| 10 | Gráficos "por año" | No reciben el filtro del segmentador de Año (`visualInteractions` = NoFilter) | Con Año = 2026 seguirían mostrando una sola columna. |
| 11 | Cuadrícula | Cabecera 0–56, segmentadores 64–144 (80 px: el validador pide encabezado 28 + selector 32 + relleno 8/8), hallazgo 152–192, cuerpo 200–704 | Definida una sola vez en `informe/paginas.yaml`. |

## 3. Por verificar en Power BI (no se pudo abrir Desktop)

- Que todo se vea bien: se validó el esquema, pero no se tomaron capturas de pantalla. Revisar con `fase3/lista_revision.md`.
- Que `FORMAT(…, "es-ES")` dé coma decimal dentro de Power BI.
- El tipo del literal en el filtro `Estado K1 = -1` (se escribió como entero, `-1L`). Si la tabla de UE en riesgo sale
  vacía en un año con UE atrasadas, cambiar el filtro a mano por "es menor que 0" y anotarlo aquí.
- El título de las tarjetas con color por valor de campo (`title.fontColor` con una medida).
- La sincronización de segmentadores (`syncGroup`) y la selección inicial Año = 2026.
- La página 5: "Mantener todos los filtros" (`acceptsFilterContext: Default`) y el botón Atrás.

## 4. Pendientes para la Iteración 5 (predicción)

- **Página nueva "Predicción":** se agrega en `informe/paginas.yaml` con el mismo tema, la misma cuadrícula y los mismos
  bloques comunes (`comunes: [cabecera, segmentadores]`). El generador no cambia.
- **P2 · pronóstico:** serie mensual con ETS nativo, 15 meses de horizonte (oct-2026 → dic-2027) e IC 95 %.
  `Dim_Calendario` ya llega a 2027-12-31. Si el pronóstico lo necesita, usar `FechaMes` (eje continuo) en lugar de la
  jerarquía.
- **P3 · regresión:** `Reg_Entrenamiento` (UE × mes), script, `Tab_Coeficientes`, `Tab_Metricas`, `Tab_Backtest_ETS` e
  influenciadores clave. Girado, Compromiso y Certificado **no** se usan como predictores.
- **Visual de Python:** solo con respaldo nativo (§5.3).
- Revisar las metas con la línea base 2021–2025 (sigue pendiente desde la Iteración 3). K4 está en alerta desde 2023.
- Antes de la sustentación, volver a descargar F2 por si hay un mes más de corte (D2) y regenerar todo.
