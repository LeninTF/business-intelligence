# =============================================================================
# Visual de Python · Regresión lineal multivariable del Devengado mensual
# TF Inteligencia de Negocios · UTP 2026-2 · GORE Ica y municipalidades (Semana 15)
#
# EN POWER BI: Power BI crea automáticamente el DataFrame "dataset" con los campos
#   arrastrados al visual. SEC_EJEC y FechaMes son obligatorios: Power BI elimina
#   filas duplicadas y estas dos columnas hacen única cada fila (grano UE x mes).
# FUERA DE POWER BI: lee "reg_entrenamiento.csv" (exportado desde una tabla del
#   informe con "Exportar datos"), guarda la figura y exporta coeficientes y
#   métricas a CSV para el respaldo nativo. Sin ese archivo usa datos sintéticos
#   solo para comprobar que el script corre.
# Sin fuga de información: no se usan Girado, Compromiso ni Certificado.
# =============================================================================
import os

import numpy as np
import pandas as pd
import matplotlib

EN_POWER_BI = "dataset" in globals()
if not EN_POWER_BI:
    matplotlib.use("Agg")  # sin ventana: la figura se guarda como PNG
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

# ---------------------------------------------------------------- 1. Configuración
COL_Y = "Devengado"
COL_FECHA = "FechaMes"
COLS_NUM = ["Recaudado", "Recaudado_t1", "PIM", "RatioInversion"]  # cambiar "PIM" por "PIA" para la prueba ex ante
COLS_CAT = ["NivelGobierno", "FuentePrincipal", "FuncionPrincipal", "Mes"]
MONTOS_LOG = ["Recaudado", "Recaudado_t1", "PIM", "PIA"]           # montos que se pasan a escala logarítmica
USAR_LOG = True        # log(1+x) reduce el peso de las UE muy grandes (GORE frente a distritos pequeños)
MESES_PRUEBA = 12      # los últimos 12 meses se reservan para validar (separación temporal, sin mezclar)
TOP_COEF = 15


def datos_sinteticos(semilla: int = 7) -> pd.DataFrame:
    """Datos de demostración con la misma estructura que Reg_Entrenamiento."""
    rng = np.random.default_rng(semilla)
    fechas = pd.date_range("2021-01-01", "2026-11-01", freq="MS")
    filas = []
    for i in range(25):
        nivel = "R" if i < 5 else "M"
        pim = rng.uniform(2e7, 3e8) if nivel == "R" else rng.uniform(3e6, 6e7)
        ratio = rng.uniform(0.1, 0.7)
        funcion = rng.choice(["EDUCACION", "SALUD", "TRANSPORTE", "SANEAMIENTO"])
        fuente = rng.choice(["RECURSOS ORDINARIOS", "RECURSOS DETERMINADOS"])
        rec_prev = 0.0
        for f in fechas:
            estacional = 2.2 if f.month == 12 else (0.6 if f.month <= 2 else 1.0)
            rec = max(0.0, pim * 0.01 * rng.lognormal(0, 0.4))
            dev = max(1.0, pim / 12 * estacional * (0.7 + 0.2 * ratio) + 0.8 * rec_prev
                      + rng.normal(0, pim * 0.005))
            filas.append({"SEC_EJEC": f"{i:06d}", "FechaMes": f, "Devengado": dev,
                          "Recaudado": rec, "Recaudado_t1": rec_prev, "PIM": pim,
                          "RatioInversion": ratio, "NivelGobierno": nivel,
                          "FuentePrincipal": fuente, "FuncionPrincipal": funcion,
                          "Mes": f.month})
            rec_prev = rec
    return pd.DataFrame(filas)


# ---------------------------------------------------------------- 2. Datos
if EN_POWER_BI:
    df = dataset.copy()  # noqa: F821  (variable creada por Power BI)
elif os.path.exists("reg_entrenamiento.csv"):
    df = pd.read_csv("reg_entrenamiento.csv")
else:
    df = datos_sinteticos()

df[COL_FECHA] = pd.to_datetime(df[COL_FECHA], errors="coerce", dayfirst=True)
for c in [COL_Y] + COLS_NUM:
    df[c] = pd.to_numeric(df[c], errors="coerce")
for c in ("Recaudado", "Recaudado_t1"):
    if c in df.columns:
        df[c] = df[c].fillna(0)
if "Mes" in df.columns:
    df["Mes"] = pd.to_numeric(df["Mes"], errors="coerce").fillna(0).astype(int).astype(str)
for c in COLS_CAT:
    df[c] = df[c].astype(str).str.strip().replace({"": "SIN DATO", "nan": "SIN DATO", "None": "SIN DATO"})

df = df.dropna(subset=[COL_FECHA, COL_Y] + COLS_NUM)
df = df[df[COL_Y] > 0].sort_values(COL_FECHA).reset_index(drop=True)

# ---------------------------------------------------------------- 3. Variables
y = np.log1p(df[COL_Y]) if USAR_LOG else df[COL_Y]
X_num = df[COLS_NUM].copy()
if USAR_LOG:
    for c in COLS_NUM:
        if c in MONTOS_LOG:
            X_num[c] = np.log1p(X_num[c].clip(lower=0))
X_cat = pd.get_dummies(df[COLS_CAT], drop_first=True, dtype=float)  # categoría base = la primera
X = pd.concat([X_num, X_cat], axis=1)

