$ErrorActionPreference = "Stop"

$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$VenvPython = Join-Path $Backend ".venv\Scripts\python.exe"

function Get-PythonCommand {
    foreach ($CommandName in @("python", "py", "python3")) {
        $Command = Get-Command $CommandName -ErrorAction SilentlyContinue
        if (-not $Command) {
            continue
        }

        try {
            & $CommandName --version *> $null
            if ($LASTEXITCODE -eq 0) {
                return $CommandName
            }
        }
        catch {
            continue
        }
    }

    throw "Python 3.11+ was not found. Install Python, then rerun scripts\setup.ps1."
}

function Get-NpmCommand {
    $npmCmd = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if ($npmCmd) {
        return "npm.cmd"
    }

    $npm = Get-Command npm -ErrorAction SilentlyContinue
    if ($npm) {
        return "npm"
    }

    throw "npm was not found. Install Node.js 18+, then rerun scripts\setup.ps1."
}

Write-Host "Setting up backend..."
if (-not (Test-Path $VenvPython)) {
    $PythonCommand = Get-PythonCommand
    & $PythonCommand -m venv (Join-Path $Backend ".venv")
}

& $VenvPython -m pip install -r (Join-Path $Backend "requirements.txt")

Write-Host "Setting up frontend..."
$NpmCommand = Get-NpmCommand
& $NpmCommand --prefix $Frontend install

Write-Host ""
Write-Host "Setup complete."
Write-Host "Start backend:  .\scripts\run-backend.ps1"
Write-Host "Start frontend: .\scripts\run-frontend.ps1"
