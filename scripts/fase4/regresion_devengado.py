# =============================================================================
# Regresión lineal multivariable del devengado mensual (Iteración 5 · §5.2)
# TF Inteligencia de Negocios · UTP 2026-2 · GORE Ica y municipalidades (Semana 15)
# Adaptado de docs/regresion_devengado.py a las columnas reales de Reg_Entrenamiento.
#
# EN POWER BI (visual de Python): Power BI crea el DataFrame "dataset" con los campos del visual.
#   SEC_EJEC y FechaMes son obligatorios: Power BI quita las filas duplicadas y esas dos columnas hacen única
#   cada fila (grano UE x mes). Solo dibuja; necesita pandas, numpy, matplotlib y scikit-learn.
# FUERA DE POWER BI: lee fase4/reg_entrenamiento.csv (scripts/fase4/reg_entrenamiento.py) y escribe en fase4/:
#   coeficientes_regresion.csv, metricas_regresion.csv, regresion_devengado.png, robustez_pia.csv,
#   correlaciones_fuga.csv y, si statsmodels está instalado, ets_statsmodels.csv (contraste del ETS).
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

# ---------------------------------------------------------------- 1. Configuración
COL_Y = "Devengado"
COL_FECHA = "FechaMes"
COLS_NUM = ["Recaudado", "Recaudado_t1", "PIM", "RatioInversion"]   # prueba de robustez: PIM -> PIA
COLS_CAT = ["NivelGobierno", "FuentePrincipal", "FuncionPrincipal", "Mes"]
MONTOS_LOG = {"Recaudado", "Recaudado_t1", "PIM", "PIA"}            # montos en log(1+x): el GORE pesa 100 veces un distrito
MESES_PRUEBA = 12      # los últimos 12 meses (2025-10 a 2026-09) se reservan para la prueba, sin mezclar
TOP_COEF = 15
UMBRAL_FUGA = 0.95     # correlación con Y que haría sospechar fuga de información
ETIQUETA = {"Recaudado": "Recaudado del mes", "Recaudado_t1": "Recaudado del mes anterior", "PIM": "PIM del año",
            "PIA": "PIA del año", "RatioInversion": "Ratio de inversión", "NivelGobierno": "Nivel",
            "FuentePrincipal": "Fuente", "FuncionPrincipal": "Función", "Mes": "Mes"}


