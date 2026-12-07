# Iteración 3 en un solo comando (desde la raíz del repo):
#   powershell -ExecutionPolicy Bypass -File scripts\fase2\run.ps1   -> fase2\totales_esperados_modelo.csv
# Usa el mismo entorno de scripts\fase1 (DuckDB). Requiere datos_ica\ (scripts\fase1\run.ps1).
& (Join-Path $PSScriptRoot "..\fase1\run.ps1") "..\fase2\totales_esperados_modelo.py"
exit $LASTEXITCODE
