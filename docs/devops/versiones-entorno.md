# Matriz de versiones del entorno

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Tareas:** [T-07 (#8)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/8), [T-15 (#16)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/16), [T-19 (#20)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/20)

Registro de las versiones reales verificadas en Backend, Base de Datos, Frontend e Integración Continua (`.github/workflows/ci.yml`).

---

## 1. Entorno de ejecución y base de datos

| Componente | Versión local | Versión en CI (`.github/workflows/ci.yml`) | Notas |
|---|---|---|---|
| Python | `3.12` (local `3.12.14`) | `"3.12"` | Ejecutado localmente desde `backend/.venv`. |
| PostgreSQL | `19` (`19.0`) | `postgres:16` | Base local `cxp_erp_fsi` en UTF-8; en CI `cxp_erp_fsi_test` sobre contenedor Docker. |
| Node.js | `22+` | `"22"` | Requerido para Vite 6 y Vitest 3. |

---

## 2. Dependencias fijadas en `backend/requirements.txt`

### 2.1 Núcleo de aplicación, API y base de datos

| Paquete | Versión exacta | Uso principal |
|---|---|---|
| `Django` | `6.1.3` | Framework web, ORM, migraciones y administración. |
| `djangorestframework` | `3.18.3` | Serializers, vistas y respuestas REST. |
| `drf-spectacular` | `0.30.0` | Generación y validación de esquema OpenAPI / Swagger UI. |
| `django-cors-headers` | `4.9.0` | Cabeceras CORS y autorización de `Idempotency-Key`. |
| `psycopg2-binary` | `2.9.13` | Adaptador de PostgreSQL para Django. |
| `python-dotenv` | `1.2.4` | Carga de `backend/.env` en `backend/config/settings.py`. |
| `asgiref` | `3.13.0` | Dependencia ASGI/Django. |
| `sqlparse` | `0.6.1` | Dependencia de análisis SQL para Django. |

### 2.2 Pruebas automatizadas y soporte de esquema

| Paquete | Versión exacta | Uso principal |
|---|---|---|
| `pytest` | `9.2.0` | Ejecución de pruebas automatizadas del backend. |
| `pytest-django` | `4.14.0` | Integración de `pytest` con el ORM y BD de pruebas de Django. |
| `PyYAML` | `6.0.3` | Serialización del contrato OpenAPI en YAML. |
| `jsonschema` | `4.26.0` | Validación de esquemas JSON/OpenAPI. |
| `jsonschema-specifications` | `2025.9.1` | Especificaciones de `jsonschema`. |
| `referencing` | `0.37.0` | Resolución de referencias `$ref` en esquemas. |
| `rpds-py` | `2026.9.1` | Estructuras inmutables requeridas por `referencing`. |
| `attrs` | `26.1.0` | Dependencia de `jsonschema` y `referencing`. |
| `inflection` | `0.5.1` | Dependencia de `drf-spectacular`. |
| `uritemplate` | `4.2.0` | Dependencia de `drf-spectacular`. |
| `packaging` | `26.3` | Utilidades de versiones para `pytest`. |
| `pluggy` | `1.7.0` | Sistema de plugins de `pytest`. |
| `iniconfig` | `2.3.1` | Lectura de `backend/pytest.ini`. |
| `Pygments` | `2.21.0` | Resaltado de trazas en `pytest`. |

---

## 3. Dependencias de Frontend (`frontend/package.json` y `frontend/package-lock.json`)

### 3.1 Dependencias de ejecución (`dependencies`)

| Paquete | Rango en `package.json` | Versión bloqueada en `package-lock.json` | Uso principal |
|---|---|---|---|
| `react` | `^18.3.1` | `18.3.1` | Biblioteca de interfaz de usuario. |
| `react-dom` | `^18.3.1` | `18.3.1` | Renderizado DOM para React 18. |

### 3.2 Dependencias de desarrollo (`devDependencies`)

| Paquete | Rango en `package.json` | Versión bloqueada en `package-lock.json` | Uso principal |
|---|---|---|---|
| `vite` | `^6.3.5` | `6.4.6` | Servidor de desarrollo y empaquetador de producción. |
| `@vitejs/plugin-react` | `^4.5.0` | `4.7.0` | Integración oficial de React en Vite. |
| `typescript` | `~5.9.3` | `5.9.3` | Compilador y verificación estricta de tipos (`tsc --noEmit`). |
| `tailwindcss` | `^4.1.0` | `4.3.5` | Framework CSS utilitario v4. |
| `@tailwindcss/vite` | `^4.1.0` | `4.3.5` | Plugin oficial de Tailwind CSS para Vite. |
| `vitest` | `^3.2.0` | `3.2.7` | Ejecución de pruebas unitarias y de componentes. |
| `@testing-library/react` | `^16.3.0` | `16.3.3` | Pruebas de componentes React. |
| `@testing-library/jest-dom` | `^6.6.0` | `6.9.1` | Aserciones DOM para Vitest. |
| `@testing-library/dom` | `^10.4.0` | `10.4.2` | Utilidades de consulta DOM para Testing Library. |
| `jsdom` | `^26.1.0` | `26.1.0` | Entorno DOM simulado para pruebas de componentes. |
| `@types/react` | `^18.3.0` | `18.3.32` | Definiciones de tipos para React 18. |
| `@types/react-dom` | `^18.3.0` | `18.3.7` | Definiciones de tipos para React DOM 18. |
