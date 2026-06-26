$ErrorActionPreference = "Stop"

$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
$Frontend = Join-Path $Root "frontend"

$NpmCommand = "npm"
if (Get-Command npm.cmd -ErrorAction SilentlyContinue) {
    $NpmCommand = "npm.cmd"
}

& $NpmCommand --prefix $Frontend run dev
