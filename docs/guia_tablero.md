# Guía del tablero · Ejecución presupuestal de la Región Ica 2021–2026

Guía para explicar el tablero en la sustentación. Para cada visual dice qué pregunta (P) o KPI (K) responde, qué campos
usa, cómo se lee y cómo recrearlo a mano en Power BI Desktop.

- **Datos:** MEF, Datos Abiertos (F1 gasto, F2 ingreso, F3 proyectos), descargados el 07/12/2026.
- **Corte:** setiembre de 2026. Por eso 2026 se rotula "2026 (ene–set)".
- **Alcance:** unidades ejecutoras (UE) de Ica, niveles Regional y Local.
- **Origen del informe:** el generador `scripts/fase3/generar_informe.py` lo crea desde `informe/paginas.yaml`. Si algo
  se cambia a mano en Desktop, hay que copiarlo al YAML o se pierde al regenerar.

## Cómo está armado

- **Lienzo:** 1280 × 720, con la misma cuadrícula en todas las páginas. La página 7 es más alta (1280 × 1640, se
  recorre hacia abajo) y conserva las mismas franjas de arriba:
  - cabecera azul (título, periodo y corte). El periodo (`Título Periodo`) y el corte (`Texto Corte`, "2026-09") son
    **tarjetas clásicas** (A1-bis) con el fondo desactivado: valor en blanco y etiqueta en gris claro. La tarjeta nueva
    tenía tres fondos blancos propios y tapaba el texto. Para recrearlas: visual **Tarjeta** (no "Tarjeta (nueva)") →
    Formato → General → Efectos → Fondo: desactivado; Valor de llamada: blanco, 12 pt; Etiqueta de categoría: gris
    claro, 9 pt;
  - franja de segmentadores (páginas 1 a 5);
  - frase de hallazgo;
  - cuerpo.
- **Segmentadores sincronizados:** Año, Nivel de gobierno, Provincia y Grupo de recurso. Al abrir no hay selección
  (2021–2026). Los gráficos mensuales de la página 1 se leen con un solo año: elegir 2026 antes de explicarlos.
  - El segmentador de Año tiene un filtro de visual `Año` ≤ 2026: `Dim_Calendario` llega a 2027 para el pronóstico de
    la Iteración 5, pero ese año no se ofrece.
  - La página 6 no los lleva: las tablas de calidad no tienen relaciones.
- **Página 3 rediseñada:** ya usa la distribución nueva (barra de 44 px, filtros en una línea, tarjetas y gráficos con
  12 px de separación). Las demás páginas tienen los colores nuevos y la distribución anterior.
- **Color:** azul marino `#0F2942` = devengado, petróleo `#0E7C86` = recaudado, ámbar `#D97706` = solo metas.
- **Formato de números:** punto decimal y coma de miles en todo el tablero ("62.4 %", "S/ 1,647.0 millones"). Los
  visuales siguen la cultura en-US del modelo y las frases usan `FORMAT(…, "en-US")`, así coinciden.
- **Subtítulos:** el subtítulo automático en inglés ("X and Y by Z") está apagado en todos los visuales. Las tablas que
  pueden quedar vacías llevan un subtítulo dinámico en español (ver más abajo).
- **Semáforo (medidas `Estado Kx`):** 1 verde "Cumple", 0 ámbar "Alerta" (a menos de 5 puntos de la meta), −1 rojo
  "No cumple". El estado siempre se escribe con texto, además del color (accesibilidad).
- **Medidas de apoyo (carpeta Visual de `_Medidas`):**
  - `Color Estado Kx`: color del semáforo;
  - `Texto Estado Kx`: "Cumple", "Alerta" o "No cumple";
  - `Rótulo Estado Kx`: estado y meta;
  - `Título Periodo`;
  - `Hallazgo Pág 1…4`: frase dinámica;
  - `% Transferencias`;
  - `Mensaje UE Bajo Meta K1` y `Mensaje Proyectos`: subtítulos que avisan cuando una tabla queda vacía;
  - `Título Detalle UE` y `_UE Elegida` (oculta): página de detalle;
  - `Texto Corte`: corte como texto para la cabecera;
  - `Hallazgo Pág 7`: frase de la página de predicción.
- **Medidas de la carpeta Predicción:** `Real Backtest ETS`, `MAPE Backtest ETS`, `R² Prueba`, `R² Entrenamiento`,
  `WAPE Prueba`, `MAE Prueba` y `RMSE Prueba`.
- **Tablas de la predicción (sin relaciones):** `Reg_Entrenamiento` (DAX, UE × mes) y `Tab_Coeficientes`,
  `Tab_Metricas` y `Tab_Backtest_ETS` (DATATABLE que `generar_tmdl.py` escribe desde los CSV de `fase4/`).
- **Metas (`Meta K1…K8`):** devuelven BLANK cuando no hay devengado. Así los gráficos por año no muestran 2027.
- **Gráficos por año que no usan el segmentador de Año:** "avance por año", "composición", "K8 por año", "K5 por año"
  y "K4 por año" muestran siempre 2021–2026. Así se ve la tendencia aunque esté seleccionado 2026 (Formato → Editar
  interacciones).
- **Jerarquías:** Calendario (Año → Trimestre → Mes), Ubigeo (Departamento → Provincia → Distrito) y Funcional
  (Función → División → Grupo).

---

## Página 1 · Resumen ejecutivo (Balanced Scorecard)

Para el Gerente de Planeamiento: en 10 segundos, ¿vamos bien este año?

