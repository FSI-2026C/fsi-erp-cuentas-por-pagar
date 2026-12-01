# DevOps — Entornos, Automatización y Versión de Pruebas

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Romina Giuliana Camargo Hilachoque (`romich1307`) — DevOps y Analista de Odoo  
**Tareas asociadas:** [T-07 (#8)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/8), [T-15 (#16)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/16), [T-19 (#20)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/20)

## 1. Responsabilidad y alcance

Establecer un entorno local reproducible para Backend (Python 3.12, Django, DRF, PostgreSQL), Frontend (Node.js, React, Vite, TypeScript, Tailwind CSS), automatizar las verificaciones continuas y documentar los procedimientos de instalación, ejecución y preparación de la versión compartida de pruebas sin exponer credenciales en el control de versiones.

## 2. Implementación actual

### 2.1 Requisitos base del entorno local

| Componente | Versión requerida / verificada | Propósito |
|---|---|---|
| Python | 3.12+ (verificado en 3.12.14) | Ejecución de Django 6.1.3 y herramientas de prueba (`pytest`). |
| PostgreSQL | 16+ (verificado en 19.0 local) | Base de datos relacional del módulo (`cxp_erp_fsi`). |
| Node.js y npm | Node 22+ / npm 10+ (verificado Node 24.19.0, npm 11.13.0) | Compilación y pruebas del proyecto React + Vite. |

### 2.2 Variables de entorno (plantillas versionadas)

- `backend/.env.example`: define `SECRET_KEY`, `DEBUG`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `INTEGRACION_COMPRAS_MODO`, `COMPRAS_BASE_URL`, `COMPRAS_TIMEOUT_SEG` y `ERP_CODIGO_EMPRESA`. El archivo real `backend/.env` permanece excluido mediante `.gitignore`.
- `frontend/.env.example`: define `VITE_API_URL=http://localhost:8000/api` para consumo del servidor Django REST Framework en desarrollo local.

### 2.3 Procedimiento inicial de levantamiento local

1. Crear la base de datos local en PostgreSQL (`cxp_erp_fsi`) con codificación `UTF8`.
2. Copiar `backend/.env.example` hacia `backend/.env` completando `SECRET_KEY` y credenciales locales.
3. Crear el entorno virtual `backend/.venv`, instalar `backend/requirements.txt` y ejecutar `python manage.py migrate`.
4. Copiar `frontend/.env.example` hacia `frontend/.env` cuando se requiera personalizar la URL de la API.

*Nota sobre Docker:* Se evaluó Docker Compose como alternativa opcional, pero dado que los demás módulos del ERP trabajan en repositorios independientes y el entorno local acordado ejecuta PostgreSQL, Python `venv` y Node `npm` de forma directa, se mantiene la configuración nativa para evitar duplicidad operativa en HU-01.

