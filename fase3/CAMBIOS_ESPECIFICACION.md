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
| 8 | Formato de las frases con `"es-PE"` | ~~`FORMAT(…, "0.0 %", "es-ES")`~~ → **`FORMAT(…, "0.0 %", "en-US")`** (corrección A10, §4) | La coma decimal de es-ES no coincidía con los visuales, que siguen la cultura en-US del modelo ("62.4%"). Ahora todo el tablero usa punto decimal y coma de miles. |
| 9 | Línea de meta en los gráficos combinados | Eje secundario desactivado (`valueAxis.secShow = false`) | Así la meta usa la misma escala que las columnas. |
| 10 | Gráficos "por año" | No reciben el filtro del segmentador de Año (`visualInteractions` = NoFilter) | Con Año = 2026 seguirían mostrando una sola columna. |
| 11 | Cuadrícula | Cabecera 0–56, segmentadores 64–144 (80 px: el validador pide encabezado 28 + selector 32 + relleno 8/8), hallazgo 152–192, cuerpo 200–704 | Definida una sola vez en `informe/paginas.yaml`. |

## 3. Por verificar en Power BI (no se pudo abrir Desktop)

- Que todo se vea bien: se validó el esquema, pero no se tomaron capturas de pantalla. Revisar con `fase3/lista_revision.md`.
- ~~Que `FORMAT(…, "es-ES")` dé coma decimal dentro de Power BI.~~ Reemplazado por "en-US" (A10).
- El tipo del literal en el filtro `Estado K1 = -1` (se escribió como entero, `-1L`). Si la tabla de UE en riesgo sale
  vacía en un año con UE atrasadas, cambiar el filtro a mano por "es menor que 0" y anotarlo aquí.
- El título de las tarjetas con color por valor de campo (`title.fontColor` con una medida).
- La sincronización de segmentadores (`syncGroup`) y la selección inicial Año = 2026.
- La página 5: "Mantener todos los filtros" (`acceptsFilterContext: Default`) y el botón Atrás.

## 4. Correcciones del tablero tras la revisión del equipo (A1–A14)

El equipo revisó el tablero en Power BI y encontró los problemas A1–A14. Se corrigieron en las fuentes
(`modelo/medidas.dax`, `modelo/tablas_calculadas.dax`, `scripts/fase1/etl.pq` solo en `qa_Calidad`,
`informe/paginas.yaml`, `informe/tema.json`) y en los dos generadores. `validate`: 0 errores, 1 aviso (el mismo de §1).
No se pudo abrir Power BI: lo marcado "por verificar" se revisa con `fase3/lista_revision.md` (sección A1–A14).

