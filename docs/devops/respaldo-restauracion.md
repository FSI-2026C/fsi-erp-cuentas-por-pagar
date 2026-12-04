# Procedimiento de respaldo y restauración de PostgreSQL

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Tarea:** [T-19 (#20)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/20)

Procedimiento estándar para generar respaldos lógicos portables de la base de datos `cxp_erp_fsi` mediante `pg_dump` en formato personalizado (`-Fc`) y restaurarlos con `pg_restore` antes de pruebas destructivas o cambios de esquema.

---

## 1. Requisitos previos y manejo seguro de credenciales

- Disponer de las utilidades cliente de PostgreSQL (`pg_dump` y `pg_restore`) accesibles en el `PATH` del sistema o mediante su ruta de instalación.
- Conocer los parámetros locales definidos en `backend/.env` (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`).
- **Regla de seguridad:** no incluir contraseñas en archivos versionados ni pasar la contraseña como argumento visible en línea de comandos. Emplear la variable de entorno temporal `$env:PGPASSWORD` en la sesión de PowerShell o el archivo local `.pgpass`, y limpiar `$env:PGPASSWORD` al concluir.
- **Ubicación de respaldos:** guardar siempre los archivos `.dump` **fuera del repositorio** (por ejemplo, en `C:\respaldos\cxp\`), evitando contaminar el árbol de trabajo de Git o exponer datos de prueba.

---

## 2. Respaldo con `pg_dump -Fc`

El formato personalizado (`-Fc`) comprime el respaldo y permite restauración selectiva o paralela mediante `pg_restore`.

```powershell
# 1. Definir destino fuera del repositorio
$Destino = "C:\respaldos\cxp\cxp_erp_fsi_$(Get-Date -Format 'yyyyMMdd_HHmmss').dump"

# 2. Solicitar contraseña de forma interactiva sin dejarla en el historial
$sec = Read-Host "Contraseña PostgreSQL" -AsSecureString
$env:PGPASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
    [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
)

try {
    pg_dump -Fc -h localhost -p 5432 -U postgres -d cxp_erp_fsi -f $Destino
}
finally {
    Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
}
```

---

## 3. Restauración con `pg_restore`

### 3.1 Restauración sobre una base de datos limpia (recomendado)

```powershell
# Crear la base limpia si no existe
createdb -h localhost -p 5432 -U postgres -E UTF8 cxp_erp_fsi

# Restaurar estructura, restricciones y datos desde el archivo .dump
pg_restore -h localhost -p 5432 -U postgres -d cxp_erp_fsi --no-owner --no-privileges "C:\respaldos\cxp\cxp_erp_fsi_YYYYMMDD_HHMMSS.dump"
```

### 3.2 Reemplazo sobre una base existente

Si se requiere sobrescribir objetos ya existentes en una base de pruebas, añadir `--clean --if-exists`:

```powershell
pg_restore -h localhost -p 5432 -U postgres -d cxp_erp_fsi --clean --if-exists --no-owner --no-privileges "C:\respaldos\cxp\cxp_erp_fsi_YYYYMMDD_HHMMSS.dump"
```

---

## 4. Precauciones y verificación posterior

1. **Compatibilidad de versiones:** la versión de `pg_dump` y `pg_restore` debe ser igual o superior a la del servidor PostgreSQL local (PostgreSQL `19`).
2. **Aislamiento de datos:** confirmar `DB_NAME` antes de restaurar para no sobrescribir una base con trabajo en curso; respaldar previamente si contiene registros que deban conservarse.
3. **Uso de `--no-owner --no-privileges`:** evita errores cuando el usuario local de PostgreSQL difiere del propietario que generó el respaldo.
4. **Verificación tras restaurar:** comprobar con Django que las migraciones coinciden y verificar conteos básicos en `f1t_obligacion` y `f1m_proveedor`:

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py migrate --check
```
