# Script de respaldo de base de datos PostgreSQL en formato custom (T-19 / #20).
# Uso desde la raíz del repositorio: powershell -ExecutionPolicy Bypass -File .\scripts\respaldar_bd.ps1 -Destino "C:\respaldos\cxp"
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$Destino,

    [string]$PgDumpPath = "pg_dump"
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

if (-not (Test-Path $EnvFile)) {
    throw "No se encontró backend\.env. Copie backend\.env.example hacia backend\.env con la configuración de conexión local."
}

$rootFull = [System.IO.Path]::GetFullPath($Root).TrimEnd('\', '/')
$rootPrefix = $rootFull + [System.IO.Path]::DirectorySeparatorChar
$destinoCandidate = if ([System.IO.Path]::IsPathRooted($Destino)) {
    $Destino
}
else {
    Join-Path (Get-Location).Path $Destino
}
$destinoFull = [System.IO.Path]::GetFullPath($destinoCandidate).TrimEnd('\', '/')
$destinoPrefix = $destinoFull + [System.IO.Path]::DirectorySeparatorChar

if ($destinoPrefix.StartsWith($rootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "El directorio -Destino debe ubicarse fuera del repositorio ($rootFull)."
}

if (Test-Path -Path $destinoFull -PathType Leaf) {
    throw "La ruta -Destino ($destinoFull) corresponde a un archivo existente; indique un directorio."
}

if (-not (Test-Path -Path $destinoFull -PathType Container)) {
    New-Item -ItemType Directory -Path $destinoFull -Force | Out-Null
}

$pgDumpCmd = Get-Command -Name $PgDumpPath -ErrorAction SilentlyContinue
if (-not $pgDumpCmd) {
    throw "No se encontró el ejecutable '$PgDumpPath'. Agréguelo al PATH o especifíquelo mediante -PgDumpPath."
}
$pgDumpExe = $pgDumpCmd.Source

$envVars = Read-DotEnvFile -Path $EnvFile
$dbName = if ($envVars.ContainsKey("DB_NAME") -and -not [string]::IsNullOrWhiteSpace($envVars["DB_NAME"])) { $envVars["DB_NAME"] } else { "cxp_erp_fsi" }
$dbUser = if ($envVars.ContainsKey("DB_USER") -and -not [string]::IsNullOrWhiteSpace($envVars["DB_USER"])) { $envVars["DB_USER"] } else { "postgres" }
$dbHost = if ($envVars.ContainsKey("DB_HOST") -and -not [string]::IsNullOrWhiteSpace($envVars["DB_HOST"])) { $envVars["DB_HOST"] } else { "localhost" }
$dbPort = if ($envVars.ContainsKey("DB_PORT") -and -not [string]::IsNullOrWhiteSpace($envVars["DB_PORT"])) { $envVars["DB_PORT"] } else { "5432" }
$dbPassword = if ($envVars.ContainsKey("DB_PASSWORD")) { $envVars["DB_PASSWORD"] } else { "" }

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$archivoSalida = Join-Path $destinoFull ("{0}_{1}.dump" -f $dbName, $timestamp)

$hadPgPassword = Test-Path Env:PGPASSWORD
$prevPgPassword = if ($hadPgPassword) { $env:PGPASSWORD } else { $null }

try {
    if (-not [string]::IsNullOrEmpty($dbPassword)) {
        $env:PGPASSWORD = $dbPassword
    }

    Write-Output "=== Generando respaldo de '$dbName' ($dbHost`:$dbPort) ==="
    & $pgDumpExe -Fc -h $dbHost -p $dbPort -U $dbUser -d $dbName -f $archivoSalida
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Output "=== Respaldo completado en $archivoSalida ==="
}
finally {
    if ($hadPgPassword) {
        $env:PGPASSWORD = $prevPgPassword
    }
    else {
        Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
    }
}
