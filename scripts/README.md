# Scripts operativos — Cuentas por Pagar

Scripts de PowerShell (`5.1+`) para verificar el entorno completo, iniciar los servidores locales, cargar datos reproducibles de prueba y respaldar la base de datos PostgreSQL.

Todos los scripts usan rutas relativas a `$PSScriptRoot` y leen los parámetros de conexión desde `backend/.env` cuando interactúan con PostgreSQL, sin imprimir credenciales.

---

## Resumen de scripts

| Script | Propósito | Parámetros principales |
|---|---|---|
| [verificar_entorno.ps1](verificar_entorno.ps1) | Ejecuta las 6 verificaciones integrales de Backend, OpenAPI, `pytest`, TypeScript, Vitest y build de Vite. | Ninguno |
| [iniciar_backend.ps1](iniciar_backend.ps1) | Verifica `backend/.venv` y `backend/.env` e inicia `manage.py runserver`. | `-Migrar`, `-CargarCatalogos`, `-Puerto` (defecto `8000`) |
| [iniciar_frontend.ps1](iniciar_frontend.ps1) | Verifica `frontend/node_modules` e inicia el servidor de desarrollo Vite (`npm run dev`). | `-Puerto` (opcional) |
| [cargar_datos_prueba.ps1](cargar_datos_prueba.ps1) | Ejecuta `database/02_datos_prueba.sql` mediante `psql -v ON_ERROR_STOP=1` contra la BD de `backend/.env`. | `-PsqlPath` (defecto `"psql"`) |
| [respaldar_bd.ps1](respaldar_bd.ps1) | Genera un respaldo custom (`pg_dump -Fc`) con marca de tiempo fuera del repositorio. | `-Destino` (obligatorio), `-PgDumpPath` (defecto `"pg_dump"`) |

---

## Ejemplos de uso desde la raíz del repositorio

### Verificación completa local (equivalente a CI)

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verificar_entorno.ps1
```

### Arranque del backend (aplicando migraciones y catálogos opcionalmente)

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\iniciar_backend.ps1 -Migrar -CargarCatalogos -Puerto 8000
```

### Carga de datos reproducibles de prueba

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\cargar_datos_prueba.ps1
# O indicando la ruta completa a psql.exe si no está en el PATH:
powershell -ExecutionPolicy Bypass -File .\scripts\cargar_datos_prueba.ps1 -PsqlPath "C:\Program Files\PostgreSQL\19\bin\psql.exe"
```

### Arranque del frontend

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\iniciar_frontend.ps1
```

### Respaldo de base de datos (siempre fuera del repositorio)

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\respaldar_bd.ps1 -Destino "C:\respaldos\cxp"
```

> [!IMPORTANT]
> `respaldar_bd.ps1` rechaza cualquier ruta `-Destino` ubicada dentro del directorio del repositorio para evitar versionar o exponer archivos `.dump`.
