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

## Estructura (desde la Iteración 2)
- `datos_ica/`: copia filtrada a Ica de `datos/`, generada con `scripts\fase1\run.ps1` (`extraer_ica.py`).
  Trae `manifiesto.csv` con los conteos nacionales. No se versiona en git.
- `scripts/fase1/etl.pq`: **fuente única** del código Power Query. `generar_tmdl.py` lo escribe en
  `project/TF_BI.SemanticModel/definition/`, siempre con Power BI Desktop CERRADO.
- `project/TF_BI.Report/`: el informe. No se toca desde scripts.
- `fase1/`: `totales_esperados.csv`, `consultas_validacion.dax` y `CAMBIOS_ESPECIFICACION.md`. Las diferencias con §2 y los pendientes van ahí.
- Comprobar nombres de columnas: `python scripts/fase0/fase0.py --verificar-config`. Revisa `config_propuesta.pq` y `etl.pq`.

## Decisiones tomadas
- **D1** Filtro: `DEPARTAMENTO_EJECUTORA = "11"` y `NIVEL_GOBIERNO` en {R, M}. F3 se filtra solo por departamento.
- **D2** `pCorteManual = "2026-09"`: último mes completo común a F1 y F2.
- **D3** Ingresos sin marco anual: en `pMapaIngreso`, PIA y PIM valen `null`.
- **D4** F3: se usa `EJECUCION_TOTAL = MONTO_EJECUCION_TOTAL`; ya no se usa `DEV_ACUM_ANT`. El costo es MAX por CUI, porque se repite en cada fila.
- **D5** FONCOR (rubro 15): por decidir. **D7** Meta de K4: por decidir.
- **D6** MANSURLA se queda dentro del filtro de Ica.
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
