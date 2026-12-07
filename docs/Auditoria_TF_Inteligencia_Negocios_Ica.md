# Auditoría técnica y estudio de viabilidad de datos
**Trabajo Final – Inteligencia de Negocios (100000I62N) · UTP · 2026-2**
**Opción B (Sector público peruano) · Alcance: Región Ica · Ventana: 2021–2026**

> **Fecha de corte de la verificación web:** 7 de diciembre de 2026.
> **Alcance de esta fase:** auditoría documental y selección de datos. No incluye código M, DAX, Python/R, diseño visual ni redacción de capítulos.

**Cómo leer las marcas de verificación**

| Marca | Significado |
|---|---|
| ✅ | Confirmado directamente en la ficha del portal (título, recursos, fechas o descripción). |
| ⚠️ | Estructura habitual o inferencia razonable que **no se pudo abrir a nivel de columna** (los CSV y diccionarios del MEF no se dejaron descargar desde el entorno de verificación). Debe confirmarse en la Semana 1 con el diccionario de datos oficial. |
| ❌ | Descartado o no cumple. |

---

## 1. Resumen ejecutivo de auditoría (Guía vs. Sílabo)

### 1.1 Veredicto en cinco puntos

1. **El dataset semilla (MEF – Devengado Mensual) es una buena tabla de hechos principal, pero no cumple solo la regla de "tres fuentes distintas".** Sus CSV anuales son particiones de una misma fuente, no fuentes distintas. La guía da como ejemplo "ventas, productos y clientes", o sea, entidades diferentes.
2. **La mejor arquitectura es combinar el semilla con dos datasets del mismo ecosistema MEF:** el de Ingreso Recaudado Mensual y el de Seguimiento de Proyectos de Inversión. Comparten llaves (unidad ejecutora, clasificadores, CUI), lo que reduce el riesgo de cruce y deja variables numéricas para la regresión.
3. **La predicción a futuro no está en la rúbrica.** Es un requisito que se añadió el equipo, así que debe "cobrar" puntos dentro de los criterios 4, 5 y 6. Si no se ancla ahí, es trabajo extra que no suma nota.
4. **Los visuales Python/R son el mayor riesgo técnico de nota.** La guía exige que el `.pbix` abra sin errores (si no, el criterio 5 vale 0), y esos visuales dependen de que la máquina del docente tenga Python/R. Hace falta un respaldo nativo.
5. **La guía tiene una contradicción de cronograma** (habla de "6 semanas y 3 avances", pero la tabla solo lista registro, entrega final y sustentación). Hay que aclararla con el docente en la Semana 1, porque cada avance faltante cuesta 1 punto.

### 1.2 Checklist por componente: Guía (rúbrica) × Sílabo

| # | Criterio de la rúbrica (pts) | Mínimo que exige la guía | Dónde se enseña en el sílabo | Exigencia implícita / brecha | Estado para Opción B-Ica |
|---|---|---|---|---|---|
| 1 | **Requerimientos y KPI (2)** | Usuario y decisión; ≥5 preguntas de negocio; ≥6 KPI con ficha (nombre, fórmula, unidad, frecuencia, meta, fuente) | U1 S2 (requerimientos, KPI, responsables); U1 S5 (Planeamiento estratégico, BSC, mapa estratégico, tableros) | La guía no pide BSC, pero el sílabo sí lo enseña. Ordenar los 6 KPI por perspectivas BSC da coherencia y es fácil de defender. Cada KPI necesita **meta**: en sector público, la meta natural es el % de avance de ejecución sobre PIM. | Viable. Las metas se pueden sacar del propio PIM. |
| 2 | **ETL y calidad (3)** | ≥3 fuentes conectadas; transformaciones documentadas; cuadro de calidad (iniciales, eliminados con motivo, finales) | U1 S2 (ETL); U1 S4 (limpieza, faltantes, filtros); U2 S7 (staging, mapeo, estandarización); U2 S8–S10 (conexión, limpieza, agregación, llaves, consolidación, integridad referencial) | Las particiones anuales **no** cuentan como fuentes distintas. El filtro Nacional→Ica debe aparecer como un paso más del cuadro de calidad (con su conteo). | Requiere ≥3 datasets distintos (ver sección 4). |
| 3 | **Modelo dimensional (3)** | Estrella: ≥1 hecho y ≥4 dimensiones; calendario marcado como tabla de fechas; relaciones 1:* con dirección de filtro justificada; diagrama y diccionario | U1 S3 (hechos, medidas, dimensiones, granularidad); U1 S4 (relaciones, jerarquías); U2 S6 (esquemas, diseño de fact table); U2 S10 (integridad referencial); U3 S13 (metadata de negocio vs técnica) | Con dos hechos (gasto e ingreso) el modelo pasa a ser una **constelación** con dimensiones compartidas. Es válido (S6, "esquemas de organización"), pero hay que justificarlo. **Trampa:** PIA y PIM son montos anuales que se repiten en cada mes; no se pueden sumar entre meses (son semiaditivos). | Viable con Calendario, Entidad/UE, Clasificador funcional, Fuente/Rubro y Ubigeo. |
| 4 | **Medidas DAX (3)** | ≥10 medidas correctas, con inteligencia de tiempo, explicadas | U1 S4 (métricas básicas); U3 S12 (Power Pivot) | **Brecha:** el sílabo no enseña explícitamente inteligencia de tiempo (YTD, año anterior, variación interanual, promedios móviles). El equipo tiene que aprenderla por su cuenta. Requiere un calendario continuo y grano mensual. | Viable. La serie mensual del MEF permite comparar contra el año anterior. |
| 5 | **Dashboard (4)** | ≥3 páginas (resumen ejecutivo, detalle, causas/segmentación); segmentadores; ≥1 jerarquía con drill down; tooltip personalizado; formato condicional; tarjetas KPI vs meta o periodo anterior; sin gráficos decorativos | U3 S13 (dashboards); U3 S16 (comunicación de insights, tipos de visual, storytelling); U1 S5 (tableros BSC) | La página de "causas" es el lugar natural para la regresión y el pronóstico. Si el `.pbix` no abre, este criterio vale 0. | Riesgo medio por los visuales Python/R (ver 1.4). |
| 6 | **Análisis y recomendaciones (3)** | Cada pregunta respondida con evidencia; ≥3 recomendaciones con KPI de seguimiento; limitaciones de los datos | U3 S14 (descriptivo, EDA); U3 S15 (predictivo, regresión); U3 S16 (storytelling) | Aquí "cobra" la predicción: la proyección para 2027 y el modelo de regresión sostienen las recomendaciones. Las limitaciones deben incluir 2026 incompleto y los supuestos del pronóstico. | Viable. |
| 7 | **Sustentación individual (2)** | 15 min con demo en vivo y 5 min de preguntas; todos exponen; cualquier integrante responde sobre cualquier parte | U3 S16 (storytelling); U3 S17 (ética) | Todos deben poder explicar el script de regresión y las decisiones de ETL, no solo quien los hizo. | Depende del equipo. |
| — | **Privacidad (transversal)** | Sin datos personales identificables (DNI, nombres, teléfonos, correos); si existen, eliminarlos o anonimizarlos | U3 **S17** (normativa y legislación sobre privacidad; buenas prácticas); S17 también (factores que afectan la recolección e interpretación) | La privacidad está en la **Semana 17**, no en la 16 (la 16 es visualización y storytelling). Marco legal peruano: Ley N.° 29733 y su nuevo reglamento (D.S. N.° 016-2024-JUS, vigente desde fines de marzo de 2025). | Cumplible: los datasets recomendados son agregados o institucionales. |