### Frase de hallazgo (`Hallazgo Pág 1`) · K1, K6, P6
- **Campos:** medida `[Hallazgo Pág 1]` en una tarjeta.
- **Cómo se lee:** dice el avance a la fecha, cuántos puntos está por encima o por debajo de la meta del mes y cuánto
  creció el gasto frente al mismo periodo del año anterior.
- **Cómo recrearlo:**
  1. Insertar una **Tarjeta** (la nueva, "Card").
  2. Arrastrar `_Medidas[Hallazgo Pág 1]` a *Valor*.
  3. Formato → Valor: tamaño 10, ajuste de texto activado; Etiqueta: desactivada. Alto del visual: 44 px (dos renglones).
  4. Barra de acento a la izquierda, azul `#0F2942`.

### Tarjetas K1 a K8 · K1–K8 (P6 en K1 y K6)
- **Campos:** valor = medida del KPI, por ejemplo `[% Avance Ejecución]`. Título = `[Rótulo Estado Kx]`, coloreado con
  `[Color Estado Kx]`. Etiqueta = nombre del KPI.

| Tarjeta (etiqueta) | Medida de valor | Meta |
|---|---|---|
| K1 · Avance | `% Avance Ejecución` | 40 % a junio → 90 % a diciembre (65 % en setiembre) |
| K2 · Saldo | `% Saldo No Ejecutado` | 1 − meta K1 (≤ 10 % al cierre) |
| K3 · UE < 70 % | `% UE con Avance Bajo` | ≤ 20 % |
| K4 · Gasto social | `% Gasto Social` | ≥ 45 % (D7) |
| K5 · Gasto en T4 | `% Devengado T4` | ≤ 35 %; solo años cerrados |
| K6 · Var. anual | `Variación Interanual % (YoY)` | ≥ +5 % |
| K7 · Proyectos | `% Ejecución Proyectos de Inversión` | ≥ 80 % |
| K8 · Cobertura | `Cobertura Recaudación Propia` | línea base 2021–2025 + 2 pp |

- **K3:** si hay UE con PIM y ninguna está bajo 70 %, muestra 0.0 % (antes salía "Sin dato").

- **Cómo se lee:** el número grande es el valor del periodo filtrado. El título dice "Cumple", "Alerta" o "No cumple",
  junto con la meta, en verde, ámbar o rojo. K5 dice "No aplica (año en curso)" cuando se filtra 2026, porque el
  cuarto trimestre de 2026 todavía no termina.
- **Cómo recrearlo:**
  1. Insertar una **Tarjeta** y arrastrar la medida del KPI a *Valor*.
  2. Formato → Etiqueta → Texto: "K1 · Avance" (rótulos cortos para que no se corten en 149 px).
  3. Formato → General → Título: activado → botón **fx** → *Valor del campo* → `Rótulo Estado K1`.
  4. En el mismo título, Color de fuente → **fx** → *Valor del campo* → `Color Estado K1`.
  5. Valor → "Mostrar en blanco como": "—".

### Avance acumulado frente a la meta de K1, por mes · K1, P6
- **Campos:** eje X `Dim_Calendario[MesNombre]`; Y `[% Avance Ejecución]` y `[Meta K1]`.
- **Cómo se lee:** si la línea del avance está debajo de la meta, la ejecución va atrasada para ese mes. Se lee con un
  solo año seleccionado. Después del corte (octubre a diciembre de 2026) no hay avance ni meta.
- **Cómo recrearlo:**
  1. Insertar un **Gráfico de líneas**.
  2. Eje X: `MesNombre` (ya está ordenado por `MesNum`).
  3. Eje Y: `% Avance Ejecución` y `Meta K1`; renombrarlas "Avance" y "Meta K1".
  4. Leyenda arriba; etiquetas de datos desactivadas.
  5. Formato → Líneas → Tipo de línea: **Lineal** (no suavizada).

### Avance de ejecución por año frente a la meta · K1, P1
- **Campos:** eje X `Dim_Calendario[Año Rótulo]`; columnas `[% Avance Ejecución]`; línea `[Meta K1]`.
- **Cómo se lee:** compara el avance de cada año. 2025 cerró en 84.5 % y 2026 va en 62.4 % a setiembre. No usa el
  segmentador de Año. Solo aparecen años con devengado (2021–2026).
- **Cómo recrearlo** (igual para K4, K5 y K8 por año):
  1. Insertar un **Gráfico de líneas y columnas agrupadas**.
  2. Eje X: `Año Rótulo`. Eje Y de columnas: `% Avance Ejecución`. Eje Y de línea: `Meta K1`.
  3. Formato → Eje Y: Inicio 0 y Fin 1 (0 a 100 %). *Secundario*: desactivado, con el mismo inicio y fin, para que la
     meta use la misma escala. En K8 solo se fija el inicio (la cobertura puede pasar de 100 %).
  4. Etiquetas de datos: activadas, posición "Extremo interior", color blanco; en la serie de la meta, desactivadas.
  5. Líneas → serie de la meta: estilo discontinuo, sin marcadores, tipo **Lineal**.
  6. Seleccionar el segmentador de Año → Formato → **Editar interacciones** → en este gráfico, "Ninguno".

### Devengado acumulado del año frente al año anterior · P6, K6
- **Campos:** eje X `MesNombre`; Y `[Devengado YTD]` ("Año seleccionado") y `[Devengado SPLY YTD]` ("Año anterior").
- **Cómo se lee:** si la línea del año seleccionado va por encima, se gasta más rápido que el año pasado. En setiembre
  de 2026: S/ 3,224 M frente a S/ 2,556 M (+26.1 %).
