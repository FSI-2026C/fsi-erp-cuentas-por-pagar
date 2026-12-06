# Gestión — Trazabilidad, Seguimiento y Entrega (T-01 / T-22 / T-25 / T-26)

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** José León Enrique Hatches Curo (`LeonHatches`) — Scrum Master  
**Tareas asociadas:** [T-01 (#2)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/2), [T-22 (#23)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/23), [T-23 (#24)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/24), [T-24 (#25)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/25), [T-25 (#26)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/26), [T-26 (#27)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/27)

## 1. Responsabilidad y alcance

Asegurar la trazabilidad completa entre la historia de usuario **HU-01**, las 26 tareas (`T-01` a `T-26`), las ramas locales, los commits, los entregables técnicos y las evidencias de verificación; registrar dependencias, impedimentos y acuerdos reales entre módulos; y consolidar las notas de versión del incremento local (`v0.1.0` y `v0.2.0`).

## 2. Implementación actual

### 2.1 Matriz de trazabilidad (`HU-01` y `T-01` a `T-26`)

| Elemento | Responsable | Rama local | Evidencia verificable en el repositorio |
|---|---|---|---|
| `HU-01` (#1) | `Fernando-Solsol` | `main` (tag `v0.2.0`) | CRUD operativo en Backend/Frontend/PostgreSQL y [producto.md](producto.md). Pendiente cierre presencial en GitHub. |
| `T-01` (#2) | `LeonHatches` | `docs/organizacion-primer-crud` | [primer-crud.md](../planificacion/primer-crud.md) |
| `T-02` (#3) | `Fernando-Solsol` | `docs/t-02-criterios-aceptacion` | Criterios `CA-01`..`CA-08` y reglas en [producto.md](producto.md) |
| `T-03` (#4) | `DanielJosueGuillenValcarcel` | `docs/t-03-arquitectura` / `docs/t-03-correcciones-arquitectura` | [ARQUITECTURA.md](../arquitectura/ARQUITECTURA.md) y [GUIA_IMPLEMENTACION.md](../arquitectura/GUIA_IMPLEMENTACION.md) |
| `T-04` (#5) | `luqueGG` | `feat/t-11-t-12-proyecto-django-modelos` | [docs/diccionario/](../diccionario/README.md) |
| `T-05` (#6) | `NoeliaMengoa` | `docs/t-05-patrones-diseno` / `refactor/t-05-aplicacion-patrones` | [PATRONES_DISENO.md](../patrones/PATRONES_DISENO.md) y [patrones.md](patrones.md) |
| `T-06` (#7) | `romich1307` | `docs/t-06-referencias-odoo` | [odoo-primer-crud.md](../referencias/odoo-primer-crud.md) |
| `T-07` (#8) | `romich1307` | `ci/t-07-t-15-entorno-y-verificaciones` | `backend/.env.example`, `frontend/.env.example`, [devops.md](devops.md) |
| `T-08` (#9) | `Deliz23` | `test/t-08-t-20-validacion-crud` | [02_datos_prueba.sql](../../database/02_datos_prueba.sql) y [calidad.md](calidad.md) |
| `T-09` (#10) | `JoseMorocco` | `docs/t-09-bocetos` | [docs/bocetos/](../bocetos/README.md) |
| `T-10` (#11) | `Fernando-Solsol` | `docs/t-02-criterios-aceptacion` | Revisión funcional de bocetos en [producto.md](producto.md) |
| `T-11` (#12) | `luqueGG` | `feat/t-11-t-12-proyecto-django-modelos` | Proyecto Django/DRF y conexión PostgreSQL (`backend/config/`) |
| `T-12` (#13) | `luqueGG` | `feat/t-11-t-12-proyecto-django-modelos` | `models.py`, migraciones `0001`–`0004`, `admin.py`, `01_estructura.sql` |
| `T-13` (#14) | `luqueGG` | `feat/t-13-t-16-backend-obligaciones` | Contrato [openapi.yaml](../../backend/openapi.yaml) y [backend.md](backend.md) |
| `T-14` (#15) | `JoseMorocco` | `feat/t-14-t-17-frontend-obligaciones` | Proyecto React + Vite + TypeScript + Tailwind en `frontend/` |
| `T-15` (#16) | `romich1307` | `ci/t-07-t-15-entorno-y-verificaciones` | [ci.yml](../../.github/workflows/ci.yml) y [verificar_entorno.ps1](../../scripts/verificar_entorno.ps1) |
| `T-16` (#17) | `luqueGG` | `feat/t-13-t-16-backend-obligaciones` | Servicios, serializers, vistas REST y suites `pytest` |
| `T-17` (#18) | `JoseMorocco` | `feat/t-14-t-17-frontend-obligaciones` | `frontend/src/api/`, `hooks/`, pruebas Vitest y [frontend.md](frontend.md) |
| `T-18` (#19) | `DanielJosueGuillenValcarcel` | `feat/t-18-integracion-modulos` | `integraciones/`, pruebas de concurrencia y [arquitectura.md](arquitectura.md) |
| `T-19` (#20) | `romich1307` | `ci/t-07-t-15-entorno-y-verificaciones` | Procedimiento de entorno reproducible y carga de pruebas en [devops.md](devops.md) |
| `T-20` (#21) | `Deliz23` | `test/t-08-t-20-validacion-crud` | Ejecución `CP-01`..`CP-20`, defectos `DEF-01`/`DEF-02` y [calidad.md](calidad.md) |
| `T-21` (#22) | `Fernando-Solsol` | `docs/t-21-validacion-funcional` | Matriz `CA-01`..`CA-08` en [producto.md](producto.md) |
| `T-22` (#23) | `LeonHatches` | `docs/t-22-t-26-entrega-primer-crud` | Esta matriz de trazabilidad en [gestion.md](gestion.md) |
| `T-23` (#24) | `LeonHatches` | `docs/organizacion-primer-crud` | [CONTRIBUTING.md](../../CONTRIBUTING.md) |
| `T-24` (#25) | `LeonHatches` | `docs/organizacion-primer-crud` | Plantillas en `.github/` |
| `T-25` (#26) | `LeonHatches` | `docs/t-22-t-26-entrega-primer-crud` | Registro de dependencias, impedimentos y acuerdos en [gestion.md](gestion.md) |
| `T-26` (#27) | `LeonHatches` | `docs/t-22-t-26-entrega-primer-crud` | Notas de versión `v0.1.0` y `v0.2.0` en [gestion.md](gestion.md) |

### 2.2 Seguimiento de dependencias, impedimentos y acuerdos (`T-25`)

- **Discrepancia documental de responsables (`c8d12fa` / `b1db9a3`):** Se preservó la asignación oficial registrada en los issues (`luqueGG` en Backend, `JoseMorocco` en Frontend), dejando constancia en `backend/README.md` y `frontend/README.md` mientras no exista evidencia de reasignación formal.
- **Ambigüedades funcionales resueltas de forma reversible (`T-02`):** Se distinguieron tres conceptos separados (`obl_est` persistido, `condicion_vencimiento` calculada y `estado_pago` derivado), se habilitó `PEN`/`USD`, se mantuvo inmutabilidad económica en `REGISTRADA` (`RE_OblInmut`) y se implementó índice único parcial para permitir reingreso tras anulación lógica.
- **Dependencia externa prioritaria (Compras):** `ERP_Mostrito_Modulo_Compras` publicó su propuesta preliminar de eventos (`compra.registrada`, `compra.anulada`) y estado de pago, pero sin firma bilateral definitiva. Se implementó la frontera Puerto–Adaptador (`SIMULADO` / `HTTP`) para operar autónomamente y validar el escenario de `S/ 1 000.00` con dos facturas de `S/ 500.00`.

### 2.3 Notas de versión locales (`T-26`)

- **`v0.1.0` (`2026-12-03`):** Primera versión integrada del CRUD de obligaciones de proveedores (`HU-01`) con PostgreSQL, API REST DRF, contrato OpenAPI y Frontend React + TypeScript + Tailwind CSS.
- **`v0.2.0` (`2026-12-05`):** Versión validada con CI automatizado, adaptadores sustituibles para integración con Compras/Activos/Contabilidad, control concurrente de saldo por orden de compra (`pg_advisory_xact_lock`), corrección de defectos reales (`DEF-01` y `DEF-02`), matriz QA `CP-01`..`CP-20` aprobada y documentación consolidada en `docs/desarrollo/`.

## 3. Componentes y archivos relevantes

| Archivo | Propósito |
|---|---|
| `docs/desarrollo/gestion.md` | Seguimiento de trazabilidad, acuerdos y notas de versión de entrega. |
| `docs/desarrollo/*.md` | Ocho documentos consolidados (uno por especialidad). |
| `README.md` y `docs/planificacion/primer-crud.md` | Portada técnica y mapa del incremento HU-01. |

## 4. Consideraciones para la integración

- Para publicar manualmente en GitHub después del trabajo local: subir las ramas revisadas, actualizar los estados de las tarjetas del Project y crear/fusionar los Pull Requests correspondientes sin ejecutar `force push`.
- La incorporación al repositorio común del ERP requerirá confirmar los contratos bilaterales listados en [arquitectura.md](arquitectura.md#4-consideraciones-para-la-integración), la estrategia de autenticación única y el consumo de maestros compartidos de proveedores y monedas.

## 5. Verificaciones realizadas

- Auditoría de consistencia entre los ocho archivos de `docs/desarrollo/` verificando estructura de seis secciones, enlaces internos, idioma técnico y ausencia de credenciales o archivos de contexto personal dentro del repositorio.
- Comprobación integral del incremento mediante `scripts/verificar_entorno.ps1` y prueba de humo HTTP local previa a la creación del tag `v0.2.0`.

## 6. Registro de cambios

| Fecha y hora | Cambio realizado | Archivos o componentes | Issue o commit |
|---|---|---|---|
| 2026-12-05 14:30 | Actualización de documentación raíz y enlaces al repositorio institucional | `README.md`, `backend/README.md`, `frontend/README.md`, `database/README.md`, `docs/planificacion/primer-crud.md` | `#23`, `#27` |
| 2026-12-05 17:30 | Consolidación de trazabilidad, acuerdos y notas de versión en documentación de gestión | `docs/desarrollo/gestion.md` | `#23`, `#26`, `#27` |