### 1.3 Penalidades y riesgos de nota

| Riesgo | Regla de la guía | Impacto | Mitigación |
|---|---|---|---|
| Avance no presentado | −1 punto por avance | Hasta −3 | Pedir al docente en la Semana 1 el calendario real de los 3 avances (ver brecha 1). |
| Retraso en la entrega final | −1 punto por día | Acumulable | Congelar el `.pbix` 48 h antes de la entrega. |
| `.pbix` no abre | Criterio 5 = 0 (hasta −4) | Crítico | Respaldo nativo de cada visual Python/R; probar el archivo en una PC "limpia" sin Python. |
| Plagio o dashboard copiado | Nota 0 | Crítico | Diseño propio; declarar el uso de IA en el anexo. |
| Participación no equitativa | Ajuste individual | Variable | Cuadro de participación firmado. |
| Mismo dataset que otro equipo | Prohibido sin autorización | Rechazo del registro | El devengado MEF es el ejemplo más obvio de la Opción B: diferenciarse con "Ica + multifuente" y registrarse temprano. |

### 1.4 Brechas e inconsistencias detectadas (Guía vs. Sílabo)

1. **Cronograma contradictorio (crítico).** La tabla de datos generales y la sección 6 dicen "6 semanas, 3 avances y una entrega final", pero la Tabla 3 solo lista: S1 Registro, S2 Entrega final, S3 Sustentación. Falta el detalle de los avances, y cada uno descuenta 1 punto si no se presenta. **Acción:** confirmar por escrito, en la Semana 1, qué contiene cada avance y en qué fecha se entrega.
2. **Peso de la nota en blanco.** La guía dice "[Completar según sílabo]". El sílabo fija **PROY = 40 %** del promedio final, evaluado en la **Semana 18**, como evaluación grupal (fórmula: 25 % PC1 + 25 % PC2 + 10 % PA + 40 % PROY; nota mínima aprobatoria 12; sin rezagado).
3. **La predicción no figura en la rúbrica.** Ningún criterio la exige. Para que sume nota hay que anclarla así:
   - **Criterio 4 (DAX):** medidas de inteligencia de tiempo (acumulado anual, mismo periodo del año anterior, variación interanual, promedio móvil, ritmo de ejecución). Es la base descriptiva sobre la que se apoya la proyección.
   - **Criterio 5 (Dashboard):** pronóstico nativo (ETS) en la página de causas o tendencia.
   - **Criterio 6 (Análisis):** el modelo de regresión de la Semana 15 justifica las recomendaciones.
4. **La inteligencia de tiempo no está en el temario.** La guía la exige y el sílabo no la cubre. Requiere un calendario continuo marcado como tabla de fechas y hechos con fecha (el primer día de cada mes, si el grano es mensual).
5. **Visuales Python/R frente a "el .pbix debe abrir sin errores".** El visual de Python o R solo se dibuja si el equipo que abre el archivo tiene el intérprete y las librerías instaladas; si no, el visual muestra error aunque el archivo abra. Además, este tipo de visual recibe un número limitado de filas y genera una imagen estática. **Respaldo obligatorio:** (a) el pronóstico nativo del panel de Análisis del gráfico de líneas, (b) un visual nativo de influenciadores clave o un árbol de descomposición, y (c) una tabla estática con los coeficientes del modelo y sus métricas (R², error), documentada en el informe.
6. **"Tres fuentes distintas" no se cumple con particiones anuales.** Los CSV 2021…2026 de un mismo dataset son una sola fuente. Hace falta, como mínimo, otro dataset con otra entidad de negocio (ingresos, proyectos, establecimientos, etc.).
7. **Semana de privacidad.** El encargo menciona la "Semana 16", pero en el sílabo la normativa de privacidad está en la **Semana 17** (sesiones 33–34). La 16 corresponde a visualización y data storytelling.
8. **BSC (U1 S5) no se pide en la guía.** Es una oportunidad: organizar los KPI por perspectivas (financiera/presupuestal, ciudadano, procesos internos, aprendizaje) fortalece los criterios 1 y 7.
9. **Ventana de 5 años frente a "mínimo 2 años".** Son compatibles: la ventana 2021–2026 cumple de sobra. Pero **2026 está incompleto** (hoy es 7 de diciembre de 2026): el último mes cerrado se debe definir explícitamente y los meses parciales se excluyen del entrenamiento del pronóstico.
10. **"Datos fuente o enlace" dentro del .zip.** Los CSV nacionales del MEF son muy pesados para un .zip de aula virtual. Conviene entregar los enlaces oficiales más un extracto ya filtrado a Ica.
11. **Fuga de información en la regresión (exigencia metodológica implícita de S15).** Usar compromiso o girado para "predecir" el devengado es circular: son etapas del mismo gasto. Las variables X deben conocerse **antes** del devengado (PIM, tipo de gasto, fuente, función, recaudación, características del proyecto).
12. **Detalle de forma.** La carátula de la plantilla dice "Lima – Perú"; el informe pide "lugar y año", así que debe decir Ica.