- **Cómo recrearlo:**
  1. Insertar un **Gráfico de líneas** con eje X `MesNombre`.
  2. Eje Y: las dos medidas, renombradas.
  3. Eje Y → Unidades de visualización: Millones.

### Unidades ejecutoras que no cumplen la meta de K1 · P6, K1
- **Campos:** `Dim_Entidad_UE[UE_Nombre]`, `[% Avance Ejecución]`, `[Meta K1]`, `[Saldo Presupuestal]`. Filtro del
  visual: `Estado K1` = −1.
- **Cómo se lee:** son las UE en riesgo de cerrar el año bajo la meta. La primera fila es la más atrasada. Con clic
  derecho → *Obtener detalles* se abre su detalle. El subtítulo (`Mensaje UE Bajo Meta K1`) dice cuántas UE no cumplen
  o, si no hay ninguna, "Ninguna UE por debajo de la meta en el periodo filtrado".
- **Cómo recrearlo:**
  1. Insertar una **Tabla** con los 4 campos.
  2. Panel de filtros → este visual → `Estado K1` → "es" −1.
  3. Ordenar por Avance, de menor a mayor.
  4. Columna Avance → Formato condicional → Color de fuente → *Valor del campo* → `Color Estado K1`.
  5. Formato → General → Subtítulo: activado → **fx** → *Valor del campo* → `Mensaje UE Bajo Meta K1`.
  6. Encabezados de columna: Ajuste automático del ancho desactivado; anchos fijos (UE 300 px). Totales desactivados.

---

## Página 2 · Ejecución por entidad y territorio (P1)

¿Qué UE y qué territorios explican el menor avance y cuánto PIM queda sin ejecutar?

### Frase de hallazgo (`Hallazgo Pág 2`) · P1, K3
- **Campos:** `[Hallazgo Pág 2]`.
- **Cómo se lee:** cuántas UE están bajo 70 %, cuál tiene el menor avance y cuánto saldo queda.
- **Cómo recrearlo:** igual que la frase de la página 1, con la medida `Hallazgo Pág 2`.

### Tabla de avance por unidad ejecutora · P1, K1, K2
- **Tipo:** **Tabla** (antes era una matriz; ver `fase3/CAMBIOS_ESPECIFICACION.md`, A3).
- **Campos:** `UE_Nombre`, `[PIM Vigente]`, `[Devengado Total]`, `[% Avance Ejecución]`, `[Saldo Presupuestal]` y
  `[Texto Estado K1]`.
- **Cómo se lee:** de la UE más atrasada a la más avanzada, con PIM y devengado en cada fila y el total abajo. El avance
  y el estado se colorean con el semáforo. El saldo es lo que falta ejecutar del PIM.
- **Cómo recrearlo:**
  1. Insertar una **Tabla** con los 6 campos, renombrados.
  2. Ordenar por Avance ascendente.
  3. Avance → Formato condicional → Color de fuente → *Valor del campo* → `Color Estado K1`. Hacer lo mismo con Estado K1.
  4. Encabezados de columna: Ajuste automático del ancho desactivado. Anchos: UE 260, PIM 105, Devengado 105, Avance 65,
     Saldo 105, Estado 64 px (suman 704 px y caben en el visual de 736 px).
  5. La página 5 tiene `UE_Nombre` como campo de *Obtener detalles*: clic derecho en una fila → Obtener detalles.

### Avance de ejecución por provincia · P1
- **Campos:** eje = jerarquía `Dim_Ubigeo[Jerarquía Ubigeo]` (Departamento → Provincia → Distrito), abierta en
  Provincia; X `[% Avance Ejecución]`.
- **Cómo se lee:** qué provincia ejecuta menos. Con las flechas de rastreo se baja a distrito o se sube al
  departamento.
- **Cómo recrearlo:**
  1. Insertar un **Gráfico de barras agrupadas**.
  2. Eje Y: arrastrar la jerarquía `Jerarquía Ubigeo`.
  3. Eje X: `% Avance Ejecución`.
  4. Activar el rastreo (flecha hacia abajo) y bajar un nivel, hasta Provincia.
  5. Ordenar por Avance ascendente.

### Matriz nivel → provincia → unidad ejecutora · P1
- **Tipo:** **Matriz** con jerarquía expandible (reemplaza al árbol de descomposición, que salía vacío; A4).
- **Campos:** filas `NivelGobierno_Nombre` → `Dim_Ubigeo[Provincia]` → `UE_Nombre`; valores `[Devengado Total]`,
  `[PIM Vigente]` y `[% Avance Ejecución]`.
- **Cómo se lee:** abre con todos los niveles desplegados: primero el nivel (Regional o Local), dentro cada provincia y
  dentro cada UE, con sus subtotales. Muestra dónde se concentra el gasto. Con los botones + y − se contrae un nivel.
- **Cómo queda abierta (A4-bis):** PBIR guarda el estado de *Expandir → Todo* en dos lugares: `"active": true` en los
  campos de fila abiertos (nivel y provincia) e `isPinned: true` en cada nivel con hijos. El generador escribe eso
  (`expandir: true` en el YAML). Columnas de valores parejas (220 px) y la de nombres de 520 px.
- **Cómo recrearlo:**
  1. Insertar una **Matriz**. Filas: los 3 campos, en ese orden. Valores: las 3 medidas, renombradas.
  2. Ordenar por Devengado descendente.
  3. Clic derecho en la matriz → **Expandir → Todo** (o el botón de doble flecha "Expandir todo un nivel" dos veces).
  4. Encabezados de fila: diseño escalonado y botones +/− activados.

