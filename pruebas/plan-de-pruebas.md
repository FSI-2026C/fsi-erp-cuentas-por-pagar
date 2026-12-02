# Plan de pruebas — HU-01: Gestionar las obligaciones de Cuentas por Pagar

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable de QA:** Flor de Liz Velazque Quispe (`Deliz23`)  
**Tareas asociadas:** [T-08 (#9)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/9), [T-20 (#21)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/21)

## 1. Objetivo

Verificar que el primer incremento (`HU-01`) del módulo Cuentas por Pagar cumple los criterios de aceptación `CA-01` a `CA-08` definidos en [Producto](../docs/desarrollo/producto.md), garantizando integridad referencial en PostgreSQL, reglas de negocio transaccionales, idempotencia de registro, inmutabilidad económica, anulación lógica auditada, operación de la interfaz de usuario y escenarios simulados de integración con Compras.

## 2. Alcance

### 2.1 Dentro del alcance

- **Gestión de obligaciones:** alta (`REGISTRADA`), listado con búsqueda y filtros combinados, detalle con saldo y auditoría, edición controlada (`PATCH`/`PUT`) y anulación lógica con motivo e inhabilitación de borrado físico.
- **Reglas de integridad y negocio:** obligatoriedad de serie según tipo de comprobante, validación de importes positivos (`NUMERIC(14,2)`), coherencia de fechas (`obl_fec_ven >= obl_fec_emi`), unicidad de comprobante vigente con reingreso tras anulación e idempotencia por token de solicitud (`obl_sol_cod`).
- **Datos referenciales locales:** consulta de catálogos (`F1Z_TIPO_COMPROBANTE`, `F1Z_MONEDA`, `F1Z_MEDIO_PAGO`, `F1Z_BANCO`) y administración de proveedores (`F1M_PROVEEDOR`), validando formato RUC/DNI e historial tras inactivación.
- **Interfaz operativa:** flujos principales y estados especiales (carga, vacío, error y reintento) conforme a los bocetos revisados en [T-09 / T-10](../docs/bocetos/README.md).
- **Integración simulada con Compras:** facturación parcial acumulada contra órdenes de compra, concurrencia en PostgreSQL y consumo idempotente de eventos referenciales mediante adaptador simulado.

### 2.2 Fuera del alcance

- Registro y aplicación de pagos, reversos de pago y conciliación bancaria.
- Emisión de órdenes de compra, alta patrimonial de activos fijos y generación de asientos o libros contables.
- Pruebas de extremo a extremo contra servicios reales desplegados de otros módulos del ERP (pendientes de contrato bilateral e integración entre tribus).

## 3. Estrategia, niveles y tipos de prueba

| Nivel | Enfoque | Qué valida |
|---|---|---|
| Base de datos y modelos | Restricciones `CHECK`, `UNIQUE` parcial, claves foráneas `PROTECT`, cálculos de `QuerySet` e idempotencia del SQL de semillas | Garantía de invariantes directamente en PostgreSQL aun ante escrituras directas por ORM. |
| Servicios y lógica transaccional | Reglas `RE_*`, normalización de serie/número/documento, huella de idempotencia y bloqueos transaccionales | Atomicidad, manejo de conflictos (`409`) y concurrencia sin condiciones de carrera. |
| API REST / Contrato | Códigos HTTP (`200`, `201`, `400`, `404`, `405`, `409`), esquema de error unificado, paginación, filtros y Swagger/OpenAPI | Cumplimiento del contrato para Frontend e integraciones. |
| Interfaz de usuario (Frontend) | Pruebas de componentes/utilidades y casos manuales de extremo a extremo | Validaciones en cliente, protección de campos inmutables, modales y accesibilidad básica. |
| Aceptación integral (`CP-01`..`CP-20`) | Matriz trazada a `CA-01`..`CA-08` e integración simulada contra Compras | Cobertura completa de criterios de negocio antes del cierre de `HU-01`. |

## 4. Trazabilidad criterios de aceptación (`CA`) vs. casos de prueba (`CP`)

La matriz consolidada de escenarios se mantiene en [docs/desarrollo/calidad.md](../docs/desarrollo/calidad.md).

| Criterio (`T-02`) | Casos de matriz (`CP`) | Cobertura principal |
|---|---|---|
| `CA-01` Registro | `CP-01`, `CP-02`, `CP-03`, `CP-04`, `CP-05` | Alta válida `PEN`/`USD` con y sin serie; importes positivos y precisión; orden de fechas; referenciales activos. |
| `CA-02` Control de duplicidad | `CP-06`, `CP-07` | Rechazo de comprobante duplicado normalizado entre vigentes; reingreso permitido tras anulación conservando historial. |
| `CA-03` Idempotencia de alta | `CP-08`, `CP-09` | Reenvío idéntico devuelve obligación existente sin duplicar; reenvío con variación de datos devuelve conflicto. |
| `CA-04` Consulta y filtrado | `CP-10` | Búsqueda por nombre, RUC, número, referencia y `serie-número`; filtros independientes de estado, vencimiento, pago, moneda, tipo y fechas. |
| `CA-05` Detalle | `CP-11` | Exposición de importes y saldo en texto decimal exacto, referencias asociadas y auditoría de registro/anulación. |
| `CA-06` Modificación controlada | `CP-12`, `CP-13` | Edición de fechas, concepto y referencia; inmutabilidad económica (`RE_OblInmut`); bloqueo de cambios documentales con pagos vigentes o estado `ANULADA`. |
| `CA-07` Anulación lógica | `CP-14`, `CP-15` | Prohibición de borrado físico (`405`); motivo obligatorio (`>= 10` caracteres); registro de actor/instante; saldo `"0.00"`; bloqueo con pagos o reanulación. |
| `CA-08` Datos referenciales | `CP-16` | Validación de RUC (11 dígitos) y DNI (8 dígitos), unicidad por `(tipo, número)` y preservación histórica al inactivar proveedor. |
| Flujo UI e integración simulada | `CP-17`, `CP-18`, `CP-19`, `CP-20` | Flujo completo en interfaz web, facturación parcial acumulada sobre OC, concurrencia PostgreSQL y eventos idempotentes/fallo de transporte. |
