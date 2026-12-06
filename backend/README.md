# Backend

Servidor REST del módulo de Cuentas por Pagar implementado con Python 3.12, Django 6.1, Django REST Framework, PostgreSQL y documentación OpenAPI/Swagger mediante `drf-spectacular`.

- **Responsable:** Fernando Gerson Luque Guevara (`luqueGG`, Backend). *(Nota: los commits históricos `c8d12fa` y `b1db9a3` registraron otra asignación sin evidencia de reasignación en los issues #12, #13 y #17; se conserva la asignación oficial registrada en el tablero y planificación).*
- **Tareas:** [T-11 (#12)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/12), [T-12 (#13)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/13), [T-13 (#14)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/14) y [T-16 (#17)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/17).

Ver el detalle técnico en [docs/desarrollo/backend.md](../docs/desarrollo/backend.md) y el contrato OpenAPI en [openapi.yaml](openapi.yaml).

## Estructura implementada

```text
backend/
  manage.py
  pytest.ini
  requirements.txt
  .env.example
  openapi.yaml
  config/
  cuentas_por_pagar/
    models.py             tablas, restricciones CHECK/UNIQUE parcial y ObligacionQuerySet
    migrations/           migraciones 0001 a 0004
    normalizadores.py     normalización documental y huella de idempotencia
    exceptions.py         respuestas JSON uniformes y traducción de IntegrityError
    pagination.py         paginación de 8 registros por página
    serializers.py        DTOs y validación de entrada/salida
    services.py           lógica transaccional, idempotencia y anulación lógica
    views.py              endpoints REST y Swagger
    urls.py               rutas bajo /api/
    admin.py              administración de modelos en Django Admin
    integraciones/        contratos, puertos, adaptadores y servicios de Compras/Activos/Contabilidad
    management/commands/  comando idempotente cargar_catalogos
    tests/                pruebas unitarias, integración, concurrencia y aceptación QA
```