### 1.5 Marco conceptual para integrar la predicción (sin fórmulas)

| Capa | Técnica | Requisito de datos | Dónde puntúa | Precaución |
|---|---|---|---|---|
| Descriptiva-temporal | Medidas de inteligencia de tiempo (YTD, año anterior, variación interanual, promedio móvil 3/12 meses) | Calendario continuo; hecho con fecha mensual | Criterio 4 | PIA/PIM no se suman entre meses. |
| Predictiva 1: serie de tiempo | Pronóstico ETS nativo en gráfico de líneas, con estacionalidad de 12 meses; horizonte 2027 | ≥24 meses consecutivos sin huecos (ideal ≥48); una sola medida en el eje Y | Criterios 5 y 6 | Validar ocultando los últimos N meses (opción nativa de "ignorar últimos puntos") y reportar el error. Excluir el mes en curso. |
| Predictiva 2: regresión | Modelo multivariable de la Semana 15 en un visual Python/R, con respaldo nativo | Y numérica; X numéricas y categóricas a un grano común (p. ej., unidad ejecutora × mes) | Criterio 6 | Sin fuga de información; reportar R² y error; no confundir correlación con causalidad (S17). |

---

## 2. Evaluación técnica del dataset base (MEF – Devengado Mensual)

### 2.1 Ficha de diagnóstico

| Atributo | Hallazgo |
|---|---|
| **Nombre** | Presupuesto y Ejecución de Gasto – Devengado Mensual ✅ |
| **Enlace (ficha)** | https://www.datosabiertos.gob.pe/dataset/presupuesto-y-ejecuci%C3%B3n-de-gasto-%E2%80%93-devengado-mensual ✅ |
| **Publicador** | Ministerio de Economía y Finanzas (MEF), con datos tomados de la Consulta Amigable ✅ |
| **Cobertura declarada** | 2012–2026; Gobierno Nacional, Gobiernos Regionales y Gobiernos Locales ✅ |
| **Última actualización visible** | Fecha modificada: **2026-04-08** (fecha de lanzamiento: 2023-08-02) ✅ · ⚠️ Una fecha de abril de 2026 hace sospechar que el archivo 2026 podría no estar al día: verificar el último mes disponible al descargar. |
| **Licencia** | Abierta ("Other – Open") ✅ |
| **Etiquetas** | Consulta Amigable, devengado, Gasto ✅ |

**Archivos 2021–2026 (enlaces directos listados en la ficha) ✅**

| Año | Archivo | Enlace directo |
|---|---|---|
| 2021 | `2021-Gasto-Devengado.csv` | https://fs.datosabiertos.mef.gob.pe/datastorefiles/2021-Gasto-Devengado.csv |
| 2022 | `2022-Gasto-Devengado.csv` | https://fs.datosabiertos.mef.gob.pe/datastorefiles/2022-Gasto-Devengado.csv |
| 2023 | `2023-Gasto-Devengado.csv` | https://fs.datosabiertos.mef.gob.pe/datastorefiles/2023-Gasto-Devengado.csv |
| 2024 | `2024-Gasto-Devengado.csv` | https://fs.datosabiertos.mef.gob.pe/datastorefiles/2024-Gasto-Devengado.csv |
| 2025 | `2025-Gasto-Devengado-Mensual.csv` (también existe `-Diario`) | https://fs.datosabiertos.mef.gob.pe/datastorefiles/2025-Gasto-Devengado-Mensual.csv |
| 2026 | `2026-Gasto-Devengado-Mensual.csv` (también existe `-Diario`) | https://fs.datosabiertos.mef.gob.pe/datastorefiles/2026-Gasto-Devengado-Mensual.csv |
| — | Diccionario | https://fs.datosabiertos.mef.gob.pe/datastorefiles/Gasto_Devengado_Diccionario.csv |

> **Descarga fragmentada: SÍ.** Hay un CSV por año, así que se consolidan como carpeta (`Folder.Files` → `Table.Combine`).
> **Dos trampas de consolidación:**
> 1. **Nombres heterogéneos:** 2021–2024 no llevan sufijo; 2025–2026 tienen `-Mensual` y `-Diario`. Según la descripción del recurso 2025, "Mensual" se refiere a la **frecuencia de actualización**, no al grano. **Nunca hay que cargar ambos del mismo año** (se duplicaría el gasto). Regla: usar `-Mensual`; si el archivo 2026 Mensual está desactualizado, usar `-Diario` **en su lugar**.
> 2. **Encabezados:** confirmar con el diccionario que los nombres y tipos de columna sean idénticos entre años antes de combinar.

### 2.2 Estructura de campos: lo esperado frente a lo verificado