---

## Página 3 · Fuentes de financiamiento y transferencias (P5, K8, parte descriptiva de P2)

¿Qué tan dependiente es el gasto de las transferencias frente a la recaudación propia?

### Tarjetas: transferencias, K8 y K5 · P5, K8, K5
- **Campos:** valor `[% Transferencias]`, `[Cobertura Recaudación Propia]` y `[% Devengado T4]`; insignia
  `[Rótulo Estado K8]` y `[Rótulo Estado K5]` con `[Color Estado K8]` y `[Color Estado K5]`.
- **Cómo se lee:** sin filtro de año, el 41.9 % del gasto se paga con FONCOMUN, FONCOR y canon (39.8 % en 2026); la
  recaudación propia cubre el 124.0 % de lo gastado con esos rubros (meta ≥ 123.2 %); y el 32.9 % del gasto de los años
  cerrados se hizo de octubre a diciembre (meta ≤ 35 %). Con 2026, K5 dice "No aplica (año en curso)". Transferencias no
  tiene meta.
- **Cómo recrearlo:**
  1. Insertar un **Cuadro de texto** de 408 × 96 con el título y el contexto: fondo blanco, borde `#E2E8F0`, radio 8.
  2. Encima, una **Tarjeta (nueva)** con la medida: 21 pt, negrita, sin etiqueta, sin fondo ni borde.
  3. A la derecha, otra **Tarjeta (nueva)** con `Rótulo Estado K8`: 8 pt, color de fuente → **fx** → `Color Estado K8`,
     forma de píldora y relleno con la misma medida al 92 % de transparencia.

### Composición del devengado por grupo de recurso y año · P5
- **Campos:** eje X `Año Rótulo`; leyenda `Dim_FuenteRubro[GrupoRecurso]`; Y `[Devengado Total]`.
- **Cómo se lee:** cada columna suma 100 %. FONCOR, FONCOMUN y Canon salen por separado (D5). Por ejemplo, el canon
  pasó de 18.6 % (2021) a 31.4 % (2026).
- **Cómo recrearlo:**
  1. Insertar un **Gráfico de columnas 100 % apiladas** con esos campos.
  2. Leyenda desactivada. La leyenda es un cuadro de texto que agrupa los colores en transferencias (azules),
     recaudación propia (verdes) y otros recursos (gris y arena). Etiquetas solo en Canon y Recursos ordinarios.
  3. Editar interacciones: el segmentador de Año → "Ninguno".

### K8 · Cobertura de la recaudación propia por año · K8, P5
- **Campos:** eje X `Año Rótulo`; columnas `[Cobertura Recaudación Propia]`; línea `[Meta K8]`.
- **Cómo se lee:** la cobertura es lo recaudado en impuestos municipales y recursos directamente recaudados, dividido
  entre lo gastado con esos mismos rubros. La meta es la línea base 2021–2025 más 2 puntos.
- **Cómo recrearlo:** como el gráfico de avance por año de la página 1, con estas medidas (eje desde 0 sin fin fijo,
  eje secundario desactivado, etiquetas solo en las columnas y sin interacción con el segmentador de Año). El eje Y está
  oculto y 2026 va en tono claro porque es el año en curso.

### Recaudado frente a devengado por mes · P5, P2
- **Campos:** eje = jerarquía `Dim_Calendario[Jerarquía Calendario]` (Año → Trimestre → Mes), abierta en Mes;
  Y `[Recaudación Total]` y `[Devengado Total]`.
- **Cómo se lee:** sin filtro de año, cada mes suma los años 2021–2026 (octubre a diciembre no incluyen 2026). Cuando la
  línea del devengado está sobre la del recaudado, el gasto depende de otras fuentes
  (transferencias y saldos). Muestra también la estacionalidad del gasto (P2 descriptiva).
- **Cómo recrearlo:**
  1. Insertar un **Gráfico de líneas** con la jerarquía `Jerarquía Calendario` en el eje X.
  2. Agregar las dos medidas en Y.
  3. Bajar con el rastreo hasta Mes.
  4. Unidades: millones (así nunca sale la abreviatura "bn").
  5. Formato → Líneas → Tipo de línea: **Lineal**.

### K5 · Gasto del cuarto trimestre por año cerrado · K5, P2
- **Campos:** eje X `Año Rótulo`; columnas `[% Devengado T4]`; línea `[Meta K5]`.
- **Cómo se lee:** qué parte del gasto anual se concentra en octubre a diciembre. Si baja de un año a otro, el patrón
  de gastar a fin de año se está corrigiendo. 2026 sale vacío porque no ha cerrado.
- **Cómo recrearlo:** como el gráfico de avance por año de la página 1 (eje desde 0, oculto), con estas medidas.

---

## Página 4 · Gasto social e inversión (K4, K7, P4)

### Frase de hallazgo (`Hallazgo Pág 4`) · K4, K7
- **Campos:** `[Hallazgo Pág 4]`.
- **Cómo se lee:** gasto social y ejecución de proyectos, cada uno frente a su meta y con su estado.
- **Cómo recrearlo:** igual que la frase de la página 1.

### K4 · Gasto social por año frente a 45 % · K4
- **Campos:** eje X `Año Rótulo`; columnas `[% Gasto Social]`; línea `[Meta K4]`.
- **Cómo se lee:** el gasto social bajó de 57.3 % (2021) a cerca de 43–44 % desde 2023. Queda en "Alerta" frente a la
  meta de 45 % (D7).