| # | Problema | Causa real | Corrección |
|---|---|---|---|
| A1 | "Periodo filtrado" y "Corte de datos" vacíos | La tarjeta nueva (`cardVisual`) pinta su recuadro (`fillCustom`) en blanco por defecto (tema base Fluent2) y el texto de la cabecera es blanco: blanco sobre blanco. Las medidas sí tenían valor. | `fillCustom.show = false`, sin borde; valor 12 pt y etiqueta 9 pt para que quepan en 48 px. Por verificar en Power BI. |
| A2 | K3 "Sin dato" (2024, Gob. Regionales) y frase "de 9 UE…" | `COUNTROWS` de una tabla vacía devuelve BLANK: sin UE bajo 70 %, el numerador era BLANK y `DIVIDE` daba BLANK; en `Hallazgo Pág 2`, `Bajas` era BLANK y se concatenaba como "". | `COUNTROWS(…) + 0` en K3 y en la frase. `Hallazgo Pág 2` usa el mismo universo que K3 (toda UE con PIM; sin devengado, avance 0). Revisión de las 4 frases: `% Gasto Social`, `% Transferencias` y K7 llevan `+ 0` en el numerador; la frase 1 exige meta, y la 3 solo escribe la meta de K8 si existe. |
| A3 | Matriz de UE sin PIM ni devengado por fila; última columna cortada | No se pudo reproducir sin Power BI. Lo comprobado: las medidas tienen valor por UE (el avance por fila lo prueba, porque se calcula con ellas), así que el problema era de presentación. La matriz tenía el ancho automático (`growToFit`) con nombres de UE largos, y el formato condicional de color de letra sin una entrada base. | **Cambio de tipo: matriz → tabla (`tableEx`)**. Es una lista plana de UE: la matriz no aportaba nada y su encabezado de fila autoajustable y su estado de rastreo eran la parte que no se podía controlar. Anchos fijos que suman 704 px (caben en 736), color de letra explícito para todas las celdas y ajuste de línea. Por verificar en Power BI. |
| A4 | Árbol de descomposición vacío | El árbol abre colapsado y PBIR no tiene una forma documentada de dejarlo abierto (no hay `expansionStates` para este visual). | **Cambio de tipo: árbol → matriz (`pivotTable`)** con filas nivel → provincia → UE, valores devengado, PIM y avance, y `expansionStates` con `isCollapsed = false` en los dos primeros niveles (abre desplegada). Se quitó el nivel Función, que el prompt no pedía. Por verificar en Power BI que abra desplegada. |
| A5 | 2027 en los ejes por año; etiquetas encimadas; K1 por año plano | Las medidas Meta devolvían una constante aunque no hubiera devengado, y `Dim_Calendario` llega a 2027. El eje de K1 no tenía fin fijo. | Todas las `Meta Kx` devuelven BLANK sin `[Devengado Total]`; los `Estado Kx` exigen meta. Filtro de visual `Año ≤ 2026` en el segmentador (el modelo no se recorta). Gráficos combinados: eje 0–100 % (K1, K4, K5; K8 solo desde 0), secundario oculto con la misma escala, etiquetas solo en columnas ("extremo interior", blancas), meta como línea discontinua sin marcadores ni etiquetas. |
| A6 | Subtítulos automáticos en inglés | El tema base Fluent2 activa `subTitle` en todos los visuales. | Subtítulo apagado en cada visual y en el tema; subtítulos en español donde aportan (A11 y calidad). |
| A7 | Líneas suavizadas | El tema base Fluent2 usa `lineChartType = smooth`. | `lineStyles.lineChartType = linear` en líneas y combinados (visual y tema). |
| A8 | Dispersión amontonada, ejes sin formato | Las columnas de `Dim_Proyecto` no tenían formato (número general) y los costos van de miles a cientos de millones. | Formato de columna en `tablas_calculadas.dax` (nueva opción `'formato=…'` de `-- @col`): costo, devengado acumulado y brecha `S/ #,##0`; avance `0.0 %`. Eje X en millones y **escala logarítmica** (los puntos sin costo no tienen avance y no se dibujan), títulos de eje y descripción emergente con CUI y nombre del proyecto. Por verificar la escala logarítmica. |
| A9 | Textos cortados | Rótulos de tarjeta largos para 149 px; frase de la página 3 de ~1 590 px en una franja de 1 248 px y 40 px de alto. | Rótulos cortos ("K1 · Avance"…); franja de hallazgo de 44 px, texto de 10 pt con ajuste de línea (dos renglones); frase de la página 3 más corta (≈ 1 230 px a 10 pt, medida con `powerbi-report-author text measure`). |
| A10 | Coma decimal en frases, punto en visuales | Las frases usaban "es-ES" y el modelo es en-US. | Todos los `FORMAT` con "en-US" (reemplaza la fila 8 de §2). Conteos de `qa_*` con `#,##0`. Nota del Gobierno Nacional: "S/ 1,647.0 millones". |
| A11 | Tablas vacías sin mensaje | Power BI no tiene un texto nativo para "tabla sin filas". | Subtítulo dinámico con medida: `Mensaje UE Bajo Meta K1` ("Ninguna UE por debajo de la meta en el periodo filtrado") y `Mensaje Proyectos` (brecha, dispersión y proyectos de la UE). |
| A12 | Detalle de UE con totales de todo el GORE | La página se abrió directamente (en Desktop las páginas ocultas siguen en la barra en modo edición), sin el filtro de *Obtener detalles*. Cuando se llega por *Obtener detalles*, el filtro de página (`UE_Nombre`) se aplica a todos los visuales (por verificar en Power BI). | Medida oculta `_UE Elegida` (1 solo si llegó UNA UE) como filtro de visual de la serie, las barras y la tabla; la franja usa `Título Detalle UE` ("Llegue aquí con clic derecho → Obtener detalles sobre una UE…"). La página sigue `HiddenInViewMode`. |
| A13 | F1: eliminados (19,3 M) > iniciales (16,2 M) | En `qa_Calidad_Resumen` la columna "eliminados" sumaba filas del CSV (fuera de Ica, nivel, duplicados) con **filas-mes posteriores al unpivot de 12 meses** (montos en cero, meses abiertos). Los iniciales se cuentan antes del unpivot. | `qa_Calidad_Resumen` rehecha como balance: iniciales · (±) ajustes (unpivot +, agregación −, marco anual +) · 5 columnas de eliminados por motivo · finales · **Control** (= 0). `qa_Calidad` agrega F3 (iniciales − fuera de Ica − nivel − CUI vacío = filas de `brz_Proyectos_PI`). Solo se tocaron esas dos consultas de `etl.pq`. **Se ve después de Inicio → Actualizar en Power BI.** |
| A14 | "All", "Filter", "Total", "bn" | "All", "Filter" y "Total" salen del **idioma de la aplicación** de Power BI Desktop, no del informe ni del modelo. "bn" es la abreviatura de miles de millones de la cultura en-US. | No se cambia la cultura del modelo (rompería el punto decimal de A10). Montos con unidades fijas en millones y sin árbol de descomposición (unidades automáticas). Pasos manuales para cambiar el idioma de la aplicación en `docs/guia_tablero.md`. "Total" se escribe igual en español. |