| Campo esperado por el equipo | Estado | Comentario |
|---|---|---|
| PIA, PIM | ✅ | La descripción del recurso 2025 lo menciona. |
| Compromiso, Devengado, Girado | ✅ | Ídem. |
| **Certificado** | ⚠️ | **No** aparece en la descripción del recurso. No se debe asumir; confirmar en el diccionario. |
| Año y mes | ⚠️ | Implícito en "Devengado Mensual". **Ojo:** en el dataset hermano de Ingreso, el MEF publica **cada mes como una columna**. Si el gasto viene igual, hace falta anular la dinamización (unpivot) para obtener filas por mes. |
| Departamento / pliego / unidad ejecutora | ⚠️ | Estructura habitual de la Consulta Amigable. Confirmar si el departamento es **el de la unidad ejecutora o el de la meta** (ver cuello de botella 5). |
| Función, fuente de financiamiento, genérica | ⚠️ | Estructura habitual; confirmar. |

### 2.3 Fortalezas

- **Serie mensual larga y continua.** De 2021-01 al último mes cerrado de 2026 hay unos 68–70 periodos, lo que supera holgadamente el rango pedido de 24–60.
- **Estacionalidad marcada.** El gasto público peruano suele concentrarse a fin de año, un patrón que el modelo ETS puede aprender con estacionalidad de 12 meses.
- **Volumen suficiente en Ica.** El grano (unidad ejecutora × clasificadores × mes) hace muy probable superar 10 000 filas solo con Ica ⚠️. Confirmarlo en el cuadro de calidad.
- **Llaves estándar** compartidas con los demás datasets del MEF (unidad ejecutora, clasificadores, fuente, código de proyecto).
- **Sin datos personales:** son datos institucionales y presupuestales.

### 2.4 Cuellos de botella

| # | Cuello de botella | Por qué importa | Estrategia (conceptual) |
|---|---|---|---|
| 1 | **Tamaño de archivo** (CSV nacionales) | Lentitud de la actualización y un `.pbix` pesado para la demo en vivo | Filtrar a Ica lo antes posible en la consulta, o usar un área de staging (Excel/SQL, permitidos por la guía como apoyo; S7 "staging area"). |
| 2 | **Granularidad mixta** | PIA y PIM son anuales, pero se repiten en filas mensuales | Tratarlos como medidas semiaditivas: el último valor del año, no la suma de los meses. |
| 3 | **Pocas variables explicativas numéricas** | La regresión necesita X cuantitativas; aquí casi todo es categórico o son etapas del mismo gasto (fuga de información) | Traer X externas: recaudación (Opción 5) y atributos de proyectos (Opción 4). |
| 4 | **Una sola fuente** | No cumple la regla de ≥3 fuentes | Integrar las Opciones 5 y 4 (sección 4). |
| 5 | **Definición de "Ica"** | El gasto de ministerios nacionales en Ica puede registrarse con la unidad ejecutora en Lima | Decidir y documentar: (a) unidades ejecutoras ubicadas en Ica (GORE Ica + municipalidades) o (b) gasto cuya meta está en Ica. Recomendado: (a), por simplicidad y por ser el "dueño" de la decisión. |
| 6 | **2026 incompleto** | Sesga el pronóstico y las comparaciones con el año anterior | Fijar el "último mes cerrado" y comparar acumulados del mismo periodo (YTD contra YTD). |

### 2.5 Estrategia de integración de ≥3 tablas (resumen; detalle en la sección 4)

| Fuente | Rol en el modelo | Llave de cruce con el semilla |
|---|---|---|
| **F1.** Gasto Devengado Mensual (semilla) | Hecho principal (≥10 000 filas en Ica) | — |
| **F2.** Ingreso Recaudado Mensual (MEF) | Segundo hecho y origen de las X de la regresión | Unidad ejecutora, año-mes, fuente o rubro ⚠️ |
| **F3.** Seguimiento de Proyectos de Inversión (MEF) | Dimensión Proyecto (CUI) y regresión transversal | Código de proyecto / CUI y unidad ejecutora ⚠️ |
| Dimensiones derivadas | Calendario, Entidad/UE, Clasificador funcional, Fuente/Rubro, Ubigeo | Se construyen a partir de F1–F3 |

---

## 3. Catálogo detallado de fuentes alternativas (Ica / Perú)

### Alternativa 1 · Contrataciones públicas — Órdenes de compra por Catálogos Electrónicos (Perú Compras) + complemento OECE