- **Cómo recrearlo:** como el gráfico de avance por año de la página 1 (eje de 0 a 100 %).

### Devengado por función · K4, P1
- **Campos:** eje = jerarquía `Dim_ClasificadorFuncional[Jerarquía Funcional]` (Función → División → Grupo);
  X `[Devengado Total]`.
- **Cómo se lee:** en qué funciones se gasta más. Bajando un nivel se ve la división y el grupo funcional. Las
  funciones sociales son Saneamiento, Salud, Educación y Protección social.
- **Cómo recrearlo:**
  1. Insertar un **Gráfico de barras agrupadas** con la jerarquía en el eje Y y `Devengado Total` en X.
  2. Ordenar descendente.
  3. Etiquetas de datos en millones.

### Tarjetas K4 y K7 · K4, K7
- **Cómo se lee y cómo recrearlas:** igual que las tarjetas de la página 1.

### Dispersión: costo frente a avance financiero por proyecto · P4, K7
- **Campos:**
  - valores (detalle): `Dim_Proyecto[CUI_KEY]`;
  - X: suma de `CostoActualizado` (formato S/, eje en millones y **escala logarítmica**);
  - Y: suma de `AvanceFinancieroAcum` (formato 0.0 %, eje en %);
  - información sobre herramientas: el CUI (detalle), el nombre del proyecto (`NombreInversion`, Primero) y
    `[Devengado Total]`.
- **Filtros del visual:** `Devengado Total` no está en blanco; `EsProyecto` = verdadero.
- **Cómo se lee:** cada punto es un proyecto con gasto en el periodo filtrado. Abajo a la derecha están los proyectos
  caros y con poco avance: son los que más saldo concentran. El eje X es logarítmico: cada marca vale 10 veces la
  anterior, así se separan los proyectos pequeños, que en escala lineal se amontonaban junto al 0. El subtítulo
  (`Mensaje Proyectos`) dice cuántos proyectos hay.
- **Cuidado:** costo y avance son acumulados de toda la vida del proyecto. El filtro de devengado solo decide qué
  proyectos aparecen.
- **Cómo recrearlo:**
  1. Insertar un **Gráfico de dispersión**: Valores `CUI_KEY`; eje X `CostoActualizado` (Suma); eje Y
     `AvanceFinancieroAcum` (Suma); Información sobre herramientas: `NombreInversion` (Primero) y `Devengado Total`.
  2. Panel de filtros → este visual → `Devengado Total` → "no está en blanco".
  3. Filtro `EsProyecto` = Verdadero.
  4. Eje X: Unidades de visualización Millones; Escala logarítmica activada; título "Costo actualizado (S/ millones,
     escala logarítmica)". Eje Y: título "Avance financiero acumulado (%)".
  5. Subtítulo → **fx** → `Mensaje Proyectos`.

### Proyectos con mayor brecha entre costo y devengado · P4
- **Campos:** `CUI_KEY`, `NombreInversion` y la suma de `CostoActualizado`, `DevengadoAcumulado`,
  `BrechaCostoDevengado` y `AvanceFinancieroAcum`. Mismos filtros que la dispersión.
- **Cómo se lee:** la brecha es lo que falta ejecutar del costo del proyecto. Sirve a la OPMI para priorizar el cierre.
- **Cómo recrearlo:**
  1. Insertar una **Tabla** con los campos.
  2. Mismos filtros que la dispersión.
  3. Ordenar por Brecha, de mayor a menor.
  4. Totales desactivados (sumar avances no tiene sentido); anchos fijos; subtítulo → **fx** → `Mensaje Proyectos`.

---

## Página 5 · Detalle de UE (Obtener detalles; oculta)

- **Configuración:** campo de *Obtener detalles* `Dim_Entidad_UE[UE_Nombre]`, con "Mantener todos los filtros"
  activado. La página está oculta en modo lectura (en Desktop, en modo edición, las páginas ocultas siguen en la barra
  de pestañas con un ícono): solo se llega con clic derecho → Obtener detalles desde la tabla de UE o la matriz de la
  página 2, o desde la tabla de riesgo de la página 1.
- **Botón ← Atrás:** acción "Atrás". En Desktop se usa con Ctrl + clic.
- **Nombre de la UE:** tarjeta con `[Título Detalle UE]`. Si se abre la página sin *Obtener detalles*, dice "Llegue aquí
  con clic derecho → Obtener detalles sobre una UE".
- **Filtro de los visuales:** la serie mensual, las barras por grupo y la tabla de proyectos tienen el filtro de visual
  `_UE Elegida` = 1. Esa medida vale 1 solo si llegó UNA UE por *Obtener detalles*; si no, los visuales quedan vacíos
  en lugar de mostrar los totales de toda la región.
- **Devengado y recaudado por mes:** líneas por `MesNombre`. Es la serie mensual de la UE (P1, P5).
- **Devengado por grupo de recurso:** barras por `GrupoRecurso`. Muestra de qué fuentes depende la UE (P5).
- **Proyectos de la UE:** tabla de CUI con devengado en el periodo, costo y avance acumulado (P4).
- **Cómo recrear la página:**
  1. Duplicar una página y ocultarla.
  2. En *Obtener detalles*, arrastrar `UE_Nombre` y activar "Mantener todos los filtros".
  3. Desktop agrega solo un botón Atrás; ubicarlo arriba a la izquierda.
  4. Agregar los visuales y, en cada uno, el filtro de visual `_UE Elegida` "es" 1.

---

