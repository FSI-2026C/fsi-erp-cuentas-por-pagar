# Calidad — Casos de Prueba, Ejecución y Defectos (T-08 / T-20)

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Flor de Liz Velazque Quispe (`Deliz23`) — QA / Tester  
**Tareas asociadas:** [T-08 (#9)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/9), [T-20 (#21)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/21)

## 1. Responsabilidad y alcance

Diseñar los casos y datos reproducibles de prueba trazados a los criterios de aceptación de [T-02](producto.md), verificar reglas de negocio, restricciones en PostgreSQL, idempotencia, anulación lógica, interfaz Frontend integrada y escenarios simulados de facturación parcial contra Compras, registrando únicamente defectos reales observados y resultados efectivamente ejecutados.

## 2. Implementación actual

### 2.1 Matriz de casos de prueba preparados (T-08)

| Caso | Criterio | Escenario y entrada | Resultado esperado |
|---|---|---|---|
| `CP-01` | `CA-01` | Alta válida en `PEN` con factura (`doc_req_ser=True`), serie `F001`, vencimiento >= emisión e importe positivo. | Registro creado (`201`), estado `REGISTRADA`, saldo igual al importe. |
| `CP-02` | `CA-01` | Alta válida en `USD` con recibo de servicio (`doc_req_ser=False`) y serie vacía. | Registro creado (`201`) conservando moneda `USD` y serie vacía. |
| `CP-03` | `CA-01` | Alta rechazada por importe `<= 0` (`0.00`, `-50.00`). | Error de validación (`400`) y rechazo por `ck_obligacion_importe_positivo`. |
| `CP-04` | `CA-01` | Alta rechazada por fecha de vencimiento anterior a emisión. | Error de validación (`400`) y rechazo por `ck_obligacion_vencimiento_valido`. |
| `CP-05` | `CA-01` | Alta con proveedor inactivo, tipo inactivo, moneda inactiva o serie vacía cuando `doc_req_ser=True`. | Error de validación (`400`) impidiendo el registro. |
| `CP-06` | `CA-02` | Alta con misma tupla `(proveedor, tipo, serie_normalizada, numero)` sobre obligación `REGISTRADA` (`" f001 "` vs `"F001"`). | Rechazo por duplicidad documental (`400`/`409`) y garantía `uq_obligacion_comprobante_vigente`. |
| `CP-07` | `CA-02` | Reingreso del mismo comprobante después de anular lógicamente la obligación anterior. | Alta permitida (`201`); la obligación anulada permanece intacta en el historial. |
| `CP-08` | `CA-03` | Reenvío de `POST /api/obligaciones/` con el mismo `obl_sol_cod` y payload idéntico. | Respuesta `200 OK` devolviendo la misma obligación sin duplicar registros. |
| `CP-09` | `CA-03` | Reenvío con el mismo `obl_sol_cod` pero cambiando importe, proveedor o comprobante. | Rechazo `409 Conflict` (`CONFLICTO_IDEMPOTENCIA`). |
| `CP-10` | `CA-04` | Búsqueda por nombre/RUC/número y filtros por estado, vencimiento (`VIGENTE`/`VENCIDA`), moneda y fechas. | Listado filtrado sin mezclar estado de obligación con vencimiento ni pago. |
| `CP-11` | `CA-05` | Consulta de detalle en obligación vigente y en obligación anulada. | Muestra importes en texto decimal exacto, referencias de compra y auditoría de anulación si aplica. |
| `CP-12` | `CA-06` | Modificación de `obl_fec_ven`, `obl_con` y referencia en obligación `REGISTRADA`. | Actualización exitosa (`200 OK`) conservando integridad. |
| `CP-13` | `CA-06` | Intento de modificar `proveedor`, `moneda` o `obl_imp` en obligación `REGISTRADA`, o cualquier campo en `ANULADA`. | Rechazo (`400` para inmutabilidad económica; `409` en obligación anulada). |
| `CP-14` | `CA-07` | Anulación lógica con motivo válido (`>= 10` caracteres) y verificación de que `DELETE` retorna `405`. | Estado pasa a `ANULADA`, registra motivo/actor/instante y saldo pasa a `"0.00"`. |
| `CP-15` | `CA-07` | Intento de anular con motivo vacío/corto, reanular una `ANULADA` o anular obligación con pagos vigentes. | Rechazo controlado (`400` por motivo; `409` por estado o pagos vigentes). |
| `CP-16` | `CA-08` | Alta/edición de proveedor con RUC/DNI duplicado o formato inválido; consulta de obligaciones de proveedor inactivo. | Rechazo en duplicidad `(prv_doc_tip, prv_doc_num)`; historial previo intacto. |
| `CP-17` | `CA-01`..`CA-07` | Flujo completo en Frontend (listado, alta, edición, detalle, modal de anulación, estados carga/vacío/error). | Interfaz sincronizada con API real sin datos ficticios en el flujo principal. |
| `CP-18` | Integración | Escenario Compras simulado: OC de `S/ 1 000.00` con dos facturas de `S/ 500.00` y rechazo de exceso (`S/ 100.00`). | Acumulado `S/ 1 000.00`, saldo por facturar `S/ 0.00`, tercera factura rechazada. |
| `CP-19` | Integración | Concurrencia real en PostgreSQL al intentar facturar simultáneamente dos comprobantes de `S/ 600.00` sobre OC de `S/ 1 000.00`. | Solo una obligación procede; la segunda se rechaza sin exceder el monto de la OC. |
| `CP-20` | Integración | Eventos simulados `compra.registrada` y `compra.anulada`, incluyendo reintento idempotente y fallo de adaptador externo. | Procesamiento idempotente y degradación controlada con código de error estándar. |

## 3. Componentes y archivos relevantes

| Archivo | Propósito |
|---|---|
| `database/02_datos_prueba.sql` | Conjunto reproducible de catálogos, proveedores, obligaciones y referencias de prueba. |
| `pruebas/README.md` | Índice del espacio de QA del módulo. |
| `docs/desarrollo/calidad.md` | Matriz de casos, registro de defectos reales y evidencia de ejecución. |

## 4. Consideraciones para la integración

- Las pruebas `CP-18`, `CP-19` y `CP-20` validan la lógica contra el adaptador simulado de Compras (`ComprasSimuladoAdapter`). Cuando Compras y Control de Activos expongan sus servicios definitivos, será obligatorio reejecutar esta batería configurando `INTEGRACION_COMPRAS_MODO=HTTP` en entorno de pruebas integrado.

## 5. Verificaciones realizadas

- Validación de carga idempotente de `database/02_datos_prueba.sql` sobre la base `cxp_erp_fsi` migrada en PostgreSQL 19.
- Ejecución completa de casos `CP-01`..`CP-20` pendiente de la implementación de servicios API (`T-16`), Frontend (`T-17`) e integración (`T-18`).

## 6. Registro de cambios

| Fecha y hora | Cambio realizado | Archivos o componentes | Issue o commit |
|---|---|---|---|
| 2026-12-01 17:30 | Elaboración de datos de prueba reproducibles en PostgreSQL | `database/02_datos_prueba.sql` | `#9` |
| 2026-12-01 18:30 | Actualización de guía del directorio de pruebas | `pruebas/README.md` | `#9` |
| 2026-12-01 19:30 | Matriz inicial de casos de prueba CP-01..CP-20 trazados a HU-01 | `docs/desarrollo/calidad.md` | `#9` |
