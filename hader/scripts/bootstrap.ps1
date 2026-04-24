Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

Write-Host "[bootstrap] Project root: $repoRoot"

$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    throw "python is not available in PATH."
}

$venvPath = Join-Path $repoRoot ".venv"
$venvPython = Join-Path $venvPath "Scripts\python.exe"
$venvVoss = Join-Path $venvPath "Scripts\voss.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "[bootstrap] Creating virtual environment..."
    python -m venv .venv
}

Write-Host "[bootstrap] Installing dependencies via python -m pip ..."
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -e ".[dev]"

Write-Host "[bootstrap] Validating local command..."
& $venvPython -m pip --version
if (-not (Test-Path $venvVoss)) {
    throw "voss executable was not created in .venv\\Scripts."
}

& $venvVoss --help | Out-Null

Write-Host "[bootstrap] OK. You can now run:"
Write-Host "  .\\.venv\\Scripts\\voss.exe"
Write-Host "  voss  (if current Python environment is active)"
