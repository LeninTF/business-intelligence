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