## Página 6 · Calidad de datos y notas (criterio 2 de la rúbrica)

- **Balance de registros (`qa_Calidad_Resumen`):** una fila por fuente (F1, F2 y F3) con: iniciales (filas del CSV
  nacional) · (±) ajustes estructurales (unpivot de 12 meses, agregación al grano del hecho, marco anual PIA/PIM) ·
  eliminados por motivo (fuera de Ica, nivel no incluido, duplicados, monto en cero o CUI vacío, meses después del corte)
  · finales · **Control** = iniciales + ajustes − eliminados − finales, que debe ser 0. Sirve para explicar el ETL.
  - Los eliminados "en cero" de F1 y F2 se cuentan en filas-mes (después del unpivot), por eso pueden ser muchos; el
    unpivot aparece como ajuste positivo y el balance cuadra.
- **Verificación de datos personales (`qa_PII`):** columnas y valores revisados. No hay correos ni DNI (Ley 29733).
- **Notas:**
  - fuente MEF, descargada el 07/12/2026;
  - corte setiembre de 2026;
  - exclusión del Gobierno Nacional (S/ 1,647.0 millones que también se ejecutan en Ica);
  - inclusión de la mancomunidad MANSURLA (registrada en Ica);
  - costo y avance de proyectos acumulados de toda su vida;
  - metas.
- **Cómo recrearla:**
  1. Dos **Tablas** con las columnas de `qa_Calidad_Resumen` (anchos fijos, 10 columnas) y `qa_PII`.
  2. Un **Cuadro de texto** con las notas.
  3. Sin segmentadores.

---

## Página 7 · Predicción 2026–2027 (P2 pronóstico, P3; criterios 5 y 6)

- **Página alta:** 1280 × 1640, ajustada al ancho; se recorre hacia abajo. Tiene la misma cabecera, la franja de
  segmentadores y la frase de hallazgo.
- **Sin segmentador de Año:** el pronóstico necesita la serie completa (2021-01 a 2026-09). En su lugar hay un aviso.
  Nivel, Provincia y Grupo de recurso siguen sincronizados con las otras páginas y filtran V1, V2 y la tabla de la
  prueba. La regresión (`Reg_Entrenamiento`, `Tab_*`) no tiene relaciones: no responde a los segmentadores.
- **Frase (`Hallazgo Pág 7`) · P2, P3:**
  - R² y WAPE de la prueba de la regresión;
  - la variable de mayor peso y la numérica de mayor peso (de `Tab_Coeficientes`);
  - el error del ETS (`MAPE Backtest ETS`), o el aviso de que faltan los 3 valores de V1.

### V1 · Prueba del pronóstico (backtesting) · P2
- **Campos:** eje `Dim_Calendario[FechaMes]` (campo, no jerarquía) con **eje continuo**; valor `[Devengado Total]`. Una
  sola medida, sin leyenda: si no, la opción Previsión no aparece.
- **Pronóstico: lo escribe el generador** (clave `pronostico: {longitud, omitir}` del YAML). PBIR guarda esos parámetros
  en `forecast.transform`, que el catálogo de `powerbi-report-author` no documenta (tipo "unknown"). Por eso se configuró
  primero a mano en V1 y el generador copia exactamente la forma que Desktop guardó (11/12/2026). V2 usa la misma forma
  con 15 y 0.
- **Cómo se lee:** la línea real llega hasta set-2026. El pronóstico "olvida" jul, ago y set y los vuelve a predecir;
  la distancia entre los dos es el error de la prueba.
- **Tarjeta "Error del pronóstico en la prueba":** `[MAPE Backtest ETS]`. Muestra "—" hasta copiar los 3 valores.
- **Tabla "Prueba: real frente a pronóstico V1":**
  - `Tab_Backtest_ETS[FechaMes]`;
  - `[Real Backtest ETS]`: devengado real de Ica, sin filtros;
  - `Tab_Backtest_ETS[Pronostico]`: lo que se copió de V1.

### V2 · Pronóstico oct-2026 a dic-2027 · P2 (K5)
- **Campos:** iguales que V1.
- **Pronóstico:** 15 meses, sin ignorar puntos, estacionalidad 12 e IC 95 %.
- **Cómo se lee:** línea del pronóstico con la banda sombreada del IC 95 %. Repite el pico de diciembre, y la banda se
  ensancha hacia 2027. Los totales (cierre de 2026 y 2027) se leen con la descripción emergente; ver
  `docs/analisis_prediccion.md`.

### Regresión: respaldo nativo (§5.3) · P3
Estos visuales se ven aunque la PC no tenga Python.
- **Nota:** "la regresión muestra asociaciones, no prueba causalidad…".
- **Coeficientes:** barras apiladas de `Tab_Coeficientes`:
  - categoría `Variable`; valor `Coeficiente`; color por `Efecto` (aumenta / reduce);
  - ordenadas por `Magnitud` (de mayor a menor peso);
  - la descripción emergente da `CambioPct`: el % de cambio del devengado.
- **Tarjetas:** `[R² Prueba]`, `[WAPE Prueba]`, `[MAE Prueba]` (millones por UE y mes) y `[R² Entrenamiento]`, desde
  `Tab_Metricas`.
- **Influenciadores clave:**
  - Analizar: `Reg_Entrenamiento[Devengado]` (suma).
  - Explicar por: Recaudado, Recaudado_t1, PIM, RatioInversion, NivelGobierno, FuentePrincipal, FuncionPrincipal y Mes.
  - Expandir por: SEC_EJEC y FechaMes, que fijan el grano UE × mes.
  - `Mes` es texto ("01"…"12") para que se trate como categoría.