### Cambios de tipo de visual (resumen)
- `entidades/matriz_ue` (matriz) → `entidades/tabla_ue` (tabla): A3.
- `entidades/arbol` (árbol de descomposición) → `entidades/jerarquia_ue` (matriz con jerarquía abierta): A4.

### Cambios en los generadores
- `generar_tmdl.py`: opción `'formato=…'` en `-- @col` y `#,##0` para los enteros de las tablas `qa_*`.
- `generar_informe.py`: claves nuevas del YAML `subtitulo`, `eje_y`, `eje_x`, `anchos`, `totales`, `expandir` y el filtro
  `max` (descritas al inicio de `informe/paginas.yaml`); comprueba que los anchos fijos quepan en el visual.

## 4-bis. Segunda revisión: A1 y A4 seguían fallando

El equipo revisó en Power BI las correcciones A1–A14: todo bien salvo A1 y A4. `validate`: 0 errores, 1 aviso (el de §1).

| # | Problema | Causa real | Corrección |
|---|---|---|---|
| A1-bis | "Periodo filtrado" y "Corte de datos" seguían como recuadros blancos con el texto invisible | La tarjeta nueva (`cardVisual`) no tiene un fondo, sino **tres**, según el catálogo de `powerbi-report-author`: el del contenedor de tarjetas (`layout.backgroundShow`/`backgroundFillColor`), el del área del valor (`cardCalloutArea.backgroundFillColor`) y el de cada tarjeta (`fillCustom`). La corrección A1 solo apagó `fillCustom`; los otros dos siguen en blanco por el tema base Fluent2, y el texto es blanco. Sin Power BI no se puede saber cuál de los dos pinta el recuadro. | Se aplicó la alternativa simple del prompt: **tarjeta clásica (`card`)**, que solo tiene el fondo del contenedor (`background.show = false`). Valor en blanco a 12 pt (`labels`) y etiqueta en gris claro a 9 pt (`categoryLabels`); la etiqueta es el nombre visible del campo. La tarjeta clásica no tiene formato propio, así que el corte usa la medida nueva `Texto Corte` = `FORMAT([_Fecha Corte], "yyyy-mm")`. La página 7 usa el mismo bloque `cabecera`. Por verificar en Power BI. |
| A4-bis | La matriz nivel → provincia → UE abría solo en el primer nivel | El generador escribía `expansionStates` con `isCollapsed = false`, que no abre nada. El `visual.json` que guardó Desktop después de *Expandir → Todo* muestra lo que de verdad usa PBIR: (1) en las proyecciones de `Rows`, **`"active": true`** en Nivel y Provincia y `"active": false` en UE; (2) en `expansionStates`, cada nivel con hijos lleva **`isPinned: true`** (expandir todo en ese nivel) y ya no lleva `isCollapsed`. Sin `active`, la matriz muestra solo el primer nivel. | `expandir: true` del YAML escribe ahora exactamente eso. Anchos: la columna de filas (escalonada) 520 px y las tres de valores **parejas, 220 px** cada una (total 1 180 px de 1 248). El generador cuenta una sola vez el ancho de las filas de la matriz. Desktop también agregó un filtro vacío de `UE_Nombre` (filtro por defecto del visual), que no hace falta y no se copió. |
| Menor | Ícono de filtros ("Filter") en la cabecera de tablas y matrices | El ícono es `visualHeader.showFilterRestatementButton` (catálogo: "Filter icon"). | `false` en todas las tablas (`tableEx`) y matrices (`pivotTable`). |
| Menor | "No cumple" en dos renglones en la columna Estado K1 | La columna medía 64 px; "No cumple" mide 65 px a 10 pt (`powerbi-report-author text measure`), más el relleno de la celda. | Estado K1 = 84 px y Unidad ejecutora = 240 px (la tabla sigue sumando 704 px). |

