# Matriz de versiones del entorno

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Tarea:** [T-07 (#8)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/8)

Registro de las versiones reales verificadas para ejecutar el módulo de forma reproducible en desarrollo local. La sección de Frontend y la versión de base de datos empleada en integración continua se incorporarán conforme avancen dichas configuraciones.

---

## 1. Entorno de ejecución y base de datos (Backend)

| Componente | Versión en entorno local | Notas |
|---|---|---|
| Python | `3.12` (local `3.12.14`) | Ejecutado desde `backend/.venv`. |
| PostgreSQL (local) | `19` (`19.0`) | Base local `cxp_erp_fsi` en UTF-8, puerto `5432`. |
| PostgreSQL (CI) | *Pendiente de definición* | Se documentará al configurar el flujo en `.github/workflows/`. |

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

## 3. Entorno de Frontend

*Pendiente de incorporación una vez que el proyecto Frontend quede integrado en esta rama.*