def preparar(df):
    df = df.copy()
    df[COL_FECHA] = pd.to_datetime(df[COL_FECHA], errors="coerce")
    for c in [COL_Y] + COLS_NUM + ["PIA"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in ("Recaudado", "Recaudado_t1", "RatioInversion"):
        df[c] = df[c].fillna(0)
    df["Mes"] = pd.to_numeric(df["Mes"], errors="coerce").fillna(0).astype(int).astype(str)
    for c in COLS_CAT:
        df[c] = df[c].astype(str).str.strip().replace({"": "SIN DATO", "nan": "SIN DATO", "None": "SIN DATO"})
    df = df.dropna(subset=[COL_FECHA, COL_Y] + COLS_NUM)
    return df[df[COL_Y] > 0].sort_values([COL_FECHA, "SEC_EJEC"]).reset_index(drop=True)


def indicadores(real, pred):
    e = real - pred
    return {"R2": 1 - (e ** 2).sum() / ((real - real.mean()) ** 2).sum(), "MAE": e.abs().mean(),
            "RMSE": float(np.sqrt((e ** 2).mean())), "WAPE": e.abs().sum() / real.abs().sum()}


def ajustar(df, cols_num):
    """Ajusta con el pasado y evalúa con los últimos MESES_PRUEBA meses. Devuelve modelo, predicción y tablas."""
    y = np.log1p(df[COL_Y])
    X_num = df[cols_num].copy()
    for c in cols_num:
        if c in MONTOS_LOG:
            X_num[c] = np.log1p(X_num[c].clip(lower=0))
    X_cat = pd.get_dummies(df[COLS_CAT], prefix_sep="=", drop_first=True, dtype=float)  # base = primera categoría
    X = pd.concat([X_num, X_cat], axis=1)

    ultima = df[COL_FECHA].max()
    inicio = ultima - pd.DateOffset(months=MESES_PRUEBA - 1)
    prueba = (df[COL_FECHA] >= inicio).to_numpy()
    if prueba.sum() < 10 or (~prueba).sum() < 30:
        raise ValueError("Muy pocas filas para separar entrenamiento y prueba: revise los filtros del visual.")
    # numéricas estandarizadas con la media y la desviación del ENTRENAMIENTO: coeficientes comparables
    media, desv = X.loc[~prueba, cols_num].mean(), X.loc[~prueba, cols_num].std(ddof=0).replace(0, 1)
    X[cols_num] = (X[cols_num] - media) / desv

    modelo = LinearRegression().fit(X[~prueba], y[~prueba])
    pred_log = pd.Series(modelo.predict(X), index=df.index)
    pred = np.expm1(pred_log).clip(lower=0)

    filas = []
    for conjunto, m in (("Entrenamiento", ~prueba), ("Prueba", prueba)):
        ind = indicadores(df[COL_Y][m], pred[m])
        ind["R2 (escala log)"] = indicadores(y[m], pred_log[m])["R2"]
        ind["Filas"] = int(m.sum())
        filas += [{"Metrica": k, "Conjunto": conjunto, "Valor": round(float(v), 6)} for k, v in ind.items()]
    metricas = pd.DataFrame(filas)

    def nombre(col):
        if "=" in col:
            var, val = col.split("=", 1)
            return f"{ETIQUETA[var]}: {val}"
        return ETIQUETA[col]
    coef = pd.DataFrame({"Variable": [nombre(c) for c in X.columns],
                         "Tipo": ["Numérica (log, estandarizada)" if c in MONTOS_LOG else
                                  "Numérica (estandarizada)" if c in cols_num else "Categoría" for c in X.columns],
                         "Coeficiente": modelo.coef_})
    coef["CambioPct"] = np.expm1(coef["Coeficiente"])   # % de cambio del devengado por +1 desviación o frente a la base
    coef["Magnitud"] = coef["Coeficiente"].abs()
    coef["Efecto"] = np.where(coef["Coeficiente"] > 0, "Aumenta el devengado", "Reduce el devengado")
    coef = coef.sort_values("Magnitud", ascending=False).reset_index(drop=True)
    return {"pred": pred, "prueba": prueba, "inicio": inicio, "ultima": ultima, "metricas": metricas, "coef": coef,
            "X": X, "intercepto": float(modelo.intercept_)}


def valor(res, metrica, conjunto):
    m = res["metricas"]
    return float(m.loc[(m["Metrica"] == metrica) & (m["Conjunto"] == conjunto), "Valor"].iloc[0])


def grafico(df, res):
    fig, ejes = plt.subplots(1, 3, figsize=(18, 6))
    top = res["coef"].head(TOP_COEF).iloc[::-1]
    ejes[0].barh(top["Variable"], top["Coeficiente"],
                 color=["#2E7D32" if v > 0 else "#C62828" for v in top["Coeficiente"]])
    ejes[0].axvline(0, color="grey", linewidth=0.8)
    ejes[0].set_title(f"{TOP_COEF} coeficientes de mayor peso\n(Y y montos en log; numéricas estandarizadas)", fontsize=10)
    ejes[0].tick_params(axis="y", labelsize=8)

    p = res["prueba"]
    r_p, p_p = df[COL_Y][p] / 1e6, res["pred"][p] / 1e6
    lim = float(max(r_p.max(), p_p.max())) * 1.05
    ejes[1].scatter(r_p, p_p, s=14, alpha=0.6, color="#1565C0")
    ejes[1].plot([0, lim], [0, lim], linestyle="--", color="grey", linewidth=1)
    ejes[1].set(xlim=(0, lim), ylim=(0, lim), xlabel="Real (millones S/)", ylabel="Predicho (millones S/)")
    ejes[1].set_title(f"Real vs. predicho por UE y mes · prueba (últimos {MESES_PRUEBA} meses)", fontsize=10)

    serie = (pd.DataFrame({"Fecha": df[COL_FECHA], "Real": df[COL_Y], "Predicho": res["pred"]})
             .groupby("Fecha").sum() / 1e6)
    ejes[2].plot(serie.index, serie["Real"], label="Real", color="#263238")
    ejes[2].plot(serie.index, serie["Predicho"], label="Predicho", color="#EF6C00", linestyle="--")
    ejes[2].axvspan(res["inicio"], res["ultima"], color="#FFE0B2", alpha=0.5, label="Periodo de prueba")
    ejes[2].set_title("Devengado mensual de Ica, suma de las UE (millones S/)", fontsize=10)
    ejes[2].legend(loc="upper left", fontsize=8)

    fig.suptitle(f"Regresión lineal multivariable · R² prueba = {valor(res, 'R2', 'Prueba'):.2f} · "
                 f"WAPE prueba = {valor(res, 'WAPE', 'Prueba'):.1%} · R² entrenamiento = "
                 f"{valor(res, 'R2', 'Entrenamiento'):.2f} · n = {len(df):,}", fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    return fig


# ---------------------------------------------------------------- 2. Modelo principal
if EN_POWER_BI:
    df = preparar(dataset)  # noqa: F821  (variable creada por Power BI)
else:
    CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fase4")
    df = preparar(pd.read_csv(os.path.join(CARPETA, "reg_entrenamiento.csv"), dtype={"SEC_EJEC": str, "Mes": str}))
res = ajustar(df, COLS_NUM)
fig = grafico(df, res)


# ---------------------------------------------------------------- 3. Exportación y pruebas (solo fuera de Power BI)
def correlaciones(df, X):
    """Fuga de información: correlación de cada X con Y (en soles y en log). Avisa si alguna pasa del umbral."""
    y, y_log = df[COL_Y], np.log1p(df[COL_Y])
    filas = []
    for c in COLS_NUM + ["PIA"]:
        x = df[c]
        filas.append({"Variable": ETIQUETA[c], "r_soles": x.corr(y),
                      "r_log": (np.log1p(x.clip(lower=0)) if c in MONTOS_LOG else x).corr(y_log)})
    for c in X.columns:
        if "=" in c:
            var, val = c.split("=", 1)
            filas.append({"Variable": f"{ETIQUETA[var]}: {val}", "r_soles": X[c].corr(y), "r_log": X[c].corr(y_log)})
    t = pd.DataFrame(filas)
    t["Alerta"] = np.where((t[["r_soles", "r_log"]].abs() > UMBRAL_FUGA).any(axis=1), "SÍ: revisar fuga", "no")
    return t.round(4)


def ets_statsmodels(carpeta):
    """Contraste del ETS nativo: misma serie, prueba con los últimos 3 meses y pronóstico de 15 meses (IC 95 %)."""
    from statsmodels.tsa.exponential_smoothing.ets import ETSModel
    s = pd.read_csv(os.path.join(carpeta, "serie_mensual.csv"), parse_dates=["FechaMes"]).set_index("FechaMes")["Devengado"]
    s.index.freq = "MS"
    filas = []
    for tipo, ent, h in (("Prueba (V1)", s.iloc[:-3], 3), ("Pronóstico (V2)", s, 15)):
        ajuste = ETSModel(ent, error="add", trend="add", seasonal="add", seasonal_periods=12).fit(disp=False)
        pr = ajuste.get_prediction(start=len(ent), end=len(ent) + h - 1).summary_frame(alpha=0.05)
        for fecha, r in pr.iterrows():
            filas.append({"Tipo": tipo, "FechaMes": fecha.strftime("%Y-%m-%d"), "Real": s.get(fecha, np.nan),
                          "Pronostico": r["mean"], "Inferior95": r["pi_lower"], "Superior95": r["pi_upper"]})
    t = pd.DataFrame(filas)
    v = t[t["Tipo"] == "Prueba (V1)"]
    mape = float((abs(v["Real"] - v["Pronostico"]) / v["Real"]).mean())
    return t.round(2), mape


if not EN_POWER_BI:
    pd.set_option("display.width", 160)
    res["coef"].round(6).to_csv(os.path.join(CARPETA, "coeficientes_regresion.csv"), index=False, encoding="utf-8")
    res["metricas"].to_csv(os.path.join(CARPETA, "metricas_regresion.csv"), index=False, encoding="utf-8")
    fig.savefig(os.path.join(CARPETA, "regresion_devengado.png"), dpi=110)

    # Robustez: el PIM incluye modificaciones posteriores al mes; el PIA se conoce desde enero (ex ante)
    res_pia = ajustar(df.dropna(subset=["PIA"]), [c if c != "PIM" else "PIA" for c in COLS_NUM])
    filas = []
    for modelo_, r in (("PIM (modelo principal)", res), ("PIA (robustez, ex ante)", res_pia)):
        fila = {"Modelo": modelo_}
        for conjunto in ("Entrenamiento", "Prueba"):
            for metrica in ("R2", "MAE", "RMSE", "WAPE"):
                fila[f"{metrica} {conjunto.lower()}"] = round(valor(r, metrica, conjunto), 6)
        filas.append(fila)
    robustez = pd.DataFrame(filas)
    robustez.to_csv(os.path.join(CARPETA, "robustez_pia.csv"), index=False, encoding="utf-8")

    fuga = correlaciones(df, res["X"])
    fuga.to_csv(os.path.join(CARPETA, "correlaciones_fuga.csv"), index=False, encoding="utf-8")

    print(f"Filas: {len(df):,} · prueba desde {res['inicio']:%Y-%m} · intercepto (log) = {res['intercepto']:.4f}")
    print(res["metricas"].pivot(index="Metrica", columns="Conjunto", values="Valor").to_string())
    print(res["coef"].head(TOP_COEF)[["Variable", "Coeficiente", "CambioPct"]].to_string(index=False))
    print(robustez.to_string(index=False))
    alertas = fuga[fuga["Alerta"] != "no"]
    print("Fuga de información: " + ("ninguna correlación con Y pasa de 0.95." if alertas.empty else
                                     "ALERTA, revisar:\n" + alertas.to_string(index=False)))
    try:
        ets, mape = ets_statsmodels(CARPETA)
        ets.to_csv(os.path.join(CARPETA, "ets_statsmodels.csv"), index=False, encoding="utf-8")
        print(f"Contraste ETS (statsmodels, AAA, estacionalidad 12): MAPE de los 3 meses de prueba = {mape:.1%}")
    except ImportError:
        print("statsmodels no está instalado: se omite el contraste ETS (opcional).")

if EN_POWER_BI:
    plt.show()  # Power BI captura la figura que se muestra
