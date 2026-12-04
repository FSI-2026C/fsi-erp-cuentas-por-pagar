# Script de arranque local del frontend Vite + React (T-19 / #20).
# Uso desde la raíz del repositorio: powershell -ExecutionPolicy Bypass -File .\scripts\iniciar_frontend.ps1 [-Puerto 5173]
param(
    [ValidateRange(1, 65535)]
    [int]$Puerto
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$FrontendDir = Join-Path $Root "frontend"
$PackageJson = Join-Path $FrontendDir "package.json"
$NodeModules = Join-Path $FrontendDir "node_modules"

if (-not (Test-Path $PackageJson)) {
    throw "No se encontró frontend\package.json."
}

if (-not (Test-Path $NodeModules)) {
    throw "No se encontró frontend\node_modules. Ejecute 'npm ci' dentro de frontend\ antes de iniciar el servidor."
}

$npmCmd = Get-Command -Name "npm" -ErrorAction SilentlyContinue
if (-not $npmCmd) {
    throw "No se encontró 'npm' en el PATH. Instale Node.js 22+."
}

if (-not (Test-Path (Join-Path $FrontendDir ".env"))) {
    Write-Output "Nota: frontend\.env no existe; se usará http://localhost:8000/api por defecto."
}

Push-Location $FrontendDir
try {
    Write-Output "=== Iniciando servidor de desarrollo Frontend ==="
    if ($PSBoundParameters.ContainsKey("Puerto")) {
        & $npmCmd.Source run dev -- --port $Puerto
    }
    else {
        & $npmCmd.Source run dev
    }
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
finally {
    Pop-Location
}
