# Script de carga de datos reproducibles de prueba sobre PostgreSQL (T-19 / #20).
# Uso desde la raíz del repositorio: powershell -ExecutionPolicy Bypass -File .\scripts\cargar_datos_prueba.ps1 [-PsqlPath "psql"]
param(
    [string]$PsqlPath = "psql"
)

$ErrorActionPreference = "Stop"

function Read-DotEnvFile {
    param([Parameter(Mandatory = $true)][string]$Path)

    $vars = @{}
    foreach ($rawLine in (Get-Content -Path $Path -Encoding UTF8)) {
        $line = $rawLine.Trim()
        if ([string]::IsNullOrWhiteSpace($line) -or $line.StartsWith("#")) {
            continue
        }
        $idx = $line.IndexOf("=")
        if ($idx -lt 1) {
            continue
        }
        $key = $line.Substring(0, $idx).Trim()
        $val = $line.Substring($idx + 1).Trim()
        if ($val.Length -ge 2) {
            if (($val.StartsWith('"') -and $val.EndsWith('"')) -or ($val.StartsWith("'") -and $val.EndsWith("'"))) {
                $val = $val.Substring(1, $val.Length - 2)
            }
        }
        $vars[$key] = $val
    }
    return $vars
}

$Root = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $Root "backend"
$EnvFile = Join-Path $BackendDir ".env"
$SqlFile = Join-Path $Root "database\02_datos_prueba.sql"

if (-not (Test-Path $EnvFile)) {
    throw "No se encontró backend\.env. Copie backend\.env.example hacia backend\.env con la configuración de conexión local."
}

if (-not (Test-Path $SqlFile)) {
    throw "No se encontró el archivo SQL de prueba en $SqlFile."
}

$psqlCmd = Get-Command -Name $PsqlPath -ErrorAction SilentlyContinue
if (-not $psqlCmd) {
    throw "No se encontró el ejecutable '$PsqlPath'. Agréguelo al PATH o especifíquelo mediante -PsqlPath."
}
$psqlExe = $psqlCmd.Source

$envVars = Read-DotEnvFile -Path $EnvFile
$dbName = if ($envVars.ContainsKey("DB_NAME") -and -not [string]::IsNullOrWhiteSpace($envVars["DB_NAME"])) { $envVars["DB_NAME"] } else { "cxp_erp_fsi" }
$dbUser = if ($envVars.ContainsKey("DB_USER") -and -not [string]::IsNullOrWhiteSpace($envVars["DB_USER"])) { $envVars["DB_USER"] } else { "postgres" }
$dbHost = if ($envVars.ContainsKey("DB_HOST") -and -not [string]::IsNullOrWhiteSpace($envVars["DB_HOST"])) { $envVars["DB_HOST"] } else { "localhost" }
$dbPort = if ($envVars.ContainsKey("DB_PORT") -and -not [string]::IsNullOrWhiteSpace($envVars["DB_PORT"])) { $envVars["DB_PORT"] } else { "5432" }
$dbPassword = if ($envVars.ContainsKey("DB_PASSWORD")) { $envVars["DB_PASSWORD"] } else { "" }

$hadPgPassword = Test-Path Env:PGPASSWORD
$prevPgPassword = if ($hadPgPassword) { $env:PGPASSWORD } else { $null }

try {
    if (-not [string]::IsNullOrEmpty($dbPassword)) {
        $env:PGPASSWORD = $dbPassword
    }

    Write-Output "=== Cargando datos de prueba en '$dbName' ($dbHost`:$dbPort) ==="
    & $psqlExe -h $dbHost -p $dbPort -U $dbUser -d $dbName -v "ON_ERROR_STOP=1" -f $SqlFile
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Output "=== Datos de prueba cargados correctamente ==="
}
finally {
    if ($hadPgPassword) {
        $env:PGPASSWORD = $prevPgPassword
    }
    else {
        Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
    }
}
