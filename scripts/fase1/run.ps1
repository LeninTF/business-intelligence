# Iteración 2 en un solo comando (desde la raíz del repo):
#   powershell -ExecutionPolicy Bypass -File scripts\fase1\run.ps1                         -> extrae Ica a datos_ica\
#   powershell -ExecutionPolicy Bypass -File scripts\fase1\run.ps1 totales_esperados.py    -> recalcula fase1\totales_esperados.csv
# Crea un entorno virtual en scripts\fase1\.venv e instala DuckDB la primera vez.
param([string]$Script = "extraer_ica.py")
$ErrorActionPreference = "Stop"
$aqui = $PSScriptRoot
$py = Join-Path $aqui ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { python -m venv (Join-Path $aqui ".venv") }
& $py -m pip install --quiet --disable-pip-version-check -r (Join-Path $aqui "requirements.txt")
& $py (Join-Path $aqui $Script)
exit $LASTEXITCODE
