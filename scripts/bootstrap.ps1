Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

Write-Host "[bootstrap] Repo root: $repoRoot"

$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    throw "python is not available in PATH."
}

$venvPath = Join-Path $repoRoot ".venv"
$venvPython = Join-Path $venvPath "Scripts\python.exe"
$venvVoss = Join-Path $venvPath "Scripts\voss.exe"
$venvRun = Join-Path $venvPath "Scripts\run.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "[bootstrap] Creating virtual environment..."
    python -m venv .venv
}

Write-Host "[bootstrap] Installing dependencies via python -m pip ..."
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -e ".[dev]"

Write-Host "[bootstrap] Validating local commands..."
& $venvPython -m pip --version
if (-not (Test-Path $venvVoss)) {
    throw "voss executable was not created in .venv\\Scripts."
}
if (-not (Test-Path $venvRun)) {
    throw "run executable was not created in .venv\\Scripts."
}

& $venvVoss --help | Out-Null
& $venvRun voss --help | Out-Null

Write-Host "[bootstrap] OK. Local commands:"
Write-Host "  .\.venv\Scripts\voss.exe"
Write-Host "  .\.venv\Scripts\run.exe voss"
Write-Host "[bootstrap] Optional: run scripts\install_run_profile.ps1 to enable global 'run voss' in PowerShell."
