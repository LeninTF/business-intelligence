# Trabajo final — Inteligencia de Negocios (UTP Ica, Ing. de Sistemas, 2026-2)

Tablero en Power BI Desktop sobre la **ejecución presupuestal de la Región Ica** (GORE Ica y gobiernos
locales con unidades ejecutoras en el departamento de Ica), **2021–2026**, con datos abiertos del MEF:

| Fuente | Carpeta | Contenido |
|---|---|---|
| F1 Gasto Devengado Mensual | `datos/F1_Gasto/` | PIA, PIM y devengado por mes (12 columnas) |
| F2 Ingreso Recaudado Mensual | `datos/F2_Ingreso/` | Recaudado por mes (12 columnas) |
| F3 Seguimiento de Proyectos de Inversión | `datos/F3_Proyectos/` | Costo y ejecución por CUI |

- Diseño completo: `docs/Especificacion_Tecnica_TF_IN_Ica.md` (léelo antes de cada fase).
- Proyecto Power BI: `project/TF_BI.pbip`.
- Resultados de la Fase 0 (nombres reales de columnas, filtro Ica, corte 2026): `fase0/REPORTE_FASE0.md`
  y `fase0/config_propuesta.pq`. Esos nombres verificados reemplazan los supuestos de la especificación.

## Estructura y flujo de generación
- `datos_ica/`: copia filtrada a Ica de `datos/`, generada con `scripts\fase1\run.ps1` (`extraer_ica.py`).
  Trae `manifiesto.csv` con los conteos nacionales. No se versiona en git.
- **Fuentes del modelo semántico** (las únicas que se editan):
  - `scripts/fase1/etl.pq`: Power Query;
  - `modelo/tablas_calculadas.dax`: hechos y dimensiones;
  - `modelo/relaciones.txt`;
  - `modelo/medidas.dax`.
- **Un solo comando** las escribe en `project/TF_BI.SemanticModel/definition/`: `python scripts/fase1/generar_tmdl.py`,
  siempre con Power BI Desktop **CERRADO**. Lo que se edite a mano en Power BI se pierde al regenerar si no se copia a esas fuentes.
- **Fuentes del informe** (las únicas que se editan): `informe/paginas.yaml` (páginas, visuales, posiciones, campos,
  formato, filtros, sincronización) e `informe/tema.json`.
- **Un solo comando** escribe `project/TF_BI.Report/definition/pages/` y registra el tema: `python scripts/fase3/generar_informe.py`,
  siempre con Power BI Desktop **CERRADO**. Antes de escribir comprueba campos contra los `.tmdl` y la cuadrícula; al final
  ejecuta `powerbi-report-author validate`. Lo que se edite a mano en el informe desde Desktop se pierde al regenerar si
  no se copia al YAML.
- Orden al regenerar todo: primero `generar_tmdl.py` (modelo), luego `generar_informe.py` (informe).
- `fase3/` (tablero): `lista_revision.md` (valores esperados por visual) y `CAMBIOS_ESPECIFICACION.md`.
- `docs/guia_tablero.md`: guía de sustentación (visual por visual, trazabilidad P/K y guion de demo).
- `fase1/` (ETL) y `fase2/` (modelo): totales esperados, consultas de validación DAX y `CAMBIOS_ESPECIFICACION.md`, con las diferencias respecto de la especificación y los pendientes.
- `docs/diccionario_datos.md` y `docs/modelo_relaciones.md`: diccionario y diagrama del modelo final.
- Comprobar nombres de columnas: `python scripts/fase0/fase0.py --verificar-config`. Revisa `config_propuesta.pq` y `etl.pq`.

## Decisiones tomadas
- **D1** Filtro: `DEPARTAMENTO_EJECUTORA = "11"` y `NIVEL_GOBIERNO` en {R, M}. F3 se filtra solo por departamento.
- **D2** `pCorteManual = "2026-09"`: último mes completo común a F1 y F2.
- **D3** Ingresos sin marco anual: en `pMapaIngreso`, PIA y PIM valen `null`.
- **D4** `Dim_Proyecto` tiene un registro por CUI, solo para los CUI que aparecen en `brz_Gasto_Ica`, más "SIN_CUI". Usa el **último archivo** (`Anio`) de F3 en que aparece cada CUI:
  - Costo = MAX(`COSTO_ACTUALIZADO`), nunca SUM.
  - Devengado acumulado = SUMA de `EJECUCION_TOTAL` (`MONTO_EJECUCION_TOTAL`).
  - Avance financiero = devengado acumulado / costo.
- **D5** El rubro "15" es el grupo "FONCOR" y se marca como transferencia (`EsTransferencia`), igual que FONCOMUN ("07") y Canon ("18").
- **D7** Meta del K4 (participación del gasto social): ≥ 45 %.
- **D6** MANSURLA se queda dentro del filtro de Ica.
- **D8** Fecha de descarga de los datos del MEF: 07/12/2026.
- **D9** Informe de 6 páginas (Iteración 4): 1 Resumen, 2 Entidades, 3 Fuentes, 4 Social e inversión, 5 Detalle de UE
  (drill-through, oculta), 6 Calidad y notas. La predicción (P2 pronóstico, P3) es la Iteración 5 y se agrega al mismo YAML.
- Frases dinámicas con `FORMAT(…, "es-ES")`: es-PE usa punto decimal en Windows.
- `pValorTipoProyecto = "PROYECTO"`; `pAliasColumnas = {{"ANO_DOC","ANO_EJE"}}`; UTF-8 (65001), separador coma.

## Reglas permanentes
1. **No modificar, mover ni renombrar nada dentro de `datos/`.** Solo lectura.
2. **No inventar nombres de columnas ni códigos.** Todo nombre usado en M, DAX o scripts debe existir en los
   archivos (ver `fase0/esquema_por_archivo.csv`). Lo ambiguo se marca "⚠️ POR CONFIRMAR" con el motivo.
3. **No usar Girado, Compromiso ni Certificado como variables predictoras** (son parte del mismo flujo del
   devengado; usarlos sería fuga de información).
4. **Filtro territorial = Ica**: código de departamento `11` / nombre `ICA`, niveles de gobierno R y M.
5. **Ventana temporal = 2021–2026.**
6. Los CSV son nacionales y pesados (F1 ≈ 2,7 GB por año): leerlos en streaming, nunca completos en memoria.
7. Scripts en `scripts/faseN/` (reproducibles con un solo comando, con `requirements.txt`); resultados en `faseN/`.
8. Avanzar de fase solo cuando el equipo lo pida. Escribir en español sencillo.
