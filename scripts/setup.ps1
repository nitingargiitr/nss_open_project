# One-time setup for Odisha Flood Relief Forecast (Windows)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$env:TMP = "$Root\.tmp"
$env:TEMP = "$Root\.tmp"
New-Item -ItemType Directory -Force -Path $env:TMP | Out-Null

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

.\.venv\Scripts\pip install --cache-dir "$Root\.pip_cache" -r requirements.txt
Write-Host "Fetching real data (Open-Meteo + IMD flood inventory)..."
.\.venv\Scripts\python -m src.data_pipeline
Write-Host "Training models..."
.\.venv\Scripts\python -m src.train

Write-Host "`nSetup complete. Launch dashboard with:"
Write-Host "  .\.venv\Scripts\streamlit run dashboard\app.py"