| Atributo | Detalle |
|---|---|
| **Enlace verificado** | https://www.datosabiertos.gob.pe/dataset/%C3%B3rdenes-de-compra-realizadas-trav%C3%A9s-de-los-cat%C3%A1logos-electr%C3%B3nicos-central-de-compras ✅ |
| **Segundo archivo del mismo publicador** | Órdenes de servicio: https://www.datosabiertos.gob.pe/dataset/%C3%B3rdenes-de-servicios-realizadas-trav%C3%A9s-de-los-cat%C3%A1logos-electr%C3%B3nicos-central-de-compras ✅ |
| **Entidad publicadora** | Central de Compras Públicas – PERÚ COMPRAS (adscrita al MEF) ✅ |
| **Última actualización visible** | Fecha modificada **2026-12-01**; lanzamiento 2022-05-12 ✅ |
| **Rango temporal** | **2022-01 → 2026-11** (un CSV por mes); diccionario en PDF; licencia ODC-BY ✅. ⚠️ **No incluye 2021**: la ventana real es de 59 meses. |
| **¿Descarga fragmentada?** | **SÍ, mensual:** unos 59 CSV de compras y otros tantos de servicios → `Folder.Files` + `Table.Combine` es obligatorio. |
| **Complemento OSCE/SEACE (OECE)** | Portal OCDS: https://contratacionesabiertas.oece.gob.pe/descargas (CSV anual comprimido en `.tar.gz`, licencia CC BY 4.0). El sitio no se pudo abrir directamente; su existencia, formato y última recolección (mayo de 2026) se verificaron en el registro de la Open Contracting Partnership. El OECE (antes OSCE) también tiene en la plataforma el dataset "Órdenes de Compra y/o Servicios" (2018 en adelante), pero no fue posible confirmar su fecha de actualización. |
| **Diseño de ≥3 tablas** | (1) Órdenes de compra; (2) Órdenes de servicio; (3) Gasto devengado MEF (semilla), agregado por entidad y mes. Llaves: **RUC de la entidad** ⚠️, **año-mes**, **departamento** ⚠️ y **catálogo/acuerdo marco** ⚠️. **Brecha:** el gasto MEF se identifica por unidad ejecutora y no por RUC, así que hace falta una tabla puente RUC ↔ unidad ejecutora (no se encontró una publicada). |
| **Serie mensual continua** | Monto contratado mensual de entidades de Ica, 2022-01 → 2026-11 (59 periodos). Cumple el mínimo de 24. |
| **Regresión (Y vs. X)** | **Y:** monto de la orden (o monto mensual por entidad). **X:** catálogo/acuerdo marco, tipo de entidad, nivel de gobierno, cantidad, mes, plazo de entrega ⚠️ (confirmar los campos en el PDF). |
| **Volumen Ica (≥10k)** | ⚠️ **En el límite.** A nivel nacional se emitieron más de 67 000 órdenes entre enero y agosto de 2026 (El Peruano); Ica es una fracción pequeña. Probablemente haya que sumar compras y servicios de 2022–2026 para llegar a 10 000. |
| **Privacidad** | ⚠️ Riesgo: proveedores **persona natural** (el RUC que empieza con 10 contiene el DNI, más el nombre). Hay que eliminar o anonimizar el RUC y el nombre de esos proveedores, o agregar por entidad. |

### Alternativa 2 · Salud — Atenciones SIS + RENIPRESS (SUSALUD)

| Atributo | Detalle |
|---|---|
| **Enlace verificado (hecho)** | https://www.datosabiertos.gob.pe/dataset/datos-de-atenciones-realizadas-los-asegurados-sis ✅ |
| **Enlace verificado (dimensión)** | https://www.datosabiertos.gob.pe/dataset/registro-nacional-de-entidades-prestadoras-de-servicios-de-salud-renipress ✅ |
| **Entidad publicadora** | Seguro Integral de Salud (SIS) · Superintendencia Nacional de Salud (SUSALUD) ✅ |
| **Última actualización visible** | SIS: fecha modificada **2026-06-09** (lanzamiento 2021-05-14) ✅ · RENIPRESS: fecha modificada **2026-11-30** (lanzamiento 2025-11-13) ✅ |
| **Rango temporal** | SIS: anual 2017–2020; **semestral desde 2021** (2021 S1 … 2025 S2) en ZIP ✅. **No hay 2026 todavía.** RENIPRESS: un CSV por mes, de abril a noviembre de 2026 (fotos del padrón) ✅. |
| **¿Descarga fragmentada?** | **SÍ:** 10 ZIP semestrales de SIS (2021–2025), que se descomprimen y luego se consolidan con `Folder.Files`. De RENIPRESS basta **una sola foto** (la más reciente) como dimensión. |
| **Campos verificados RENIPRESS** | 32 campos, entre ellos: código RENIPRESS, clasificación, tipo de establecimiento, departamento/provincia/distrito, **código de ubigeo**, DIRESA/red/microrred, **código y nombre de la unidad ejecutora**, categoría, estado, latitud/longitud ✅ |
| **Campos SIS** | La ficha describe región, provincia, distrito, IPRESS, nivel, etapa de vida, prestaciones y plan de seguro ✅. **Año, mes y número de atenciones** ⚠️: confirmar en el diccionario PDF, porque la serie mensual depende de ello. |
| **Diseño de ≥3 tablas** | (1) Atenciones SIS (hecho); (2) RENIPRESS (dimensión Establecimiento); (3) Gasto devengado MEF, función Salud (segundo hecho). Llaves: **código IPRESS** (SIS ↔ RENIPRESS; ⚠️ normalizar los ceros a la izquierda), **código de unidad ejecutora** (RENIPRESS ↔ MEF; es el puente que conecta producción con presupuesto) y **ubigeo**. |
| **Serie mensual continua** | Atenciones mensuales en Ica, **2021-01 → 2025-12 = 60 periodos** ⚠️ (si existe el campo mes). |
| **Regresión (Y vs. X)** | **Y:** atenciones mensuales por establecimiento. **X:** categoría (I-1…III), tipo y clasificación del establecimiento, plan de seguro, servicio, etapa de vida, ruralidad del distrito, devengado en salud de su unidad ejecutora (rezagado un mes). |
| **Volumen Ica (≥10k)** | Muy probable ✅/⚠️ (establecimientos × meses × servicio × etapa de vida). |
| **Privacidad** | SIS se describe como "información estadística" (agregada) ⚠️; confirmar que no haya ningún identificador personal. RENIPRESS solo tiene datos institucionales (los teléfonos e imágenes son del establecimiento; se pueden descartar). **Evitar** el dataset de SUSALUD de atenciones del sector privado: incluye fecha de nacimiento, sexo y ubigeo del paciente, que juntos son cuasi-identificadores. |

### Alternativa 3 · Educación — Matriculación y Trayectoria (MINEDU) + Padrón ESCALE

