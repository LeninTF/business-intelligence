# Fase 0 en un solo comando (desde la raíz del repo):  powershell -ExecutionPolicy Bypass -File scripts\fase0\run.ps1
# Crea un entorno virtual en scripts\fase0\.venv, instala DuckDB y ejecuta el análisis. Argumentos extra pasan a fase0.py.
$ErrorActionPreference = "Stop"
$aqui = $PSScriptRoot
$py = Join-Path $aqui ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { python -m venv (Join-Path $aqui ".venv") }
& $py -m pip install --quiet --disable-pip-version-check -r (Join-Path $aqui "requirements.txt")
& $py (Join-Path $aqui "fase0.py") @args
exit $LASTEXITCODE
