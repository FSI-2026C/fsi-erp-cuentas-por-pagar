# Pipeline de Integración Continua (CI)

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Tarea:** [T-15 (#16)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/16)  
**Definición:** [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)

El repositorio automatiza la validación de Backend y Frontend en GitHub Actions mediante dos trabajos independientes que se ejecutan en paralelo sobre `ubuntu-latest`.

---

## 1. Disparadores del flujo

De acuerdo con `.github/workflows/ci.yml`, el workflow **Verificacion Continua — Cuentas por Pagar** se ejecuta ante:

- **`push`** en las ramas: `main`, `feat/**`, `fix/**`, `ci/**`, `test/**`, `refactor/**`.
- **`pull_request`** hacia la rama `main`.

---

## 2. Trabajos configurados

### 2.1 `backend` — `Backend (Django + DRF + PostgreSQL)`

Levanta un contenedor efímero de PostgreSQL y verifica configuración, migraciones, catálogos, contrato OpenAPI y pruebas automatizadas:

1. **Servicio de base de datos:** imagen `postgres:16` en el puerto `5432`, base `cxp_erp_fsi_test`, usuario `postgres` y comprobación de salud con `pg_isready -U postgres -d cxp_erp_fsi_test`.
2. **Variables de entorno de CI:** `DEBUG="False"`, `INTEGRACION_COMPRAS_MODO=SIMULADO`, `ERP_CODIGO_EMPRESA=FSI-UNSA-01` y credenciales efímeras exclusivas del runner.
3. **Entorno Python:** `actions/setup-python@v5` con Python `"3.12"`, caché de `pip` sobre `backend/requirements.txt` e instalación de dependencias.
4. **Verificaciones Django (`working-directory: backend`):**
   - `python manage.py check`
   - `python manage.py makemigrations --check --dry-run`
   - `python manage.py migrate`
   - `python manage.py cargar_catalogos`
5. **Validación del contrato OpenAPI (`working-directory: backend`):**
   - `python manage.py spectacular --file /tmp/openapi-ci.yaml --validate --fail-on-warn`
   - `diff -u openapi.yaml /tmp/openapi-ci.yaml` (garantiza que `backend/openapi.yaml` coincida exactamente con los serializers y vistas).
6. **Pruebas automatizadas (`working-directory: backend`):**
   - `pytest -v`

### 2.2 `frontend` — `Frontend (React + Vite + TypeScript)`

Valida tipado estricto, pruebas unitarias/de componentes y compilación de producción:

1. **Entorno Node.js:** `actions/setup-node@v4` con Node `"22"` y caché de `npm` sobre `frontend/package-lock.json`.
2. **Instalación limpia (`working-directory: frontend`):** `npm ci`.
3. **Verificación de tipos:** `npx tsc --noEmit`.
4. **Pruebas automatizadas:** `npm test` (ejecuta `vitest run`).
5. **Compilación de producción:** `npm run build` (ejecuta `tsc --noEmit && vite build`).

---

## 3. Equivalencia con `scripts/verificar_entorno.ps1`

El script local [scripts/verificar_entorno.ps1](../../scripts/verificar_entorno.ps1) reproduce en Windows PowerShell la misma secuencia de verificaciones antes de subir cambios:

| Paso local (`verificar_entorno.ps1`) | Equivalente en `.github/workflows/ci.yml` | Diferencia controlada |
|---|---|---|
| `[1/6]` `check`, `makemigrations --check --dry-run`, `migrate`, `cargar_catalogos` | Job `backend`, paso *Comprobar migraciones y configuracion Django* | En local opera sobre `backend/.venv` y la BD definida en `backend/.env`; en CI usa `postgres:16`. |
| `[2/6]` `spectacular --file $tmpSchema --validate --fail-on-warn` | Job `backend`, paso *Validar contrato OpenAPI* | En CI además ejecuta `diff -u openapi.yaml /tmp/openapi-ci.yaml` para detectar esquemas desactualizados. |
| `[3/6]` `python -m pytest -v` | Job `backend`, paso *Ejecutar pruebas unitarias e integracion con pytest* | Mismo conjunto de pruebas sobre PostgreSQL. |
| `[4/6]` `npx tsc --noEmit` | Job `frontend`, paso *Verificar tipos TypeScript* | Idéntico. |
| `[5/6]` `npm test` | Job `frontend`, paso *Ejecutar pruebas unitarias y de componentes* | Idéntico. |
| `[6/6]` `npm run build` | Job `frontend`, paso *Compilar version de produccion* | Idéntico. |
