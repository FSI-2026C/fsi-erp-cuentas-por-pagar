# Pruebas

Reúne los casos de prueba, criterios de verificación, registro de defectos y resultados de QA del primer CRUD de obligaciones (`HU-01`). Los datos reproducibles en SQL se ubican en [database/02_datos_prueba.sql](../database/02_datos_prueba.sql), las pruebas automatizadas del backend en `backend/cuentas_por_pagar/tests/`, y el seguimiento consolidado de calidad en [docs/desarrollo/calidad.md](../docs/desarrollo/calidad.md).

- **Responsable:** Flor de Liz Velazque Quispe (`Deliz23`) — QA / Tester.
- **Tareas:** [T-08 (#9)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/9) (casos y datos reproducibles) y [T-20 (#21)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/21) (ejecución, defectos y regresión).

## Documentos y suites de QA

| Recurso | Propósito |
|---|---|
| [Plan de pruebas](plan-de-pruebas.md) | Objetivo, alcance, estrategia por niveles, trazabilidad `CA`→`CP`, entornos, criterios de salida, riesgos y roles. |
| [Conjunto de datos de prueba](datos-prueba.md) | Inventario detallado, idempotencia e instrucciones de ejecución de [database/02_datos_prueba.sql](../database/02_datos_prueba.sql). |
| [Casos de prueba de interfaz](casos-prueba-ui.md) | Casos manuales `UI-01`..`UI-22` para listado, filtros, formulario, edición, detalle, anulación y proveedores. |
| [Lista de verificación de regresión](checklist-regresion.md) | Verificaciones de base de datos, reglas `CA-01`..`CA-08`, interfaz y contrato antes del cierre de `HU-01`. |
| [Registro de defectos](defectos/README.md) | Plantilla, flujo de estados, severidad/prioridad y reportes cerrados ([DEF-01](defectos/DEF-01.md), [DEF-02](defectos/DEF-02.md)). |
| `backend/cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py` | Suite automatizada `CP-01`..`CP-20` sobre PostgreSQL, API REST e integración simulada con Compras. |
| `backend/cuentas_por_pagar/tests/test_qa_catalogos_proveedores.py` | Pruebas QA de catálogos referenciales (`solo_activos`, orden, solo lectura) y maestro de proveedores (filtros, estados y validaciones RUC/DNI). |
| `frontend/src/__tests__/` | Pruebas unitarias y de componentes en Vitest (`EstadoBadge`, `TablaObligaciones`, `FiltrosObligaciones`, `ModalAnularObligacion`, `rutas`, `pantallas`, `validacion`, `formato`, `http`). |
