# Base de datos

Contiene las referencias SQL generadas desde las migraciones de Django y los datos reproducibles de prueba para PostgreSQL. La estructura se define únicamente en `backend/cuentas_por_pagar/models.py` y se aplica mediante `python manage.py migrate`.

| Script | Contenido | Responsable | Tarea |
|---|---|---|---|
| `01_estructura.sql` | SQL de las migraciones `0001` a `0004` obtenido con `sqlmigrate`. Referencia documental; no sustituye a `migrate`. | Fernando Gerson Luque Guevara (`luqueGG`) | [T-12 (#13)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/13) |
| `02_datos_prueba.sql` | Carga idempotente de catálogos SUNAT, proveedores ficticios, obligaciones y referencias OC. | Flor de Liz Velazque Quispe (`Deliz23`) | [T-08 (#9)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/9) |

Ver el procedimiento de inicialización en la [guía de implementación](../docs/arquitectura/GUIA_IMPLEMENTACION.md#9-configuración-y-ejecución).
