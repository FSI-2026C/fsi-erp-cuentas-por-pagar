# Conjunto de datos de prueba reproducible

El archivo [database/02_datos_prueba.sql](../database/02_datos_prueba.sql) define el conjunto inicial de datos ficticios para ejecutar pruebas manuales y automatizadas del módulo Cuentas por Pagar (`HU-01`) sobre una base de datos PostgreSQL de pruebas.

## 1. Prerrequisitos y alcance

- Ejecutar únicamente sobre una base de datos de pruebas con el esquema de migraciones de Django ya aplicado (`python manage.py migrate`).
- No contiene credenciales ni datos reales de personas o empresas.
- Se ejecuta dentro de una transacción explícita (`BEGIN; ... COMMIT;`).

## 2. Inventario de datos cargados

### 2.1 Catálogos referenciales (`f1z_*`)

| Tabla | Cantidad | Registros incluidos | Propósito en pruebas |
|---|---:|---|---|
| `f1z_tipo_comprobante` | 6 | `01` Factura (`doc_req_ser = TRUE`, `A`), `02` Recibo por Honorarios (`TRUE`, `A`), `03` Boleta de Venta (`TRUE`, `A`), `08` Nota de Débito (`TRUE`, `A`), `14` Recibo por Servicios Públicos (`FALSE`, `A`), `99` Documento Referencial Inactivo (`TRUE`, `I`) | Validar tipos activos vs. inactivo (`99`) y obligatoriedad dinámica de serie (`14` sin serie). |
| `f1z_moneda` | 3 | `PEN` Sol peruano (`A`), `USD` Dólar estadounidense (`A`), `EUR` Euro (`I`) | Validar monedas habilitadas (`PEN`, `USD`) y rechazo de moneda inactiva (`EUR`). |
| `f1z_medio_pago` | 2 | `EFECTIVO` (`A`), `TRANSFERENCIA` (`A`) | Preparar pruebas de pagos vinculados y bloqueo de cambios documentales/anulación. |
| `f1z_banco` | 4 | `BCP`, `BBVA`, `INTERBANK`, `SCOTIABANK` (todos `A`) | Catálogo referencial para escenarios con pagos por transferencia. |

### 2.2 Maestro local de proveedores (`f1m_proveedor`)

| Código | Tipo doc. | Número doc. | Razón social / nombre | Estado | Uso en pruebas |
|---|---|---|---|---|---|
| `PRV-001` | `6` (RUC) | `20900123451` | Distribuidora del Sur S.A.C. | `A` | Proveedor activo con obligación vigente en `PEN` y referencia `OC`. |
| `PRV-002` | `6` (RUC) | `20900234562` | Tecnología Andina S.R.L. | `A` | Proveedor activo con una obligación vigente y una anulada. |
| `PRV-003` | `6` (RUC) | `20900345673` | Papelería San Francisco S.A.C. | `A` | Proveedor activo con recibo de servicio sin serie (`14`). |
| `PRV-004` | `6` (RUC) | `20900456784` | Servicios Integrales Arequipa S.A.C. | `A` | Proveedor activo con obligación vencida. |
| `PRV-005` | `6` (RUC) | `20900567895` | Equipamiento del Pacífico S.A. | `A` | Proveedor activo con obligación en `USD` y referencia `OC`. |
| `PRV-006` | `1` (DNI) | `40123456` | Consultoría Técnica Prueba (Inactivo) | `I` | Validar bloqueo de registro para proveedor inactivo (`CA-01`). |

### 2.3 Obligaciones (`f1t_obligacion`) y referencias (`f1t_ref_compra`)

| Código | Token (`obl_sol_cod`) | Proveedor | Comprobante | Emisión / Vencimiento | Moneda e importe | Estado y particularidad |
|---|---|---|---|---|---|---|
| `OBL-2026-0001` | `seed-sol-0001` | `PRV-001` | `01` · `F001-00001248` | `2026-11-15` / `2026-12-20` | `PEN` `12450.00` | `REGISTRADA`, vigente al corte inicial de diciembre, asociada a `OC-2026-0142`. |
| `OBL-2026-0002` | `seed-sol-0002` | `PRV-002` | `01` · `F002-00000856` | `2026-11-18` / `2026-12-28` | `PEN` `8750.00` | `REGISTRADA`, vigente sin referencia externa. |
| `OBL-2026-0003` | `seed-sol-0003` | `PRV-004` | `01` · `E001-00000189` | `2026-10-12` / `2026-10-30` | `PEN` `5800.00` | `REGISTRADA`, vencida respecto a diciembre 2026. |
| `OBL-2026-0004` | `seed-sol-0004` | `PRV-005` | `01` · `F003-00000672` | `2026-11-20` / `2026-12-30` | `USD` `4200.00` | `REGISTRADA`, moneda `USD`, asociada a `OC-2026-0210`. |
| `OBL-2026-0005` | `seed-sol-0005` | `PRV-003` | `14` · `00099120` (sin serie) | `2026-11-22` / `2026-12-18` | `PEN` `640.50` | `REGISTRADA`, `obl_doc_ser` vacío (`''`). |
| `OBL-2026-0006` | `seed-sol-0006` | `PRV-002` | `01` · `F002-00000812` | `2026-11-05` / `2026-12-05` | `PEN` `6400.00` | `ANULADA` el `2026-11-06 16:00:00-05:00` por `supervisor.cxp` con motivo de digitación errónea. |

Las dos referencias de compra en `f1t_ref_compra` corresponden a `OBL-2026-0001` (`OC` / `OC-2026-0142`) y `OBL-2026-0004` (`OC` / `OC-2026-0210`).

## 3. Idempotencia y ejecución

Todas las sentencias `INSERT` del archivo emplean `ON CONFLICT (...) DO NOTHING` sobre la clave primaria de cada tabla (y sobre `(obl_cod, ref_tip, ref_ext)` en `f1t_ref_compra`). En consecuencia, volver a ejecutar el script sobre la misma base de pruebas no falla ni duplica filas ni sobrescribe los registros ya cargados.

Para cargar los datos desde la raíz del repositorio sobre una base local de pruebas con migraciones aplicadas:

```powershell
psql -h localhost -U postgres -d cxp_erp_fsi -f database/02_datos_prueba.sql
```

Si la base local usa otro usuario configurado en `backend/.env`, reemplazar `postgres` por dicho usuario sin registrar contraseñas en archivos del repositorio.
