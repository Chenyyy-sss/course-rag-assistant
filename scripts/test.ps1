$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"
Push-Location $projectRoot
try {
    & $venvPython -m pytest --cov=app --cov-report=term-missing
} finally {
    Pop-Location
}

