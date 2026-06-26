$ErrorActionPreference = "Stop"

$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
$Backend = Join-Path $Root "backend"
$VenvPython = Join-Path $Backend ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    throw "Backend virtualenv not found. Run .\scripts\setup.ps1 first."
}

Push-Location $Backend
try {
    & $VenvPython -m uvicorn app.main:app --reload --port 8000
}
finally {
    Pop-Location
}
