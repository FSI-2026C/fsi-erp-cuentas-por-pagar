# DevOps — Entornos, Automatización y Versión de Pruebas

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Romina Giuliana Camargo Hilachoque (`romich1307`) — DevOps y Analista de Odoo  
**Tareas asociadas:** [T-07 (#8)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/8), [T-15 (#16)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/16), [T-19 (#20)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/20)

## 1. Responsabilidad y alcance

Establecer un entorno local reproducible para Backend (Python 3.12, Django, DRF, PostgreSQL) y Frontend (Node.js, React, Vite, TypeScript, Tailwind CSS), automatizar las verificaciones continuas mediante GitHub Actions y scripts locales, y preparar la versión compartida de pruebas sin exponer secretos ni credenciales.

## 2. Implementación actual

### 2.1 Entorno reproducible y variables (`T-07`)

- `backend/.env.example`: declara las variables necesarias (`SECRET_KEY`, `DEBUG`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `INTEGRACION_COMPRAS_MODO`, `COMPRAS_BASE_URL`, `COMPRAS_TIMEOUT_SEG`, `ERP_CODIGO_EMPRESA`) sin valores secretos.
- `frontend/.env.example`: declara `VITE_API_URL=http://localhost:8000/api`.
- `.gitignore`: excluye `.env`, `.env.*` (con excepción explícita de `.env.example`), `.venv/`, `node_modules/`, `dist/` y cachés de prueba.
- Docker / Docker Compose: evaluado y mantenido como opcional no incorporado en este incremento, dado que el equipo acordó ejecución nativa con `venv`, `npm` y PostgreSQL local, evitando duplicar archivos de infraestructura sin acuerdos de despliegue unificado con los otros módulos del ERP.

### 2.2 Automatización de verificaciones (`T-15`)

- `.github/workflows/ci.yml`: ejecuta dos trabajos independientes en cada `push` o `pull_request`:
  - **`backend`**: levanta servicio `postgres:16`, configura Python `3.12`, instala `backend/requirements.txt`, valida `manage.py check`, `makemigrations --check --dry-run`, `migrate`, `cargar_catalogos`, consistencia del esquema `openapi.yaml` con `spectacular --validate --fail-on-warn` y ejecuta `pytest -v`.
  - **`frontend`**: configura Node `22`, instala con `npm ci`, ejecuta `npx tsc --noEmit`, `npm test` y `npm run build`.
- `scripts/verificar_entorno.ps1`: reproduce localmente la misma secuencia completa de 6 verificaciones sobre Windows PowerShell.

### 2.3 Preparación de versión compartida de pruebas (`T-19`)

- Para levantar la versión local de pruebas destinada a QA (`T-20`):
  1. Aplicar migraciones (`python manage.py migrate`) y cargar catálogos SUNAT (`python manage.py cargar_catalogos`).
  2. Cargar el conjunto reproducible de datos ficticios (`psql -d cxp_erp_fsi -f database/02_datos_prueba.sql`).
  3. Iniciar Backend en `http://localhost:8000` (`python manage.py runserver 8000`) y Frontend en `http://localhost:5173` (`npm run dev` o servir `frontend/dist` tras `npm run build`).

## 3. Componentes y archivos relevantes

| Archivo | Función |
|---|---|
| `.github/workflows/ci.yml` | Flujo de integración continua para Backend (con PostgreSQL) y Frontend. |
| `scripts/verificar_entorno.ps1` | Script de verificación integral reproducible en entorno local Windows. |
| `backend/.env.example` / `frontend/.env.example` | Plantillas limpias de variables de entorno. |
| `docs/arquitectura/GUIA_IMPLEMENTACION.md` | Sección 9 actualizada con pasos reales de instalación y ejecución. |
| `docs/desarrollo/devops.md` | Seguimiento consolidado de entornos, CI y preparación de pruebas. |

## 4. Consideraciones para la integración

- Cuando se despliegue un entorno integrado con los demás módulos del ERP (Compras, Control de Activos, Motor Contable), deberá añadirse la URL real de Compras en `COMPRAS_BASE_URL` y cambiar `INTEGRACION_COMPRAS_MODO=HTTP` en `backend/.env` (y en los secretos/entornos del workflow `.github/workflows/ci.yml` si se incorporan pruebas de contrato contra el servicio real).

## 5. Verificaciones realizadas

- Ejecución completa de `powershell -ExecutionPolicy Bypass -File .\scripts\verificar_entorno.ps1` con código de salida `0` cubriendo los 6 pasos: `manage.py check`, `makemigrations --check --dry-run`, `migrate`, `cargar_catalogos`, `spectacular --validate --fail-on-warn`, `pytest` (`83 passed`), `tsc --noEmit`, `vitest run` (`16 passed`) y `vite build`.

## 6. Registro de cambios

| Fecha y hora | Cambio realizado | Archivos o componentes | Issue o commit |
|---|---|---|---|
| 2026-12-01 14:45 | Incorporación de plantilla de entorno para Frontend | `frontend/.env.example` | `#8` |
| 2026-12-01 15:30 | Documentación inicial de entornos reproducibles y evaluación de Docker | `docs/desarrollo/devops.md` | `#8` |
| 2026-12-03 20:15 | Configuración de workflow CI para Backend y Frontend | `.github/workflows/ci.yml` | `#16` |
| 2026-12-03 20:45 | Creación de script local reproducible de verificación integral | `scripts/verificar_entorno.ps1` | `#16`, `#20` |
| 2026-12-03 21:30 | Actualización de guía de ejecución y documentación DevOps con resultados reales | `docs/arquitectura/GUIA_IMPLEMENTACION.md`, `docs/desarrollo/devops.md` | `#20` |