## 5. Pendientes para la Iteración 5 (predicción)

> **Hecho en la Iteración 5:** ver `fase4/CAMBIOS_ESPECIFICACION.md` (página 7, `Reg_Entrenamiento`, regresión y ETS).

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

## 6. Rediseño visual, etapa 1: tema y página 3 (11/12/2026)

Prototipo aprobado por el equipo en Figma. Solo cambian `informe/` y `scripts/fase3/generar_informe.py`; el modelo y las
medidas no se tocan. `validate`: 0 errores, 1 aviso (el de §1).

| Cambio | Detalle |
|---|---|
| Tema | `IcaExecutiveTheme` reemplaza a `TF_BI_Ica`: lienzo `#F8FAFC`, tarjetas blancas con borde `#E2E8F0` de 1 px y radio 8, primario `#0F2942`, sin sombras. Afecta a las 7 páginas. |
| Metas | Toda medida `Meta K…` de un gráfico de líneas o combinado sale en `#D97706`, color que no usa ninguna otra serie. |
| Año al abrir | Sin selección (antes 2026). |
| Página 3 | Barra, filtros en una línea, 3 tarjetas KPI y 4 gráficos. Se quitó la franja `hallazgo3`: sus tres datos están ahora en las tarjetas. La medida `Hallazgo Pág 3` sigue en el modelo. |
| Líneas | Se mantienen rectas (A7). |

Diferencias con el prototipo:
- Filtros: cada segmentador mide 48 px (el mínimo del validador); la lista visible queda en el mismo sitio, de 32 px.
- Píldora del corte: dice "Corte (último mes cerrado): 2026-09", con el valor al final.
- `recaudado_devengado` no lleva etiquetas en Ene, Jul y Dic; el valor está en el eje y en la descripción emergente.

Correcciones tras la primera revisión en Power BI (por verificar con `fase3/lista_revision.md`):

| Problema | Causa | Corrección |
|---|---|---|
| K8: la meta (123.2 %) salía a la altura de 139.7 % | Apagar el eje secundario no lo une al principal: sin fin fijo, cada eje elige su máximo | `valueAxis.sharedAxis` en los combinados sin fin fijo (K8 y K5). El eje de K5 ya no va de 0 a 100 % |
| "Meta K8" y "Meta K5" con fondo oscuro | Fondo y línea guía por defecto de `seriesLabels` | `enableBackground` y `leaderLines` desactivados |
| Colores parecidos en la composición | Tonos vecinos muy cercanos, sobre todo los dos grises | Paleta nueva: FONCOMUN `#2468B8`, FONCOR `#6DB5F0`, impuestos `#0B5F54`, directamente recaudados `#0F9482`, ordinarios `#D5DAE0`, otros `#CFA978`. El par vecino más parecido pasa de ΔE 17.0 a 21.8 |
| Columnas sin porcentaje | La etiqueta no cabía dentro de la columna (combinados); en la composición, la base ocultaba todas | Columnas más anchas (`innerPadding` 20 en combinados, 35 en la composición), letra de 8 pt, sin recuadro de fondo (`enableBackground`) y ocultar solo las series sin etiqueta. Por verificar en Power BI |
| Columnas de K8 en azul marino | Con un color por categoría, el color de la medida no se aplica | `dataPoint.defaultColor` |
| Franja de filtros con borde azul; insignias con doble relleno | `shape.outline` con selector; `fillCustom` de la tarjeta nueva más el relleno interno de la tarjeta | Borde apagado sin selector; insignia con `fillCustom` en forma de píldora y márgenes en 0 (el fondo del contenedor no se pinta con un color de medida). Por verificar en Power BI |
| Barras sin esquinas redondeadas | Los gráficos de barras y columnas nativos no tienen esa propiedad (catálogo de `powerbi-report-author`); solo la tienen el contenedor, las tarjetas y los segmentadores | Se quedan rectas. Redondearlas exige un visual de terceros (AppSource, Deneb) |

**Efecto conocido del Año sin selección en la página 1:** `Devengado YTD` toma el último año del contexto, que sin filtro
es 2027 (el calendario llega ahí por el pronóstico). La línea "Año seleccionado" de `ytd_sply` sale vacía y "Año anterior"
sale plana; K6 no tiene dato. Se ven bien al elegir un año. Pendiente de decidir en la etapa 2.
