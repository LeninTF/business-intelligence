# Iteración 5 (predicción) en un solo comando (desde la raíz del repo):
#   powershell -ExecutionPolicy Bypass -File scripts\fase4\run.ps1                           -> los dos pasos
#   powershell -ExecutionPolicy Bypass -File scripts\fase4\run.ps1 reg_entrenamiento.py      -> fase4\reg_entrenamiento.csv
#   powershell -ExecutionPolicy Bypass -File scripts\fase4\run.ps1 regresion_devengado.py    -> coeficientes, métricas, PNG
# Crea un entorno virtual en scripts\fase4\.venv e instala los paquetes la primera vez. Requiere datos_ica\.
param([string]$Script = "")
$ErrorActionPreference = "Stop"
$aqui = $PSScriptRoot
$py = Join-Path $aqui ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { python -m venv (Join-Path $aqui ".venv") }
& $py -m pip install --quiet --disable-pip-version-check -r (Join-Path $aqui "requirements.txt")
$pasos = if ($Script) { @($Script) } else { @("reg_entrenamiento.py", "regresion_devengado.py") }
foreach ($s in $pasos) {
    & $py (Join-Path $aqui $s)
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
exit 0
