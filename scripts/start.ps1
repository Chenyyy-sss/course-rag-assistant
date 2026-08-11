$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $venvPython)) {
    throw "未找到项目虚拟环境，请先运行 .\scripts\setup.ps1"
}

$env:PIP_CACHE_DIR = Join-Path $projectRoot ".cache\pip"
$env:HF_HOME = Join-Path $projectRoot ".cache\huggingface"
$env:HF_HUB_CACHE = Join-Path $env:HF_HOME "hub"

Push-Location $projectRoot
try {
    & $venvPython -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
} finally {
    Pop-Location
}

