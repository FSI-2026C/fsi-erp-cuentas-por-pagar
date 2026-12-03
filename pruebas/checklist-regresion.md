# Lista de verificación de regresión — HU-01

Lista de comprobación previa al cierre de `HU-01` o después de aplicar correcciones sobre modelos, servicios, API o interfaz del módulo Cuentas por Pagar.

## 1. Base de datos y datos reproducibles

- [ ] Las migraciones pendientes se aplican limpiamente sobre PostgreSQL (`manage.py migrate`).
- [ ] El esquema de modelos y migraciones está sincronizado (`manage.py makemigrations --check --dry-run` sin cambios pendientes).
- [ ] La carga de catálogos base es idempotente y no duplica filas al ejecutarse más de una vez.
- [ ] La carga de [database/02_datos_prueba.sql](../database/02_datos_prueba.sql) inserta los 6 tipos de comprobante, 3 monedas, 2 medios de pago, 4 bancos, 6 proveedores, 6 obligaciones y 2 referencias, conservando exactamente el mismo estado al reejecutarse.
- [ ] PostgreSQL hace cumplir `ck_obligacion_importe_positivo`, `ck_obligacion_vencimiento_valido`, `ck_obligacion_estado_valido`, `ck_obligacion_anulacion_coherente`, `uq_obligacion_comprobante_vigente` y `uq_proveedor_identidad`.

## 2. Reglas de negocio, servicios e idempotencia (`CA-01`..`CA-08`)

- [ ] Alta válida en `PEN` y `USD`, con serie obligatoria cuando el tipo lo requiere (`01`) y serie vacía permitida cuando no (`14`).
- [ ] Rechazo de importes cero, negativos, no finitos o con precisión incompatible con `NUMERIC(14,2)`.
- [ ] Rechazo de vencimiento anterior a la fecha de emisión y de referenciales inactivos (`proveedor`, `tipo_comprobante`, `moneda`).
- [ ] Detección de comprobante duplicado entre obligaciones `REGISTRADA` aun con variaciones de mayúsculas o espacios en serie; reingreso permitido tras anulación conservando historial.
- [ ] Idempotencia de alta (`201` en primer envío, `200` en reenvío equivalente, `409` ante variación de datos con el mismo `obl_sol_cod`).
- [ ] Modificación controlada: edición permitida de fechas, concepto y referencias; rechazo de cambios en `proveedor`, `moneda` e `obl_imp` (`RE_OblInmut`); bloqueo de edición documental cuando existen pagos vigentes y bloqueo total sobre `ANULADA`.
- [ ] Anulación lógica: `DELETE` rechazado (`405`), motivo obligatorio (`>= 10` caracteres), registro de actor/instante, `saldo = "0.00"`, bloqueo con pagos vigentes y rechazo de reanulación.
- [ ] Maestro de proveedores: validación de RUC (11 dígitos) y DNI (8 dígitos), unicidad por `(tipo, número)` y conservación histórica de obligaciones al inactivar un proveedor.

## 3. Consulta, filtros e interfaz de usuario

- [ ] Búsqueda por código, proveedor, documento de identidad, número, referencia y comprobante completo `serie-número` combinada con filtros de estado, vencimiento, pago, moneda, tipo y rango de fechas.
- [ ] Paginación y ordenamiento sin multiplicación de filas ni alteración de `total_pagado` y `saldo` cuando existen múltiples referencias o pagos revertidos.
- [ ] Formularios de alta y edición reflejan obligatoriedad dinámica de serie, bloquean campos inmutables y muestran errores de validación por campo.
- [ ] Detalle distingue `estado`, `condicion_vencimiento` y `estado_pago`, y muestra bloque de auditoría en anuladas.
- [ ] Estados especiales del listado (carga, vacío, error y reintento) operan correctamente en escritorio y ventana estrecha.

## 4. Contrato e integración simulada

- [ ] Verificación de contrato OpenAPI sin advertencias de esquema ni diferencias con los endpoints expuestos.
- [ ] Facturación parcial acumulada contra una orden de compra simulada y rechazo de exceso sobre el saldo autorizado (`CP-18`).
- [ ] Control de concurrencia sobre PostgreSQL en facturación simultánea contra la misma orden de compra (`CP-19`).
- [ ] Procesamiento idempotente de eventos `compra.registrada` y `compra.anulada` y manejo de fallo de transporte simulado (`CP-20`).
