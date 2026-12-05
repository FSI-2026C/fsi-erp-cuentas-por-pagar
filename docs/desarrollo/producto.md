# Producto — Criterios de Aceptación y Alcance Funcional (HU-01)

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Fernando Rafael Solsol Choque (`Fernando-Solsol`) — Product Owner  
**Tareas asociadas:** [HU-01 (#1)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/1), [T-02 (#3)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/3), [T-10 (#11)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/11)

## 1. Responsabilidad y alcance

Consolidar el alcance funcional de **HU-01: Gestionar las obligaciones de Cuentas por Pagar** (registrar, consultar, modificar y anular obligaciones con proveedores), definir los criterios de aceptación verificables, resolver de manera reversible las ambigüedades operativas identificadas entre arquitectura, diccionario y bocetos, y documentar la revisión funcional de las pantallas propuestas.

Quedan explícitamente fuera de HU-01 el registro y aplicación de pagos, los reversos de pago, la conciliación bancaria, la emisión de órdenes de compra, el alta patrimonial de activos y la generación de asientos o libros contables.

## 2. Implementación actual

### 2.1 Criterios de aceptación oficiales (T-02)

| Código | Operación | Criterio verificable |
|---|---|---|
| CA-01 | Registro | Toda obligación exige proveedor activo, tipo de comprobante habilitado, número no vacío, serie obligatoria cuando el tipo lo requiera, fecha de emisión válida, fecha de vencimiento igual o posterior a la emisión, moneda habilitada (`PEN` o `USD`), importe decimal positivo mayor a cero y token de solicitud único. |
| CA-02 | Control de duplicidad | No se permite registrar dos obligaciones vigentes (`REGISTRADA`) con la misma tupla `(proveedor, tipo_comprobante, serie_normalizada, numero_normalizado)`. Si una obligación previa fue `ANULADA`, el comprobante puede volver a registrarse manteniendo íntegro el registro anulado para auditoría. |
| CA-03 | Idempotencia de alta | El reenvío de una solicitud con el mismo token (`obl_sol_cod`) y los mismos datos devuelve la obligación creada sin duplicarla; si el mismo token se envía con datos distintos, la API rechaza con conflicto (`409`). |
| CA-04 | Consulta y filtrado | El listado permite buscar por proveedor, documento de identidad o serie/número, y filtrar por estado de obligación (`REGISTRADA` / `ANULADA`), condición de vencimiento (`VIGENTE` / `VENCIDA`), estado de pago, moneda, tipo de comprobante y rango de fechas. |
| CA-05 | Detalle | La vista de detalle presenta los datos del comprobante, proveedor, importes y saldo en texto decimal exacto, referencias de compra asociadas, auditoría de registro y, cuando corresponda, los datos completos de anulación. |
| CA-06 | Modificación controlada | Solo las obligaciones en estado `REGISTRADA` pueden editarse. Los datos económicos (`proveedor`, `moneda`, `obl_imp`) permanecen inmutables (`RE_OblInmut`); si existen pagos vigentes vinculados, tampoco se alteran tipo, serie ni número. Toda obligación `ANULADA` rechaza modificaciones (`409`). |
| CA-07 | Anulación lógica | Anular nunca elimina filas en base de datos (`DELETE` deshabilitado con `405`). Cambia el estado a `ANULADA`, exige motivo no trivial (mínimo 10 caracteres), registra actor e instante de anulación y rechaza la operación si existen pagos vigentes no revertidos. Una obligación `ANULADA` no puede reactivarse ni volver a anularse. |
| CA-08 | Datos referenciales | El módulo administra el maestro local de proveedores (`F1M_PROVEEDOR`) y consulta los catálogos SUNAT habilitados (`F1Z_TIPO_COMPROBANTE`, `F1Z_MONEDA`), validando documento de identidad único por `(tipo, número)` y sin invalidar obligaciones previas cuando un proveedor pasa a inactivo (`RE_PrvEst`). |

### 2.2 Distinción de estados y decisiones reversibles adoptadas

1. **Tres conceptos independientes en API, base de datos e interfaz:**
   - **Estado de la obligación (`obl_est`, persistido):** únicamente `REGISTRADA` y `ANULADA`.
   - **Condición de vencimiento (`condicion_vencimiento`, calculada):** `VIGENTE` (`obl_fec_ven >= fecha_actual`), `VENCIDA` (`obl_fec_ven < fecha_actual`) cuando `obl_est = REGISTRADA`, y `NO_APLICA` cuando `obl_est = ANULADA`.
   - **Estado de pago (`estado_pago`, derivado de pagos efectivos sin reverso):** `PENDIENTE`, `PARCIAL` o `PAGADA` mientras está `REGISTRADA`, y `NO_APLICA` con `saldo = "0.00"` cuando está `ANULADA`.
2. **Inmutabilidad económica y reingreso tras anulación (decisión reversible):**
   - Se conserva la inmutabilidad de `proveedor`, `moneda` e importe (`obl_imp`) tras el registro (`RE_OblInmut`), permitiendo corregir en estado `REGISTRADA` fechas, concepto, referencia de compra y datos documentales no comprometidos por pagos. Para corregir un error económico se anula lógicamente la obligación errónea y se registra la obligación correcta usando un índice único parcial sobre registros `REGISTRADA`.
3. **Monedas y atributos de comprobante:**
   - Se habilitan `PEN` y `USD` en `F1Z_MONEDA` sin conversión cambiaria interna en HU-01 (`RE_MonCoin`), se agrega `doc_req_ser` en `F1Z_TIPO_COMPROBANTE` para distinguir documentos con y sin serie (`RE_TipDocAct`), y se incorpora `obl_con` (concepto opcional) junto a `F1T_REF_COMPRA` para alinear diccionario, modelo y bocetos.
4. **Tabla compartida futura:**
   - Las tablas `F1T_PAGO`, `F1T_REVERSO_PAGO`, `F1Z_MEDIO_PAGO` y `F1Z_BANCO` permanecen en el esquema para evitar migraciones disruptivas, sin exponer endpoints ni pantallas de pagos en HU-01.

### 2.3 Revisión funcional de bocetos (T-10)

Evaluación realizada sobre las cuatro vistas propuestas en `docs/bocetos/` ([T-09 #10](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/10)):

| Pantalla revisada | Conformidad con criterios | Ajustes requeridos para T-14 y T-17 |
|---|---|---|
| `listado-obligaciones.png` | Muestra buscador, filtro de estado, columnas clave, importe alineado a la derecha, paginación y deshabilitación de «Editar»/«Anular» en anuladas. | Incorporar filtro/indicador diferenciado para condición de vencimiento y estado de pago sin sobrecargar la tabla; conectar estados de carga, vacío y error a la API real. |
| `formulario-obligacion.png` | Organiza los campos en paneles claros («Proveedor y comprobante», «Fechas e importe», «Concepto y referencia de compra») y señala campos obligatorios. | En modo edición, proteger visualmente `proveedor`, `moneda` e `obl_imp` conforme a `CA-06` y adaptar la obligatoriedad de `serie` según el tipo de comprobante (`CA-01`). |
| `detalle-obligacion.png` | Expone la ficha comercial completa, código interno (`OBL-...`) y trazabilidad de registro. | Mostrar explícitamente saldo pendiente, estado de pago derivado y, cuando el estado sea `ANULADA`, el bloque de auditoría con motivo, actor e instante de anulación. |
| `confirmar-anulacion.png` | Presenta resumen de la obligación, advertencia explícita de no eliminación física y captura obligatoria del motivo. | Exigir validación mínima de motivo (`>= 10` caracteres) y reflejar el error del servidor si la obligación tuviera pagos vigentes o ya estuviera anulada. |

## 3. Componentes y archivos relevantes

| Archivo / Componente | Propósito funcional |
|---|---|
| `docs/desarrollo/producto.md` | Consolidación de alcance HU-01, criterios `CA-01` a `CA-08` y validación funcional. |
| `docs/bocetos/README.md` | Referencia visual de pantallas y flujo de navegación del CRUD (`T-09`). |
| `docs/diccionario/README.md` | Alineación de entidades, tipos, reglas y restricciones con `T-02`. |

## 4. Consideraciones para la integración

- **Compras (`ERP_Mostrito_Modulo_Compras`):** El campo de referencia de compra en el formulario y el modelo `F1T_REF_COMPRA` permiten asociar identificadores externos (`OC`, `OC_LINEA`, `RECEPCION`, `RECEPCION_LINEA`, `CONFORMIDAD`) de forma opcional en HU-01. Cuando se formalice el contrato bilateral con Compras, deberá confirmarse en `backend/cuentas_por_pagar/integraciones/contratos.py` y `traductores.py` la fuente maestra de proveedores, la obligatoriedad de la orden de compra según tipo de gasto y el responsable de actualizar el estado de facturación.
- **Control de Activos y Motor Contable:** La clasificación tributaria y las cuentas contables quedan fuera de la captura obligatoria de HU-01; las proyecciones preparadas en `integraciones/traductores.py` requerirán confirmación de esquema por parte de ambos equipos.

## 5. Verificaciones realizadas

### 5.1 Matriz de aceptación funcional (`CA-01` a `CA-08`, T-21)

Se distingue explícitamente la **evaluación técnica automatizada** (verificada mediante ejecución real de pruebas en PostgreSQL, API REST y Frontend) de la **aceptación formal presencial del Product Owner**, la cual requiere sesión de demostración y cierre administrativo en GitHub.

| Criterio | Evidencia verificable ejecutada | Verificación técnica automatizada | Aceptación formal presencial del Product Owner |
|---|---|---|---|
| `CA-01` Registro | `test_modelos.py`, `test_api_obligaciones.py`, `test_qa_matriz_aceptacion.py` (`CP-01`..`CP-05`, `134 passed`) | Conforme | Pendiente de acta de cierre de HU-01 |
| `CA-02` Duplicidad documental | `test_modelos.py` (`uq_obligacion_comprobante_vigente`), `test_qa_matriz_aceptacion.py` (`CP-06`, `CP-07`) | Conforme | Pendiente de acta de cierre de HU-01 |
| `CA-03` Idempotencia de alta | `test_servicios_obligaciones.py`, `test_api_obligaciones.py` (`201` / `200` / `409 CONFLICTO_IDEMPOTENCIA`) | Conforme | Pendiente de acta de cierre de HU-01 |
| `CA-04` Consulta y filtros | `test_api_obligaciones.py`, `test_qa_matriz_aceptacion.py` (`CP-10`, búsqueda `F001-00001248` tras corregir `DEF-01`) | Conforme | Pendiente de acta de cierre de HU-01 |
| `CA-05` Detalle | `test_api_obligaciones.py`, `test_qa_matriz_aceptacion.py` (`CP-11`), `pantallas.test.tsx` | Conforme | Pendiente de acta de cierre de HU-01 |
| `CA-06` Modificación controlada | `test_api_obligaciones.py`, `test_qa_matriz_aceptacion.py` (`CP-12`, `CP-13`: `RE_OblInmut` y bloqueo en `ANULADA`) | Conforme | Pendiente de acta de cierre de HU-01 |
| `CA-07` Anulación lógica | `test_api_obligaciones.py`, `test_qa_matriz_aceptacion.py` (`CP-14`, `CP-15`: `DELETE` `405`, saldo `"0.00"`) | Conforme | Pendiente de acta de cierre de HU-01 |
| `CA-08` Datos referenciales | `test_api_obligaciones.py`, `test_qa_matriz_aceptacion.py` (`CP-16`: RUC/DNI, `uq_proveedor_identidad`, `RE_PrvEst`) | Conforme | Pendiente de acta de cierre de HU-01 |
| Flujo UI e integración simulada | `vitest run` (`16 passed`), `vite build`, Chrome headless (`CP-17`) y `test_integracion_compras.py` (`CP-18`..`CP-20`) | Conforme (con Compras simulado) | Sujeto a validación integrada con otros módulos |

## 6. Registro de cambios

| Fecha y hora | Cambio realizado | Archivos o componentes | Issue o commit |
|---|---|---|---|
| 2026-11-30 11:15 | Consolidación inicial de criterios de aceptación CA-01..CA-08, reglas y decisiones reversibles de HU-01 | `docs/desarrollo/producto.md` | `#1`, `#3` |
| 2026-11-30 11:45 | Revisión funcional de los bocetos de T-09 con ajustes solicitados para T-14 y T-17 | `docs/desarrollo/producto.md` | `#11` |
| 2026-12-05 10:00 | Consolidación de matriz de aceptación verificable de HU-01 distinguiendo verificación automatizada de aceptación presencial | `docs/desarrollo/producto.md` | `#22` |
