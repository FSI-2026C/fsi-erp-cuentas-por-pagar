# Script reproducible de verificación local (T-07 / T-15 / T-19).
# Uso desde la raíz del repositorio: powershell -ExecutionPolicy Bypass -File .\scripts\verificar_entorno.ps1
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    throw "No se encontró el entorno virtual en $VenvPython. Cree backend\.venv con Python 3.12 e instale backend\requirements.txt."
}

if (-not (Test-Path (Join-Path $BackendDir ".env"))) {
    throw "No se encontró backend\.env. Copie backend\.env.example hacia backend\.env con sus credenciales locales."
}

Write-Output "=== [1/6] Verificando configuración y migraciones Django ==="
Push-Location $BackendDir
try {
    & $VenvPython manage.py check; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $VenvPython manage.py makemigrations --check --dry-run; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $VenvPython manage.py migrate; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $VenvPython manage.py cargar_catalogos; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Output "=== [2/6] Validando contrato OpenAPI (drf-spectacular) ==="
    $tmpSchema = Join-Path $env:TEMP "cxp_openapi_check.yaml"
    & $VenvPython manage.py spectacular --file $tmpSchema --validate --fail-on-warn; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Remove-Item $tmpSchema -ErrorAction SilentlyContinue

    Write-Output "=== [3/6] Ejecutando suite pytest sobre PostgreSQL ==="
    & $VenvPython -m pytest -v; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
finally {
    Pop-Location
}

Push-Location $FrontendDir
try {
    if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
        Write-Output "=== Instalando dependencias npm ==="
        npm ci --no-audit --no-fund; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }

    Write-Output "=== [4/6] Verificando tipos TypeScript ==="
    npx tsc --noEmit; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Output "=== [5/6] Ejecutando pruebas Vitest ==="
    npm test; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Output "=== [6/6] Compilando Frontend para producción ==="
    npm run build; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
finally {
    Pop-Location
}

Write-Output "=== Verificación completa exitosa ==="
