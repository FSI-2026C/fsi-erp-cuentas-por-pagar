# Guion de Demostración Funcional — HU-01

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Fernando Rafael Solsol Choque (`Fernando-Solsol`) — Product Owner  
**Datos base requeridos:** [database/02_datos_prueba.sql](../../database/02_datos_prueba.sql)  
**Criterios evaluados:** `CA-01` a `CA-08` ([producto.md](../desarrollo/producto.md))

---

## 1. Preparación previa a la sesión

1. Verificar que PostgreSQL tenga aplicadas las migraciones (`python manage.py migrate`) y cargados los datos reproducibles de [database/02_datos_prueba.sql](../../database/02_datos_prueba.sql).
2. Confirmar que el backend responda en `http://localhost:8000/api/salud/` (`estado: "ok"`) y el frontend en `http://localhost:5173/#/obligaciones`.
3. Abrir el listado inicial y verificar las **6 obligaciones base**:
   - `OBL-2026-0001` (`PRV-001`, Factura `F001-00001248`, `S/ 12,450.00`, `Registrada`, ref. `OC-2026-0142`)
   - `OBL-2026-0002` (`PRV-002`, Factura `F002-00000856`, `S/ 8,750.00`, `Registrada`)
   - `OBL-2026-0003` (`PRV-004`, Factura `E001-00000189`, `S/ 5,800.00`, `Registrada` y `Vencida`)
   - `OBL-2026-0004` (`PRV-005`, Factura `F003-00000672`, `$ 4,200.00`, `Registrada`, ref. `OC-2026-0210`)
   - `OBL-2026-0005` (`PRV-003`, Recibo por Servicios Públicos `00099120` sin serie, `S/ 640.50`, `Registrada`)
   - `OBL-2026-0006` (`PRV-002`, Factura `F002-00000812`, `S/ 6,400.00`, `Anulada`)

---

## 2. Secuencia paso a paso por criterio de aceptación

### Paso 1 — Consulta, búsqueda y filtros (`CA-04`)

1. En **Buscar obligación**, escribir `F001-00001248` y confirmar que la tabla filtra únicamente a `OBL-2026-0001` (*Distribuidora del Sur S.A.C.*).
2. Pulsar **Limpiar filtros**.
3. En **Estado**, seleccionar *Vencidas* y verificar que aparece `OBL-2026-0003` (`E001-00000189`) con la etiqueta adicional **Vencida** en ámbar.
4. En **Estado**, seleccionar *Anuladas* y verificar que aparece `OBL-2026-0006` (`F002-00000812`) con los botones **Editar** y **Anular** deshabilitados.
5. Expandir **Filtros adicionales**, seleccionar **Moneda = USD** (tras limpiar estado) y verificar que aparece `OBL-2026-0004`.

### Paso 2 — Consulta de detalle (`CA-05`)

1. Limpiar filtros y pulsar **Ver** en `OBL-2026-0001`. Verificar: importe `S/ 12,450.00`, saldo pendiente `S/ 12,450.00`, referencia `OC-2026-0142`, condición `Vigente`, estado de pago `Pendiente` y sección **Datos de registro** (`operador.cxp`).
2. Regresar con **← Volver al listado** y pulsar **Ver** en `OBL-2026-0006`. Verificar: estado `Anulada`, condición `No aplica`, estado de pago `No aplica`, saldo pendiente `S/ 0.00` y sección **Datos de anulación** con motivo, actor `supervisor.cxp` e instante.

### Paso 3 — Registro válido y validaciones (`CA-01`)

1. Pulsar **Registrar obligación**. Verificar que el proveedor inactivo `PRV-006` (*Consultoría Técnica Prueba (Inactivo)*) no aparece en la lista de proveedores seleccionables.
2. Intentar guardar con importe `0.00` o fecha de vencimiento anterior a la de emisión: verificar el bloqueo en pantalla (*«Revise los campos marcados.»*) y la señalización en el campo afectado.
3. Registrar una obligación válida para `PRV-001`, tipo **Recibo por servicios públicos (`14`)**: comprobar que **Serie** pasa a ser opcional, dejarla vacía, ingresar número `00099999`, fechas válidas, moneda `USD`, importe `320.50` y guardar. Confirmar redirección al detalle con serie `—` y saldo `$ 320.50`.

### Paso 4 — Duplicidad documental y reingreso tras anulación (`CA-02`)

1. Abrir **Registrar obligación** e intentar registrar para `PRV-001`, tipo **Factura (`01`)**, serie `" f001 "` (con espacios y minúsculas) y número `00001248`. Confirmar rechazo por comprobante duplicado (`COMPROBANTE_DUPLICADO`).
2. En el mismo formulario o en un alta nueva, registrar para `PRV-002` (*Tecnología Andina S.R.L.*), tipo **Factura (`01`)**, serie `F002`, número `00000812` (comprobante de la obligación previamente `ANULADA` `OBL-2026-0006`). Confirmar que el sistema permite el reingreso asignando un código nuevo y conservando intacta `OBL-2026-0006`.

### Paso 5 — Idempotencia de alta (`CA-03`)

1. En Swagger UI (`http://localhost:8000/api/docs/`) o mediante cliente HTTP, ejecutar `POST /api/obligaciones/` con un `obl_sol_cod` nuevo (por ejemplo, `demo-idem-001`) y observar respuesta `201`.
2. Reenviar exactamente la misma petición con `demo-idem-001`: verificar respuesta `200` devolviendo el mismo `obl_cod`.
3. Reenviar `demo-idem-001` modificando `obl_imp`: verificar rechazo `409 CONFLICTO_IDEMPOTENCIA`.

### Paso 6 — Modificación controlada (`CA-06`)

1. Desde el listado, pulsar **Editar** en `OBL-2026-0002` (`F002-00000856`).
2. Mostrar que **Proveedor**, **Moneda** e **Importe** están bloqueados con el texto *«Dato económico inmutable (RE_OblInmut).»*.
3. Modificar la **Fecha de vencimiento** y el **Concepto**, pulsar **Guardar cambios** y comprobar la actualización en la vista de detalle.
4. Navegar manualmente a `#/obligaciones/OBL-2026-0006/editar` y comprobar que el sistema impide editar mostrando *«La obligación está anulada.»*.

### Paso 7 — Anulación lógica (`CA-07`)

1. En la obligación de prueba creada en el Paso 3, pulsar **Anular obligación** en su vista de detalle.
2. Intentar confirmar con un motivo de menos de 10 caracteres (por ejemplo, `Error`): verificar validación en el modal.
3. Ingresar un motivo válido (por ejemplo, `Anulación de demostración por registro de prueba.`), confirmar y verificar en el listado/detalle que cambió a `Anulada`, conserva el registro con saldo `0.00` y registra el motivo en **Datos de anulación**.

### Paso 8 — Gestión de proveedores (`CA-08`)

1. Ingresar a **Proveedores** (`#/proveedores`) desde el menú lateral.
2. Pulsar **Registrar proveedor**, probar un RUC de longitud distinta a 11 dígitos para verificar la validación de formato y luego registrar un proveedor válido.
3. Verificar que `PRV-006` figura con estado **Inactivo** y recordar que las obligaciones históricas asociadas a un proveedor inactivo permanecen disponibles para consulta (`RE_PrvEst`).
