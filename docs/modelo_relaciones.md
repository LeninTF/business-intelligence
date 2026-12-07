# Modelo de relaciones — esquema en constelación (Iteración 3)

```text
                              ┌──────────────────────────┐
                              │      Dim_Calendario      │  tabla de fechas marcada
                              │   PK Fecha (2021–2027)   │  2 556 filas
                              └─────┬──────────────┬─────┘
                                  1 │              │ 1
                                  * ▼              ▼ *
 ┌──────────────────────────┐ 1  * ┌──────────────────────┐   ┌───────────────────────┐
 │ Dim_ClasificadorFuncional├─────►│ Fact_GastoDevengado  │   │ Fact_IngresoRecaudado │
 │ PK ClasifFuncKey   (180) │      │ 175 542 filas        │   │ 15 280 filas          │
 └──────────────────────────┘      │ FK Fecha             │   │ FK Fecha              │
 ┌──────────────────────────┐ 1  * │ FK SEC_EJEC          │   │ FK SEC_EJEC           │
 │ Dim_Proyecto             ├─────►│ FK UBIGEO            │   │ FK UBIGEO             │
 │ PK CUI_KEY        (6 075)│      │ FK FuenteRubroKey    │   │ FK FuenteRubroKey     │
 └──────────────────────────┘      │ FK ClasifFuncKey     │   │ Recaudado             │
                                   │ FK CUI_KEY           │   └───────────▲───────────┘
                                   │ Devengado            │               │ *
                                   │ PIA_Anual · PIM_Anual│               │
                                   └──────────▲───────────┘               │
                                              │ *                         │
                                            1 │                         1 │
                    ┌─────────────────────────┴───────────────────────────┴──────┐
                    │   DIMENSIONES COMPARTIDAS (1 → * hacia LOS DOS hechos)     │
                    │    · Dim_Entidad_UE   PK SEC_EJEC          (61 UE)         │
                    │    · Dim_Ubigeo       PK UBIGEO            (43 ubigeos)    │
                    │    · Dim_FuenteRubro  PK FuenteRubroKey    (8 fuente/rubro)│
                    └────────────────────────────────────────────────────────────┘

 Tabla sin relaciones: _Medidas (solo guarda medidas)
 Tablas ocultas (staging): brz_Gasto_Ica · brz_Ingreso_Ica · brz_Proyectos_PI
 Tablas de control de calidad, sin relaciones: qa_PII · qa_Calidad · qa_Calidad_Resumen
```

Los números de filas vienen de `fase2/totales_esperados_modelo.csv` (datos hasta setiembre de 2026).

## Relaciones (10)

Todas son de **uno a muchos**, con la dimensión en el lado "uno". El filtro va en **una sola dirección**, de la dimensión al hecho. No hay relaciones bidireccionales, ni de muchos a muchos, ni inactivas.

| # | Dimensión (1) | Hecho (\*) | Columna |
|---|---|---|---|
| 1 | Dim_Calendario | Fact_GastoDevengado | Fecha |
| 2 | Dim_Calendario | Fact_IngresoRecaudado | Fecha |
| 3 | Dim_Entidad_UE | Fact_GastoDevengado | SEC_EJEC |
| 4 | Dim_Entidad_UE | Fact_IngresoRecaudado | SEC_EJEC |
| 5 | Dim_Ubigeo | Fact_GastoDevengado | UBIGEO |
| 6 | Dim_Ubigeo | Fact_IngresoRecaudado | UBIGEO |
| 7 | Dim_FuenteRubro | Fact_GastoDevengado | FuenteRubroKey |
| 8 | Dim_FuenteRubro | Fact_IngresoRecaudado | FuenteRubroKey |
| 9 | Dim_ClasificadorFuncional | Fact_GastoDevengado | ClasifFuncKey |
| 10 | Dim_Proyecto | Fact_GastoDevengado | CUI_KEY |

**¿Puede haber una ruta ambigua?** No.
- Las dimensiones no se relacionan entre sí. Por ejemplo, `Dim_Entidad_UE[UBIGEO_UE]` es solo un dato informativo y no tiene relación.
- Los dos hechos tampoco se relacionan entre sí.
- Por eso, entre cualquier dimensión y cualquier hecho hay **un solo camino**, y no hizo falta dejar ninguna relación inactiva.

## Por qué una constelación (para el informe y la sustentación)

1. **Hay dos procesos de negocio con granos distintos:**
   - **El gasto (F1):** unidad ejecutora × función × fuente/rubro × proyecto × mes.
   - **El ingreso (F2):** unidad ejecutora × fuente/rubro × mes.

   Si se juntaran en una sola tabla, el ingreso se repetiría en cada función y proyecto, y su total saldría inflado. Por eso cada proceso tiene su propia tabla de hechos.
2. **Comparten cuatro dimensiones** (Calendario, Entidad, Ubigeo y Fuente/Rubro). Gracias a eso, un mismo filtro de año, UE o rubro actúa sobre los dos hechos a la vez, y se puede calcular la **cobertura ingreso/gasto** (KPI K8, pregunta P5).
3. **Cada hecho, visto por separado, es una estrella:**
   - el gasto tiene 6 dimensiones;
   - el ingreso tiene 4.

   Así se cumple el requisito de 1 hecho y al menos 4 dimensiones, con el calendario marcado como tabla de fechas.
4. **Función y Proyecto no se conectan al ingreso, a propósito.** El MEF no registra el ingreso por función ni por proyecto. Por eso la medida `Ratio Cobertura Ingreso/Gasto` queda en blanco cuando se filtran esas dimensiones; así no muestra un cociente engañoso.
5. **El filtro va en una sola dirección.** Si fuera en las dos, un filtro de Función pasaría al ingreso a través de las dimensiones compartidas y daría totales falsos.
6. **El PIA y el PIM son semiaditivos:**
   - Power Query los deja en una sola fila por clave y año (`TipoRegistro = "Marco anual"`).
   - La medida `PIM Vigente` toma el valor del año aunque el visual muestre meses.

   Así, en un gráfico mensual, cada mes muestra el PIM del año, y el total de varios años no repite el PIM 12 veces.