# Separación temporal: entrenar con el pasado, validar con los últimos meses
ultima = df[COL_FECHA].max()
inicio_prueba = ultima - pd.DateOffset(months=MESES_PRUEBA - 1)
es_prueba = (df[COL_FECHA] >= inicio_prueba).to_numpy()
if es_prueba.sum() < 10 or (~es_prueba).sum() < 30:
    raise ValueError("Muy pocas filas para separar entrenamiento y prueba: revise el filtro del visual.")

# Estandarización de las numéricas con la media y desviación del ENTRENAMIENTO (coeficientes comparables)
media = X.loc[~es_prueba, COLS_NUM].mean()
desv = X.loc[~es_prueba, COLS_NUM].std(ddof=0).replace(0, 1)
X[COLS_NUM] = (X[COLS_NUM] - media) / desv

# ---------------------------------------------------------------- 4. Modelo y métricas
modelo = LinearRegression()
modelo.fit(X[~es_prueba], y[~es_prueba])
pred = pd.Series(modelo.predict(X), index=df.index)

r2_ent = r2_score(y[~es_prueba], pred[~es_prueba])
r2_pru = r2_score(y[es_prueba], pred[es_prueba])
real_soles = df[COL_Y]
pred_soles = (np.expm1(pred) if USAR_LOG else pred).clip(lower=0)
mae_pru = mean_absolute_error(real_soles[es_prueba], pred_soles[es_prueba])

coef = (pd.DataFrame({"Variable": X.columns, "Coeficiente": modelo.coef_})
          .assign(Magnitud=lambda d: d["Coeficiente"].abs())
          .sort_values("Magnitud", ascending=False)
          .drop(columns="Magnitud")
          .reset_index(drop=True))
coef["Efecto"] = np.where(coef["Coeficiente"] > 0, "Aumenta el devengado", "Reduce el devengado")

metricas = pd.DataFrame({
    "Metrica": ["R2 entrenamiento", "R2 prueba", "MAE prueba (S/ por UE-mes)", "Filas entrenamiento",
                "Filas prueba", "Inicio prueba", "Escala", "Intercepto"],
    "Valor": [round(r2_ent, 4), round(r2_pru, 4), round(mae_pru, 2), int((~es_prueba).sum()),
              int(es_prueba.sum()), inicio_prueba.strftime("%Y-%m"), "log(1+x)" if USAR_LOG else "soles",
              round(float(modelo.intercept_), 4)],
})

# ---------------------------------------------------------------- 5. Gráfico
fig, ejes = plt.subplots(1, 3, figsize=(18, 6))

top = coef.head(TOP_COEF).iloc[::-1]
ejes[0].barh(top["Variable"], top["Coeficiente"],
             color=["#2E7D32" if v > 0 else "#C62828" for v in top["Coeficiente"]])
ejes[0].axvline(0, color="grey", linewidth=0.8)
ejes[0].set_title(f"Top {TOP_COEF} coeficientes\n(numéricas estandarizadas"
                  f"{'; Y y montos en log' if USAR_LOG else ''})", fontsize=10)
ejes[0].tick_params(axis="y", labelsize=8)

r_p, p_p = real_soles[es_prueba] / 1e6, pred_soles[es_prueba] / 1e6
lim = float(max(r_p.max(), p_p.max())) * 1.05
ejes[1].scatter(r_p, p_p, s=14, alpha=0.6, color="#1565C0")
ejes[1].plot([0, lim], [0, lim], linestyle="--", color="grey", linewidth=1)
ejes[1].set_xlim(0, lim)
ejes[1].set_ylim(0, lim)
ejes[1].set_xlabel("Real (millones S/)")
ejes[1].set_ylabel("Predicho (millones S/)")
ejes[1].set_title(f"Real vs. predicho · prueba (últimos {MESES_PRUEBA} meses)", fontsize=10)

serie = (pd.DataFrame({"Fecha": df[COL_FECHA], "Real": real_soles, "Predicho": pred_soles})
           .groupby("Fecha").sum() / 1e6)
ejes[2].plot(serie.index, serie["Real"], label="Real", color="#263238")
ejes[2].plot(serie.index, serie["Predicho"], label="Predicho", color="#EF6C00", linestyle="--")
ejes[2].axvspan(inicio_prueba, ultima, color="#FFE0B2", alpha=0.5, label="Periodo de prueba")
ejes[2].set_title("Devengado mensual agregado (millones S/)", fontsize=10)
ejes[2].legend(loc="upper left", fontsize=8)

fig.suptitle(f"Regresión lineal multivariable · R² entrenamiento = {r2_ent:.2f} · R² prueba = {r2_pru:.2f} · "
             f"MAE prueba = S/ {mae_pru / 1e6:,.2f} M por UE-mes · n = {len(df):,}", fontsize=12)
fig.tight_layout(rect=[0, 0, 1, 0.93])

# ---------------------------------------------------------------- 6. Exportación para el respaldo nativo
if not EN_POWER_BI:
    coef.to_csv("coeficientes_regresion.csv", index=False, encoding="utf-8-sig")
    metricas.to_csv("metricas_regresion.csv", index=False, encoding="utf-8-sig")
    fig.savefig("regresion_devengado.png", dpi=150)
    print(metricas.to_string(index=False))
    print(coef.head(TOP_COEF).to_string(index=False))

plt.show()