- **Imagen fija:** `fase4/regresion_devengado.png`, registrada como recurso del informe (RegisteredResources). Es la
  misma figura que dibuja el visual de Python.

### Visual de Python · P3
- **Script:** `scripts/fase4/regresion_devengado.py`. El generador lo copia dentro del visual: es el mismo archivo que
  corre fuera de Power BI, así que hay una sola versión del script.
- **Campos (todos sin resumir, de `Reg_Entrenamiento`):** SEC_EJEC, FechaMes, Devengado, Recaudado, Recaudado_t1, PIM,
  RatioInversion, NivelGobierno, FuentePrincipal, FuncionPrincipal y Mes. SEC_EJEC y FechaMes evitan que Power BI junte
  filas repetidas.
- **Necesita:** Python con pandas, numpy, matplotlib y scikit-learn. En una PC sin Python solo este visual muestra un
  aviso; ver `fase4/PRUEBA_SIN_PYTHON.md`.

### Pasos manuales (una vez, en la PC del equipo)
1. **Python:** *Archivo → Opciones y configuración → Opciones → Scripts de Python* → elegir la carpeta de Python.
   - Antes, en una terminal, con **el mismo Python que eligió Power BI** (la carpeta de Opciones):
     `C:\Python314\python.exe -m pip install pandas numpy matplotlib scikit-learn`. Si a ese Python le falta un
     paquete, el visual muestra "Can't display this visual" con `ServiceError_ExecuteSemanticQueryTransformErrorKey`,
     sin decir qué paquete falta.
   - Al abrir el informe, si aparece "Habilitar objetos visuales de script", pulsar **Habilitar**.
2. **Pronóstico de V1** (solo si no aparece al abrir; normalmente ya viene del generador):
   1. Seleccionar V1 → panel *Visualizaciones* → ícono **Análisis** (lupa) → **Previsión** → Activar → *Opciones*:
      - Unidades = **Puntos**;
      - Longitud de la previsión = **3**;
      - Omitir los últimos = **3** puntos;
      - Intervalo de confianza = **95 %**;
      - Estacionalidad = **12** puntos (escribirlo; no dejarlo en automático).
   2. **Aplicar**.
3. **Pronóstico de V2:** igual, con longitud = **15**, omitir los últimos = **0**, IC **95 %** y estacionalidad **12**.
4. Si *Previsión* no aparece en el panel:
   - revisar que el eje sea `FechaMes` (campo, no jerarquía) y que el tipo de eje sea **Continuo**;
   - revisar que haya una sola medida y ninguna leyenda.
5. **Guardar** (Ctrl + S). Si se cambió algún parámetro, copiarlo a la clave `pronostico` del YAML; si no, se pierde al
   regenerar.
6. **Prueba del ETS:**
   1. Quitar los filtros de Nivel, Provincia y Grupo.
   2. Pasar el mouse por jul, ago y set de 2026 en la línea de pronóstico de V1.
   3. Copiar el valor **"Forecast 1"** de cada mes (no "Devengado"), en soles y sin separadores, en `fase4/backtest_ets.csv` (columna
      `Pronostico`).
   4. Cerrar Power BI y ejecutar `python scripts/fase1/generar_tmdl.py`.
   5. Abrir de nuevo: la tarjeta y la frase muestran el MAPE.
7. **Si la imagen no se ve:** *Insertar → Imagen* → `fase4/regresion_devengado.png`, en la misma posición
   (16, 768, 1248 × 424), y avisar.
8. **Si el visual de Python sale vacío o sin script:**
   1. Seleccionarlo → editor de scripts (abajo).
   2. Pegar el contenido de `scripts/fase4/regresion_devengado.py` → ▶ Ejecutar.
   3. Avisar.

### Cómo recrear la página a mano
1. Duplicar la página 6 para conservar la cabecera; en *Formato de página → Lienzo* poner alto 1640.
2. Copiar desde la página 1 los segmentadores Nivel, Provincia y Grupo (*Sincronizar* al pegar).
3. Insertar V1 y V2 (*Gráfico de líneas*), la tarjeta y la tabla de la prueba, las barras de coeficientes, las cuatro
   tarjetas, *Influenciadores clave*, la imagen y el visual de Python (*Objeto visual de Python*), con los campos de
   arriba.
4. Seguir los pasos manuales.

---

## Trazabilidad: preguntas y KPI → página y visual