| Atributo | Detalle |
|---|---|
| **Enlace verificado** | https://www.datosabiertos.gob.pe/dataset/matriculaci%C3%B3n-y-trayectoria-estudiantil-2021-2024 ✅ |
| **Entidad publicadora** | Ministerio de Educación (MINEDU); fuente: SIAGIE ✅ |
| **Última actualización visible** | Fecha modificada **2025-08-06**; lanzamiento 2025-06-26; licencia ODC-BY ✅ |
| **Rango temporal** | Años lectivos **2021–2024** (4 CSV + metadatos DOCX + diccionario XLSX) ✅. **Faltan 2025 y 2026.** |
| **¿Descarga fragmentada?** | **SÍ, anual** (4 CSV) → `Folder.Files`. |
| **Campos verificados** | Datos agregados por servicio educativo: código modular, anexo, gestión, nivel, edad, sexo, nacionalidad, tipo de discapacidad, situación final, atraso escolar y conteos ✅ |
| **Complemento (dimensión)** | Padrón de instituciones educativas de ESCALE (código modular, ubigeo, gestión, nivel). Diccionario 2025 en escale.minedu.gob.pe ✅ |
| **Diseño de ≥3 tablas** | (1) Matrícula y trayectoria (hecho); (2) Padrón ESCALE (dimensión Institución); (3) Gasto MEF, función Educación (con las UGEL como unidades ejecutoras). Llaves: **código modular** (hecho ↔ padrón), **ubigeo** (padrón ↔ MEF/INEI), **UGEL ↔ unidad ejecutora** ⚠️ (requiere un mapeo manual). |
| **Serie mensual continua** | ❌ **No viable con datos propios:** son anuales (4 puntos). El pronóstico ETS solo sería posible sobre el gasto MEF en educación, no sobre los datos de MINEDU. |
| **Regresión (Y vs. X)** | **Fuerte en corte transversal.** **Y:** tasa de atraso escolar o de desaprobación por servicio educativo. **X:** gestión, nivel, área (urbano/rural), tamaño de la matrícula, % de estudiantes con discapacidad o extranjeros. |
| **Volumen Ica (≥10k)** | Probable (servicios × años × desagregaciones) ⚠️ |
| **Privacidad** | Datos agregados ✅, pero hay **riesgo de celdas pequeñas** (discapacidad o nacionalidad en escuelas rurales pequeñas). Aplicar una regla de supresión (por ejemplo, ocultar conteos menores de 5). |

### Alternativa 4 · Inversión pública (Invierte.pe) — Seguimiento de Proyectos de Inversión (MEF) · GORE Ica evaluado y descartado

| Atributo | Detalle |
|---|---|
| **Enlace verificado** | https://datosabiertos.gob.pe/dataset/seguimiento-de-proyectos-de-inversi%C3%B3n ✅ |
| **Entidad publicadora** | Ministerio de Economía y Finanzas (MEF), a partir de la Consulta Amigable de Seguimiento de Inversiones ✅ |
| **Última actualización visible** | El listado del grupo MEF lo describe como "2014 al 2026"; los recursos `2024-Seguimiento-PI.csv`, `2025-Seguimiento-PI.csv` y `2026-Seguimiento-PI.csv` están listados ✅. La fecha de modificación exacta **no se pudo leer** ⚠️. |
| **Contenido verificado** | Por proyecto: costo, ejecución acumulada al año anterior, PIA, PIM, compromiso, devengado y girado del año, por unidad ejecutora ✅ |
| **¿Descarga fragmentada?** | **SÍ, anual** (2021…2026) → `Folder.Files`. ⚠️ Cada archivo es una **foto anual**: la ejecución acumulada no se suma entre años. |
| **GORE Ica directo (descartado)** | En la plataforma, el GORE Ica solo tiene datasets pequeños o de otro tema: IGAFOM 2023 (9,48 KB) y "visitas al gobierno regional" 2018–2023 (7,5 MB). Este último registra visitas a funcionarios, con **riesgo de datos personales** de los visitantes, y queda fuera de la ventana 2024–2026 ❌. También se descarta el "Directorio de Operadores del Invierte.pe" (nombres de servidores públicos) ❌. |
| **Diseño de ≥3 tablas** | (1) Seguimiento de proyectos (dimensión o hecho Proyecto); (2) Gasto devengado mensual (semilla), filtrado a proyectos; (3) Ingreso recaudado (Alternativa 5) o un padrón de ubigeo. Llaves: **CUI** ↔ código de producto/proyecto del gasto ⚠️, **unidad ejecutora** y **departamento/ubigeo**. |
| **Serie mensual continua** | ⚠️ Débil con datos propios (fotos anuales). La serie mensual sale del semilla (gasto de proyectos por mes). |
| **Regresión (Y vs. X)** | **Corte transversal sólido.** **Y:** tasa de ejecución anual del proyecto (devengado del año / PIM). **X:** costo actualizado, PIM, función, nivel de gobierno, antigüedad del proyecto, ejecución acumulada previa. |
| **Volumen Ica (≥10k)** | ⚠️ En el límite si se usa sola (proyectos de Ica × 6 años). Como dimensión del semilla no necesita llegar a 10 000. |
| **Privacidad** | Sin datos personales ✅ |

### Alternativa 5 · Segundo dataset MEF — Presupuesto y Ejecución de Ingreso – Recaudado Mensual

