# Referencias de Odoo para incrementos futuros: Pagos

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Tarea:** [T-06 (#7)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/7)  
**Base de referencia:** [odoo-primer-crud.md](odoo-primer-crud.md), [models.py](../../backend/cuentas_por_pagar/models.py) y [diccionario de datos](../diccionario/README.md)

> [!IMPORTANT]
> **Alcance:** Este documento es una **referencia de diseño para incrementos posteriores**. El registro y aplicación de pagos quedan **fuera del alcance de HU-01**; en el primer incremento únicamente se mantienen definidas las tablas y catálogos en `models.py` para evitar migraciones disruptivas futuras.

---

## 1. Flujo de pagos observado en Odoo 17.0 (`account.payment`)

En Odoo 17.0, al consultar una factura de proveedor confirmada (*Posted*, ver [Captura 3 de odoo-primer-crud.md](odoo-primer-crud.md#3-captura-3-vista-de-detalle-y-estados-de-una-factura)), aparece el botón **`Register Payment`**, que abre un asistente modal vinculado al modelo `account.payment`:

- **Asistente de registro:** permite ingresar diario bancario o de caja (`journal_id`), método de pago (`payment_method_line_id`), importe (`amount`), fecha de pago (`date`), moneda (`currency_id`) y memo o referencia (`ref`).
- **Pagos parciales y múltiples facturas:** Odoo permite pagar parcialmente una factura (dejándola en `payment_state = 'partial'` y conservando el saldo abierto) o agrupar múltiples facturas en un mismo lote de pago (*Batch Payment*).
- **Efecto contable inmediato:** al confirmar el pago en Odoo, se genera automáticamente un asiento contable y se concilian parcialmente o totalmente las líneas por pagar (`account.move.line`), actualizando `amount_residual` y `payment_state`.

---

## 2. Comparación con las tablas preparadas en Cuentas por Pagar

En el diccionario de datos y en `backend/cuentas_por_pagar/models.py` ya se encuentran modeladas las tablas referenciales y transaccionales que soportarán el incremento de pagos:

- `F1Z_MEDIO_PAGO` (`MedioPago`, tabla `f1z_medio_pago`)
- `F1Z_BANCO` (`Banco`, tabla `f1z_banco`)
- `F1T_PAGO` (`Pago`, tabla `f1t_pago`)

### 2.1 Comparación estructural (`account.payment` vs. `F1T_PAGO` / `F1Z_*`)

| Dimensión | Odoo 17.0 (`account.payment`) | Diseño preparado en CxP (`F1T_PAGO`, `F1Z_MEDIO_PAGO`, `F1Z_BANCO`) | Regla del diccionario asociada |
|---|---|---|---|
| **Identificador y reintentos** | Secuencia interna (`name`) sin token explícito de idempotencia en API. | `pag_cod` (`PagCod`, PK) + `pag_sol_cod` (`PagSolCod`, `unique=True`). | `RE_PagIdem`: reenviar la misma solicitud no duplica el pago. |
| **Destino del pago** | Puede aplicarse a una o varias `account.move`, o quedar como anticipo no conciliado. | `obligacion` (`obl_cod` / `OblCod`, FK `PROTECT` hacia `F1T_OBLIGACION`). | `RE_PagDestino`: cada pago tiene un único destino; no admite reparto ni anticipos. |
| **Pagos parciales y saldo** | Soportados; `amount_residual` refleja el pendiente tras conciliación contable. | `pag_imp` (`PagImp`, `NUMERIC(14,2)`, `ck_pago_importe_positivo` `> 0`); admite pagos parciales. | `RE_PagInt`, `RE_PagSaldo`: suma de pagos efectivos `<= obl_imp`; el saldo se calcula en consulta (`RE_OblEstDer`). |
| **Moneda del pago** | Permite pagar en moneda distinta con cálculo automático de diferencial cambiario. | Hereda la moneda de la obligación destino sin columna de moneda propia en `F1T_PAGO`. | `RE_MonCoin`: pago y obligación operan en la misma moneda (`PEN` o `USD`). |
| **Fecha de pago** | `date` del pago contable. | `pag_fec` (`PagFec`, `DateField`). | `RE_PagFecVal`: fecha válida e igual o posterior a la emisión (`obl_fec_emi`). |
| **Medio de pago y banco** | `journal_id` (diario de banco o efectivo) y `payment_method_line_id`. | `medio_pago` (`med_cod` → `F1Z_MEDIO_PAGO`: `EFECTIVO` / `TRANSFERENCIA`) y `banco` opcional (`ban_cod` → `F1Z_BANCO`). | `RE_MedAct`, `RE_BanUso`, `RE_PagMed`: efectivo sin banco ni referencia; transferencia exige ambos. |
| **Referencia bancaria** | Campo `ref` / memo libre. | `pag_ref_ban` (`PagRefBan`, `CharField(128)`). | `RE_RefBanc`: obligatoria en transferencia, vacía en efectivo. |
| **Auditoría y concurrencia** | `create_date`, `create_uid` y bloqueo de diario contable. | `pag_reg_ins` (`PagRegIns`), `pag_reg_act` (`PagRegAct`) y confirmación transaccional. | `RE_PagAtom`, `RE_PagConcur`: serializar por obligación dentro de `transaction.atomic()`. |

### 2.2 Catálogos preparados en `cargar_catalogos.py`

El comando `python manage.py cargar_catalogos` ya pobla los valores iniciales de los catálogos de pago:
- **`F1Z_MEDIO_PAGO`:** `EFECTIVO` y `TRANSFERENCIA`.
- **`F1Z_BANCO`:** `BCP`, `BBVA`, `INTERBANK` y `SCOTIABANK` (catálogo puramente referencial; no administra cuentas ni saldos bancarios según `RE_BanUso`).