| Código | Pregunta o KPI | Página · visual |
|---|---|---|
| P1 | UE y funciones con menor avance y PIM sin ejecutar | 2 · tabla de UE, barras por provincia, matriz nivel → provincia → UE, frase · 1 · avance por año · 4 · devengado por función · 5 · detalle |
| P2 | Concentración en el 4.º trimestre y su corrección | 3 · K5 por año, recaudado vs devengado mensual · 1 · tarjeta K5 |
| P2 | Pronóstico mensual 2027 con IC 95 % | 7 · V1 (prueba) + MAPE, V2 (pronóstico 15 meses), frase |
| P3 | Regresión: recaudación del mes y del mes anterior → devengado | 7 · coeficientes, tarjetas R²/WAPE/MAE, influenciadores clave, imagen, visual de Python, frase |
| P4 | Proyectos (CUI) con saldo y brecha costo–devengado | 4 · dispersión, tabla de brecha · 5 · proyectos de la UE |
| P5 | Dependencia de transferencias frente a recaudación propia | 3 · composición, tarjeta de transferencias, K8 (tarjeta y por año), recaudado vs devengado · 5 · devengado por grupo |
| P6 | Avance YTD frente a años anteriores y UE en riesgo | 1 · tarjetas K1 y K6, avance por mes, YTD vs SPLY, tabla de UE en riesgo, frase |
| K1 | % de avance de ejecución | 1 · tarjeta, avance por mes, avance por año · 2 · tabla de UE |
| K2 | Saldo no ejecutado / PIM | 1 · tarjeta · 2 · tabla de UE (saldo) |
| K3 | % de UE con avance < 70 % | 1 · tarjeta · 2 · frase |
| K4 | Participación del gasto social | 1 · tarjeta · 4 · K4 por año, tarjeta, frase |
| K5 | Concentración en el 4.º trimestre | 1 · tarjeta · 3 · K5 por año |
| K6 | Variación interanual | 1 · tarjeta, YTD vs SPLY, frase |
| K7 | % de ejecución de proyectos | 1 · tarjeta · 4 · tarjeta, dispersión, frase |
| K8 | Cobertura de la recaudación propia | 1 · tarjeta · 3 · tarjeta, K8 por año |

---

## Guion de demo (6 minutos)

1. **(0:00–0:40) Contexto.** Página 1; elegir Año = 2026 (el tablero abre sin selección): "Ejecución presupuestal del GORE Ica y las municipalidades,
   datos del MEF al corte de setiembre de 2026". Señalar la cabecera: periodo y corte.
2. **(0:40–1:40) Scorecard.**
   - Leer la frase de hallazgo y recorrer las tarjetas: K1 62.4 % en alerta frente a 65 %, K6 +26.1 % cumple, K7
     52.4 % no cumple.
   - Explicar que el color siempre va con texto y que K5 "no aplica" porque 2026 no ha cerrado.
   - Cambiar el Año a 2025: K1 84.5 %. Volver a 2026.
3. **(1:40–2:40) Página 2 · ¿quién se atrasa? (P1)**
   - Leer la frase.
   - Recorrer la matriz nivel → provincia → UE (abre desplegada).
   - Clic derecho en la UE con menor avance de la tabla de UE → **Obtener detalles** → página 5: serie mensual, fuentes
     y proyectos de esa UE. Volver con **Atrás**.
4. **(2:40–3:30) Página 3 · ¿de qué depende el gasto? (P5, K8)**
   - Composición por año: el canon sube a cerca de un tercio del gasto.
   - Las transferencias: 39.8 % en 2026 (41.9 % si se quita el filtro de año).
   - K8 frente a su meta.
   - K5 por año: concentración en el cuarto trimestre (parte descriptiva de P2).
5. **(3:30–4:20) Página 4 · gasto social e inversión (K4, K7, P4)**
   - K4 en alerta desde 2023.
   - La dispersión muestra los proyectos caros con poco avance; la tabla de brecha da la lista para la OPMI.
6. **(4:20–5:00) Página 6 · confianza en los datos.**
   - Balance de registros (control = 0 en F1, F2 y F3) y verificación de datos personales.
   - Alcance: Gobierno Nacional excluido (S/ 1,647.0 M), MANSURLA incluida.
7. **(5:00–6:00) Página 7 · predicción (P2, P3).**
   - Leer la frase.
   - V1: "el ETS oculta jul–set y los vuelve a predecir con un error de X %" (tarjeta MAPE).
   - V2: el pronóstico hasta dic-2027 con su banda del 95 %. Señalar el pico de diciembre y el cierre esperado de 2026.
   - Bajar a la regresión: pesan el mes (diciembre ×6) y el PIM; la recaudación casi nada (respuesta a P3).
   - Con PIA el R² de prueba cae de 0.61 a 0.42.
   - Cierre: "explica, no prueba causalidad"; si la PC no tiene Python, la imagen y las barras muestran lo mismo.

---

## Idioma de Power BI Desktop: "All", "Filter", "Total" y "bn" (A14)

Estos textos no vienen del informe ni del modelo:

- **"All"** (segmentador desplegable sin selección) y **"Filter"** (íconos y panel de filtros) los escribe Power BI
  Desktop en el **idioma de la aplicación**.
- **"Total"** de las tablas también depende del idioma, pero en español se escribe igual.
- **"bn"** es la abreviatura de miles de millones con la cultura en-US del modelo. El tablero ya fija "Millones" en los
  ejes y etiquetas de montos, y se quitó el árbol de descomposición (usaba unidades automáticas), así que no debería
  aparecer. Si aparece en un visual, ponerle Unidades de visualización = Millones y anotarlo en `informe/paginas.yaml`.

No se cambia la cultura del modelo (`en-US`): es la que da el punto decimal y la coma de miles de A10. Pasos manuales
para cada integrante del equipo (se guardan en su Power BI, no en el proyecto):

1. Archivo → Opciones y configuración → **Opciones**.
2. GLOBAL → **Configuración regional** → *Idioma de la aplicación*: **Español**. Aceptar y reiniciar Power BI Desktop.
3. ARCHIVO ACTUAL → **Configuración regional** → *Configuración regional para importar*: dejar **Inglés (Estados
   Unidos)**. No cambiarla a Español (Perú) ni Español (España).
4. Abrir el tablero y comprobar (por verificar en Power BI) que:
   - el segmentador dice "Todos" en lugar de "All";
   - las tarjetas siguen mostrando punto decimal (por ejemplo, K1 = 62.4 %).
   Si el punto decimal cambia a coma, volver el idioma de la aplicación a Inglés y aceptar "All" en la sustentación.