| Atributo | Detalle |
|---|---|
| **Enlace verificado** | https://datosabiertos.gob.pe/dataset/presupuesto-y-ejecuci%C3%B3n-de-ingreso-%E2%80%93-recaudado-mensual ✅ |
| **Entidad publicadora** | Ministerio de Economía y Finanzas (MEF), a partir de la Consulta Amigable de Ingreso ✅ |
| **Última actualización visible** | La última fecha leída en el buscador es 2025-06-09, pero la ficha ya lista los recursos `2025-Ingreso-Recaudado-Diario.csv` y **`2026-Ingreso-Recaudado-Mensual.csv`** ✅. La fecha de la ficha probablemente es posterior; revalidarla al descargar ⚠️. |
| **Contenido verificado** | PIA, PIM y recaudado de las unidades ejecutoras de los tres niveles de gobierno ✅. **El recaudado viene en una columna por mes** ✅, así que hace falta anular la dinamización (unpivot) para obtener grano mensual. |
| **¿Descarga fragmentada?** | **SÍ, anual**, con la misma división Mensual/Diario desde 2023–2024 → `Folder.Files`, cargando **solo uno** de los dos por año. Diccionario: `Ingreso_Recaudado_Diccionario.csv` ✅. |
| **Diseño de ≥3 tablas** | (1) Ingreso recaudado (hecho); (2) Gasto devengado (semilla); (3) Seguimiento de proyectos (Alternativa 4). Llaves: **unidad ejecutora**, **año-mes**, **fuente de financiamiento/rubro** (por ejemplo, canon y regalías frente a recursos directamente recaudados) ⚠️ y **departamento**. Al venir del mismo sistema que el semilla, los códigos son homogéneos: es el cruce de menor riesgo. |
| **Serie mensual continua** | ✅ Recaudación mensual de Ica de 2021-01 al último mes cerrado de 2026 (unos 68–70 periodos). |
| **Regresión (Y vs. X)** | Aporta las **X numéricas que le faltan al semilla**. **Y (en el semilla):** devengado mensual por unidad ejecutora. **X:** recaudado del mes (o del mes anterior) por rubro, PIM, fuente, función, nivel de gobierno y mes del año. También admite una regresión propia, con Y = recaudación municipal. |
| **Volumen Ica (≥10k)** | Probable (unidades ejecutoras de Ica × clasificador de ingreso × años) ⚠️ |
| **Privacidad** | Sin datos personales ✅ |

---

## 4. Matriz comparativa y ranking ponderado

### 4.1 Criterios y pesos

| Código | Criterio | Peso | Justificación del peso |
|---|---|---|---|
| C1 | Disponibilidad y limpieza de la URL (descarga directa, fecha vigente, diccionario) | 15 % | Es condición necesaria, pero cualquier dato abierto la cumple de forma básica. |
| C2 | Volumen en Ica (≥10 000 en la tabla principal) | 20 % | Requisito duro de la guía. |
| C3 | Facilidad de cruce (≥3 tablas con llaves reales) | 20 % | Requisito duro de la guía (criterio 2, 3 pts). |
| C4 | Calidad para serie temporal mensual (24–60+ periodos) | 25 % | Es el requisito que más filtra opciones y sostiene ETS e inteligencia de tiempo. |
| C5 | Potencial para regresión multivariable | 20 % | Semana 15 y criterio 6. |

### 4.2 Puntuación (1 = muy débil · 5 = excelente)

| Opción | C1 URL | C2 Volumen | C3 Cruce | C4 Serie | C5 Regresión | **Total ponderado (/5)** | Rank |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| **A5** MEF Ingreso Recaudado Mensual | 4 | 4 | 5 | 5 | 4 | **4,45** | 1 |
| **A2** SIS Atenciones + RENIPRESS | 3 | 5 | 5 | 4 | 4 | **4,25** | 2 |
| **S** Semilla: MEF Gasto Devengado Mensual | 4 | 5 | 2 | 5 | 3 | **3,85** | 3 |
| **A1** Perú Compras (+ OECE) | 5 | 3 | 3 | 4 | 3 | **3,55** | 4 |
| **A4** MEF Seguimiento de Proyectos de Inversión | 4 | 3 | 5 | 2 | 4 | **3,50** | 5 |
| **A3** MINEDU Matriculación 2021–2024 | 4 | 4 | 4 | 1 | 4 | **3,25** | 6 |

**Claves de lectura**

- **S** cae en C3 solo porque, aislado, es una única fuente. Como hecho principal sigue siendo el mejor (volumen y serie).
- **A2** pierde en C1 por los ZIP semestrales y porque falta confirmar el campo mes, y en C4 porque aún no publica 2026.
- **A1** tiene la URL más limpia y actual, pero su volumen en Ica está en el límite, le falta 2021 y no tiene una llave directa al MEF.
- **A3** queda última solo por C4: sin datos mensuales no puede sostener el requisito de pronóstico.

### 4.3 Arquitecturas combinadas evaluadas

| Arquitectura | Composición | C1 | C2 | C3 | C4 | C5 | **Total** |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|
| **A · "Ejecución presupuestal de Ica" (RECOMENDADA)** | Semilla (hecho principal) + A5 (hecho ingreso) + A4 (dimensión Proyecto) | 4 | 5 | 5 | 5 | 5 | **4,85** |
| B · "Del presupuesto al servicio de salud" (alternativa) | Semilla filtrado a función Salud + A2 (SIS) + RENIPRESS | 3 | 5 | 4 | 4 | 5 | **4,25** |

### 4.4 Recomendación final para registrar en la Semana 1

**Registrar la Arquitectura A.** Las tres fuentes pertenecen a la familia "Consulta Amigable" del MEF: comparten unidad ejecutora, clasificadores y fuente de financiamiento, y el proyecto se cruza por CUI. Eso minimiza el riesgo de ETL y deja las dos predicciones bien alimentadas:

- **Serie de tiempo (ETS):** devengado mensual de Ica, de 2021-01 al último mes cerrado de 2026, con proyección a 2027.
- **Regresión:** Y = devengado mensual por unidad ejecutora; X = recaudación por rubro, PIM, función, fuente, nivel de gobierno y mes, más los atributos de proyecto en la variante transversal.

**Esquema conceptual del modelo (constelación con dimensiones compartidas):**

| Tabla | Tipo | Grano | Fuente |
|---|---|---|---|
| Fact_GastoDevengado | Hecho | Unidad ejecutora × clasificador × fuente × mes | Semilla |
| Fact_IngresoRecaudado | Hecho | Unidad ejecutora × clasificador de ingreso × rubro × mes | A5 |
| Dim_Calendario | Dimensión (tabla de fechas) | Día o mes, continuo 2021-01 → 2027-12 | Generada |
| Dim_Entidad (UE) | Dimensión | Unidad ejecutora (pliego, nivel de gobierno, sector) | S + A5 |
| Dim_ClasificadorFuncional | Dimensión con jerarquía (drill down) | Función → división → grupo | S |
| Dim_FuenteRubro | Dimensión | Fuente → rubro | S + A5 |
| Dim_Proyecto | Dimensión | CUI | A4 |
| Dim_Ubigeo | Dimensión con jerarquía | Departamento → provincia → distrito | Campos de S/A5; padrón INEI opcional |

