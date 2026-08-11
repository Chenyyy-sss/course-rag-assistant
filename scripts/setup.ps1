$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$venvDir = Join-Path $projectRoot ".venv"
$cacheDir = Join-Path $projectRoot ".cache"
$env:PIP_CACHE_DIR = Join-Path $cacheDir "pip"
$env:HF_HOME = Join-Path $cacheDir "huggingface"
$env:HF_HUB_CACHE = Join-Path $env:HF_HOME "hub"

New-Item -ItemType Directory -Path $cacheDir -Force | Out-Null

if (-not (Test-Path -LiteralPath $venvDir)) {
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        & py -3.11 -m venv $venvDir
        if ($LASTEXITCODE -ne 0) { & py -3 -m venv $venvDir }
    } else {
        $python = Get-Command python -ErrorAction Stop
        & $python.Source -m venv $venvDir
    }
}

$venvPython = Join-Path $venvDir "Scripts\python.exe"
& $venvPython -m pip install --upgrade pip setuptools wheel
$installTarget = "$projectRoot[dev]"
& $venvPython -m pip install -e $installTarget

Write-Host "环境安装完成：$venvDir" -ForegroundColor Green
Write-Host "下一步：Copy-Item .env.example .env；然后运行 .\scripts\start.ps1"

