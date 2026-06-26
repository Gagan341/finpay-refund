$ErrorActionPreference = "Stop"

param(
    [Parameter(Mandatory = $true)]
    [string] $Message
)

$Root = Resolve-Path (Join-Path $PSScriptRoot "..")

Push-Location $Root
try {
    git status --short
    git add .
    git commit -m $Message
    git push
}
finally {
    Pop-Location
}
