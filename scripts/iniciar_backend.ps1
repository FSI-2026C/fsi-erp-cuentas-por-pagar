# Script de arranque local del backend Django (T-19 / #20).
# Uso desde la raíz del repositorio: powershell -ExecutionPolicy Bypass -File .\scripts\iniciar_backend.ps1 [-Migrar] [-CargarCatalogos] [-Puerto 8000]
param(
    [switch]$Migrar,
    [switch]$CargarCatalogos,
    [ValidateRange(1, 65535)]
    [int]$Puerto = 8000
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $Root "backend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
$EnvFile = Join-Path $BackendDir ".env"

if (-not (Test-Path $VenvPython)) {
    throw "No se encontró el entorno virtual en $VenvPython. Cree backend\.venv con Python 3.12 e instale backend\requirements.txt."
}

if (-not (Test-Path $EnvFile)) {
    throw "No se encontró backend\.env. Copie backend\.env.example hacia backend\.env con sus credenciales locales."
}

Push-Location $BackendDir
try {
    if ($Migrar) {
        Write-Output "=== Aplicando migraciones pendientes ==="
        & $VenvPython manage.py migrate
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }

    if ($CargarCatalogos) {
        Write-Output "=== Cargando catálogos base ==="
        & $VenvPython manage.py cargar_catalogos
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }

    Write-Output "=== Iniciando servidor Django en http://localhost:$Puerto ==="
    & $VenvPython manage.py runserver $Puerto
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
finally {
    Pop-Location
}