**Datos sugeridos para el formulario de registro:**

- **Opción:** B, Sector público peruano.
- **Organización objetivo:** Gobierno Regional de Ica y gobiernos locales de la región.
- **Fuentes:**
  1. MEF – Gasto Devengado Mensual 2021–2026.
  2. MEF – Ingreso Recaudado Mensual 2021–2026.
  3. MEF – Seguimiento de Proyectos de Inversión 2021–2026.
- **Ámbito:** unidades ejecutoras ubicadas en el departamento de Ica.
- **Datos personales:** ninguno; los datasets son institucionales.

**Plan B:** si el docente prefiere un enfoque de servicios al ciudadano, la Arquitectura B (Salud) es la segunda mejor y reutiliza el mismo semilla.

### 4.5 Validaciones obligatorias en la Semana 1 (antes de comprometer el diseño)

| # | Validación | Si falla… |
|---|---|---|
| 1 | Abrir `Gasto_Devengado_Diccionario.csv` e `Ingreso_Recaudado_Diccionario.csv`: confirmar año/mes (¿filas o columnas?), departamento (¿de la UE o de la meta?), CUI y si existe el certificado | Ajustar la definición de "Ica" y el paso de unpivot |
| 2 | Confirmar el **último mes** disponible en `2026-Gasto-Devengado-Mensual.csv` | Usar `-Diario` 2026 **en lugar** de `-Mensual` |
| 3 | Contar las filas de Ica por año en el semilla (primer renglón del cuadro de calidad) | Bajar el filtro a nivel de unidad ejecutora o ampliar la ventana |
| 4 | Verificar el cruce CUI semilla ↔ Seguimiento PI (porcentaje de coincidencia) | Usar la unidad ejecutora como llave de respaldo |
| 5 | Preguntar al docente: (a) fechas y contenido de los 3 avances; (b) si acepta visuales Python/R; (c) si acepta un modelo en constelación | Activar los respaldos nativos (sección 1.4, punto 5) |
| 6 | Confirmar que ningún otro equipo registró el mismo dataset con el mismo alcance | Pasar a la Arquitectura B |

---

## Fuentes consultadas

**Documentos rectores del proyecto**
- Guía del Trabajo Final (`TF INTELIGENCIA DE NEGOCIO.docx`) y Sílabo 2026-2 (`INTELIGENCIADENEGOCIOS_undefined.pdf`), adjuntos por el equipo.

**Plataforma Nacional de Datos Abiertos (datosabiertos.gob.pe)**
- MEF – Presupuesto y Ejecución de Gasto – Devengado Mensual: https://www.datosabiertos.gob.pe/dataset/presupuesto-y-ejecuci%C3%B3n-de-gasto-%E2%80%93-devengado-mensual
- MEF – Recurso 2025-Gasto-Devengado-Mensual (descripción de campos): https://www.datosabiertos.gob.pe/dataset/presupuesto-y-ejecuci%C3%B3n-de-gasto-%E2%80%93-devengado-mensual/resource/b748a24e-1511-476d-852b
- MEF – Presupuesto y Ejecución de Ingreso – Recaudado Mensual: https://datosabiertos.gob.pe/dataset/presupuesto-y-ejecuci%C3%B3n-de-ingreso-%E2%80%93-recaudado-mensual
- MEF – Seguimiento de Proyectos de Inversión: https://datosabiertos.gob.pe/dataset/seguimiento-de-proyectos-de-inversi%C3%B3n
- PERÚ COMPRAS – Órdenes de compra por Catálogos Electrónicos: https://www.datosabiertos.gob.pe/dataset/%C3%B3rdenes-de-compra-realizadas-trav%C3%A9s-de-los-cat%C3%A1logos-electr%C3%B3nicos-central-de-compras
- PERÚ COMPRAS – Órdenes de servicio por Catálogos Electrónicos: https://www.datosabiertos.gob.pe/dataset/%C3%B3rdenes-de-servicios-realizadas-trav%C3%A9s-de-los-cat%C3%A1logos-electr%C3%B3nicos-central-de-compras
- SIS – Datos de Atenciones realizadas a los asegurados: https://www.datosabiertos.gob.pe/dataset/datos-de-atenciones-realizadas-los-asegurados-sis
- SUSALUD – RENIPRESS: https://www.datosabiertos.gob.pe/dataset/registro-nacional-de-entidades-prestadoras-de-servicios-de-salud-renipress
- MINEDU – Matriculación y Trayectoria Estudiantil 2021–2024: https://www.datosabiertos.gob.pe/dataset/matriculaci%C3%B3n-y-trayectoria-estudiantil-2021-2024
- GORE Ica – Visitas realizadas (descartado por datos personales): https://datosabiertos.gob.pe/dataset/visitas-realizadas-al-gobierno-regional-de-ica-gore-ica

**Otras fuentes**
- Registro de datos de la Open Contracting Partnership (OECE, portal OCDS): https://data.open-contracting.org/en/publication/135
- MINJUSDH – Nuevo Reglamento de la Ley N.° 29733 (D.S. N.° 016-2024-JUS): https://www.gob.pe/institucion/minjus/noticias/1067368-ejecutivo-aprueba-nuevo-reglamento-de-la-ley-de-proteccion-de-datos-personales
- El Peruano – Volumen nacional de órdenes de Perú Compras 2026: https://elperuano.pe/noticia/305096-peru-compras-s-962-millones-en-adquisiciones
