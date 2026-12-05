# ERP FSI — Cuentas por Pagar

Proyecto académico de la Escuela Profesional de Ingeniería de Sistemas de la Universidad Nacional de San Agustín de Arequipa, desarrollado para el curso de Fundamentos de Sistemas de Información.

Este repositorio reúne el trabajo del módulo de Cuentas por Pagar, perteneciente a la Tribu de Egresos. Su código queda preparado localmente para integrarse al repositorio común del ERP conforme a los contratos bilaterales entre equipos.

## Objetivo

El objetivo del módulo de Cuentas por Pagar es gestionar y controlar las deudas que la empresa mantiene con sus proveedores, desde que se registra el comprobante de compra hasta que se realiza el pago. Para ello, el módulo identifica correctamente al proveedor, el tipo de comprobante, la moneda, el banco, el medio de pago y la clasificación de la operación, y prepara las proyecciones necesarias hacia otros módulos del ERP.

## Primer incremento (HU-01 · v0.2.0)

El primer CRUD permite registrar, consultar, modificar de forma controlada y anular lógicamente obligaciones con proveedores, además de administrar los datos referenciales locales y validar facturación parcial simulada contra órdenes de compra. El registro y aplicación de pagos, los reversos y los asientos contables pertenecen a incrementos posteriores.

- [HU-01 y sus tareas](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/1)
- [Tablero: Cuentas por Pagar — Primer CRUD](https://github.com/users/LeonHatches/projects/1)
- [Planificación y diagrama de flujo](docs/planificacion/primer-crud.md)
- [Guía de arquitectura](docs/arquitectura/ARQUITECTURA.md) y [guía de implementación](docs/arquitectura/GUIA_IMPLEMENTACION.md)
- [Documentación consolidada de entrega por especialidad](docs/desarrollo/gestion.md)
- [Guía de colaboración](CONTRIBUTING.md)

## Tecnologías implementadas

- **Backend:** Python 3.12, Django 6.1, Django REST Framework 3.18 y OpenAPI / Swagger mediante `drf-spectacular`.
- **Frontend:** React 18, Vite 6, TypeScript estricto y Tailwind CSS 4.
- **Base de datos:** PostgreSQL (`NUMERIC(14,2)`, restricciones `PK`, `FK`, `UNIQUE` parcial y `CHECK`).
- **Pruebas y automatización:** `pytest`, `pytest-django`, `vitest` y GitHub Actions.

## Organización del repositorio

```text
README.md
CONTRIBUTING.md
.github/
  ISSUE_TEMPLATE/
  pull_request_template.md
  workflows/ci.yml
backend/
  config/
  cuentas_por_pagar/        modelos, migraciones, servicios, serializers, vistas, integraciones y pruebas
  openapi.yaml
  requirements.txt
  .env.example
frontend/
  src/                      tipos, api, hooks, componentes, páginas y pruebas Vitest
  package.json
  .env.example
database/
  01_estructura.sql         referencia SQL generada con sqlmigrate
  02_datos_prueba.sql       datos reproducibles de prueba
pruebas/
  README.md
scripts/
  verificar_entorno.ps1
docs/
  arquitectura/
  bocetos/
  desarrollo/               seguimiento consolidado por rol (arquitectura, backend, frontend, patrones, devops, producto, calidad, gestion)
  diccionario/
  patrones/
  planificacion/
  referencias/
```

## Ejecución rápida local

Las instrucciones completas se encuentran en la [guía de implementación](docs/arquitectura/GUIA_IMPLEMENTACION.md#9-configuración-y-ejecución). Para validar todo el entorno en Windows PowerShell tras configurar `backend/.env` y la base `cxp_erp_fsi`:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verificar_entorno.ps1
```

## Equipo

| Integrante | Responsabilidad |
|---|---|
| CAMARGO HILACHOQUE, ROMINA GIULIANA | Analista de Odoo, investigadora tecnológica y DevOps (`romich1307`). |
| GUILLEN VALCARCEL, DANIEL JOSUE | Arquitecto de software (`DanielJosueGuillenValcarcel`). |
| HATCHES CURO, JOSÉ LEÓN ENRIQUE | Scrum Master (`LeonHatches`). |
| LUQUE GUEVARA, FERNANDO GERSON | Backend y diccionario de datos (`luqueGG`). |
| MENGOA VALERIANO, BRIGITTE NOELIA | Patrones de diseño e investigación (`NoeliaMengoa`). |
| MOROCCO SAICO, JOSÉ MANUEL | Frontend y bocetos (`JoseMorocco`). |
| SOLSOL CHOQUE, FERNANDO RAFAEL | Product Owner (`Fernando-Solsol`). |
| VELAZQUE QUISPE, FLOR DE LIZ | QA / Tester (`Deliz23`). |
