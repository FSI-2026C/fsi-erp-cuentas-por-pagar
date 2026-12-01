# Mapeo de campos: Facturas de proveedor en Odoo 17.0 hacia Cuentas por Pagar

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Tarea:** [T-06 (#7)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/7)  
**Base de referencia:** [odoo-primer-crud.md](odoo-primer-crud.md), [models.py](../../backend/cuentas_por_pagar/models.py) y [diccionario de datos](../diccionario/README.md)

Este documento traduce el modelo de facturas de proveedor de **Odoo 17.0** (`account.move` con subtipo `in_invoice`) a las entidades implementadas en el módulo de Cuentas por Pagar (`F1T_OBLIGACION`, `F1M_PROVEEDOR` y `F1T_REF_COMPRA`), distinguiendo los campos adoptados, los adaptados a reglas locales y los excluidos del alcance de HU-01.

---

## 1. Mapeo de cabecera (`account.move` `in_invoice` → `Obligacion` / `Proveedor`)

| Campo en Odoo 17.0 (`account.move`) | Etiqueta observada en Odoo | Campo en modelo Django | Nemotécnico en diccionario | Tipo / Restricción en CxP | Observación del mapeo |
|---|---|---|---|---|---|
| `name` | Secuencia interna (`BILL/202X/...`) | `obl_cod` | `OblCod` | `CharField(64)`, PK inmutable | Identificador único de la obligación en CxP. |
| — *(sin equivalente de formulario)* | — | `obl_sol_cod` | `OblSolCod` | `CharField(64)`, `unique=True` | Token de idempotencia propio de CxP (`RE_OblAltaIdem`). |
| `partner_id` | Proveedor (*Vendor*) | `proveedor` (`prv_cod`) | `PrvCod` | `ForeignKey(Proveedor, on_delete=PROTECT)` | Apunta a `f1m_proveedor`; exige registro activo al crear (`RE_PrvEst` permite conservar históricos si pasa a inactivo). |
| `ref` | Referencia de factura (*Bill Reference*) | `tipo_comprobante` + `obl_doc_ser` + `obl_doc_num` | `DocTipCod`, `OblDocSer`, `OblDocNum` | `ForeignKey(TipoComprobante)` + `CharField(64)` | Odoo almacena una cadena libre no única; CxP descompone en tipo SUNAT, serie canónica y número textual, con unicidad compuesta entre vigentes (`uq_obligacion_comprobante_vigente`). |
| `invoice_date` | Fecha de factura (*Bill Date*) | `obl_fec_emi` | `OblFecEmi` | `DateField` (`DATE`) | Fecha civil de emisión del comprobante (`RE_OblEmiVal`). |
| `invoice_date_due` | Fecha de vencimiento (*Due Date*) | `obl_fec_ven` | `OblFecVen` | `DateField` (`DATE`) | Restricción `ck_obligacion_vencimiento_valido`: `obl_fec_ven >= obl_fec_emi`. |
| `currency_id` | Moneda (*Currency*) | `moneda` (`mon_cod`) | `MonCod` | `ForeignKey(Moneda, on_delete=PROTECT)` | Acotado en HU-01 a `PEN` y `USD` activos (`RE_MonPEN`), sin conversión cambiaria. |
| `amount_total` | Importe total (*Total Amount*) | `obl_imp` | `OblImp` | `DecimalField(14, 2)` (`NUMERIC(14,2)`) | En Odoo deriva de líneas e impuestos; en CxP se registra en cabecera y debe ser `> 0` (`ck_obligacion_importe_positivo`). |
| `invoice_line_ids` / `narration` | Líneas de factura (*Invoice Lines*) | `obl_con` | `OblCon` | `CharField(500)`, opcional (`""`) | CxP simplifica la grilla de líneas contables en una glosa comercial general. |
| `state` | Estado (`draft` / `posted` / `cancel`) | `obl_est` | `OblEst` | `CharField(16)` (`REGISTRADA` / `ANULADA`) | Persistido con `ck_obligacion_estado_valido`. |
| — *(asistente de reversión / chatter)* | Motivo (*Reason*) | `obl_anu_mot`, `obl_anu_ins`, `obl_anu_act` | `OblAnuMot`, `OblAnuIns`, `OblAnuAct` | `CharField(500)`, `DateTimeField`, `CharField(128)` | Vacíos en `REGISTRADA` y obligatorios en `ANULADA` (`ck_obligacion_anulacion_coherente`). |
| `create_date`, `create_uid` | Auditoría de creación | `obl_reg_ins`, `obl_reg_act` | `OblRegIns`, `OblRegAct` | `DateTimeField`, `CharField(128)` | Generados y conservados para trazabilidad (`RE_OblActor`). |

---

## 2. Mapeo de datos de proveedor (`res.partner` → `Proveedor`)

| Dato en Odoo 17.0 (`res.partner`) | Campo en `Proveedor` (`f1m_proveedor`) | Nemotécnico en diccionario | Regla aplicada en CxP |
|---|---|---|---|
| Identificador interno de contacto | `prv_cod` | `PrvCod` | PK `VARCHAR(64)`, único e inmutable. |
| Tipo de documento de identidad | `prv_doc_tip` | `PrvDocTip` | Parte de la clave alternativa única `(prv_doc_tip, prv_doc_num)`. |
| `vat` (NIF / RUC / DNI) | `prv_doc_num` | `PrvDocNum` | Conserva ceros iniciales; restricción `uq_proveedor_identidad` (`RE_PrvIdUni`). |
| `name` | `prv_nom` | `PrvNom` | Denominación comercial no vacía (`max_length=200`). |
| `active` | `prv_est_reg` | `PrvEstReg` | Catálogo `A` (Activo), `I` (Inactivo), `*` (Reservado). |

---

## 3. Campos de Odoo excluidos de `F1T_OBLIGACION`

Los siguientes elementos observados en el formulario de Odoo 17.0 ([odoo-primer-crud.md](odoo-primer-crud.md#vista-2-formulario-de-factura-de-proveedor-form-view)) quedan fuera de la entidad `Obligacion` en este módulo:

- **`date` (*Accounting Date*) y `journal_id` (*Journal*):** pertenecen a la imputación contable y libros diarios, responsabilidad del módulo **Motor Contable**.
- **`invoice_line_ids` (cuenta contable, impuestos, cantidad, precio unitario por línea):** no se desagregan en HU-01 para evitar complejidad contable y analítica innecesaria en el primer CRUD.
- **Tasas de cambio y diferencial cambiario:** CxP opera en `PEN` o `USD` sin conversión interna (`RE_MonPEN`).

---

## 4. Mapeo de estados de factura, vencimiento y pago

Mientras Odoo 17.0 combina el ciclo contable (`state`) con un campo de pago (`payment_state`) y evalúa el vencimiento en vista, CxP separa tres dimensiones independientes en `Obligacion`:

1. **`obl_est` (`OblEst`, persistido):** estado formal de la obligación (`REGISTRADA` o `ANULADA`).
2. **`condicion_vencimiento` (calculado):** se determina dinámicamente comparando `obl_fec_ven` con la fecha local (`America/Lima`).
3. **`estado_pago` (derivado):** se calcula a partir de los pagos efectivos sin reverso registrados en `F1T_PAGO`.

### 4.1 Estado del documento (`state` → `obl_est`)

| Estado en Odoo 17.0 (`account.move.state`) | Comportamiento en Odoo | Equivalente en CxP (`obl_est`) | Comportamiento implementado en CxP |
|---|---|---|---|
| `draft` (Borrador) | Editable libremente; admite eliminación física (`unlink`) y no genera obligación exigible. | Sin estado borrador | Las obligaciones se crean directamente como `REGISTRADA`. |
| `posted` (Publicado) | Obligación confirmada con secuencia asignada; puede volver a `draft` según permisos/configuración (*Reset to Draft*). | `REGISTRADA` | Obligación vigente; admite edición controlada (protegiendo `proveedor`, `moneda` y `obl_imp` según `RE_OblInmut`). |
| `cancel` (Cancelado) | Puede restablecerse a `draft` o eliminarse si no tiene asientos encadenados; la anulación formal usa nota de crédito. | `ANULADA` | Anulación lógica irrevocable con `obl_anu_mot`, `obl_anu_ins` y `obl_anu_act`; no admite edición, reactivación ni `DELETE`. |

### 4.2 Condición de vencimiento (`condicion_vencimiento`)

| Situación en Odoo 17.0 | Condición en CxP (`condicion_vencimiento`) | Regla de evaluación |
|---|---|---|
| `state == 'posted'` y `invoice_date_due >= hoy` | `VIGENTE` | `obl_est == "REGISTRADA"` y `obl_fec_ven >= fecha_local`. |
| `state == 'posted'` y `invoice_date_due < hoy` (filtro *Vencidas*) | `VENCIDA` | `obl_est == "REGISTRADA"` y `obl_fec_ven < fecha_local`. |
| `state == 'cancel'` o `draft` | `NO_APLICA` | `obl_est == "ANULADA"`. |

### 4.3 Estado de pago (`payment_state` → `estado_pago`)

| Valor en Odoo 17.0 (`payment_state`) | Equivalente en CxP (`estado_pago`) | Regla de cálculo en `Obligacion` |
|---|---|---|
| `not_paid` (*No pagado*) | `PENDIENTE` | `obl_est == "REGISTRADA"` y suma de pagos sin reverso `<= 0.00`. |
| `partial` (*Parcial*) | `PARCIAL` | `obl_est == "REGISTRADA"` y `0.00 < total_pagado < obl_imp`. |
| `in_payment` / `paid` (*Pagado*) | `PAGADA` | `obl_est == "REGISTRADA"` y `total_pagado >= obl_imp`. |
| `reversed` o documento cancelado | `NO_APLICA` | `obl_est == "ANULADA"` (el saldo calculado es `"0.00"`). |

### 4.4 Diferencias explícitas entre Odoo 17.0 y CxP

- **Sin etapa de borrador ni eliminación física:** en CxP no existe `draft` ni `unlink`; toda obligación registrada conserva su historia en base de datos.
- **Anulación definitiva vs. *Reset to Draft* / Nota de crédito:** en CxP `ANULADA` bloquea cualquier modificación o reapertura y libera la tupla `(proveedor, tipo_comprobante, obl_doc_ser, obl_doc_num)` en el índice parcial `uq_obligacion_comprobante_vigente` para permitir reingresar el comprobante con un nuevo registro.
- **Alcance en HU-01 para pagos:** aunque `estado_pago` existe en el modelo y en la respuesta de lectura, en HU-01 no se registran pagos (`F1T_PAGO` permanece reservada para un incremento posterior), por lo que toda obligación `REGISTRADA` figura con `estado_pago = "PENDIENTE"` y `NO_APLICA` al anularse.

---

## 5. Mapeo de referencias de compra (`invoice_origin` / OC → `F1T_REF_COMPRA`)

En la Captura 3 de [odoo-primer-crud.md](odoo-primer-crud.md#3-captura-3-vista-de-detalle-y-estados-de-una-factura) se observa cómo una factura de proveedor en Odoo se vincula con la orden de compra de origen (`Purchase Orders / P00016`). Odoo implementa ese vínculo combinando un campo textual de origen en cabecera (`invoice_origin`) con relaciones directas por línea hacia el módulo de Compras e Inventario (`purchase.order.line` y `stock.picking`) para realizar emparejamiento por cantidades (*3-way matching*).

En Cuentas por Pagar, al operar de manera desacoplada del módulo de Compras en HU-01, esa trazabilidad se modela mediante la tabla satélite `RefCompra` (`f1t_ref_compra` / `F1T_REF_COMPRA`), sin llaves foráneas físicas ni almacenamiento de cantidades:

| Concepto en Odoo 17.0 | Representación en `RefCompra` (`f1t_ref_compra`) | Nemotécnico en diccionario | Comentario técnico |
|---|---|---|---|
| Código de orden de origen en `account.move.invoice_origin` (ej. `P00016`) | `ref_tip = "OC"`, `ref_ext = "<código>"` | `RefTip`, `RefExt` | Permite vincular una o varias órdenes de compra a una obligación (`obligacion` → `OblCod`). |
| Línea de orden de compra (`purchase.order.line`) | `ref_tip = "OC_LINEA"`, `ref_ext = "<id>"` | `RefTip`, `RefExt` | Reservado para trazabilidad granular cuando se acuerde contrato con Compras. |
| Recepción de almacén (`stock.picking`) | `ref_tip = "RECEPCION"`, `ref_ext = "<id>"` | `RefTip`, `RefExt` | Identificador opaco externo; CxP no administra recepciones físicas. |
| Movimiento/línea de recepción (`stock.move`) | `ref_tip = "RECEPCION_LINEA"`, `ref_ext = "<id>"` | `RefTip`, `RefExt` | Preparado para enlace por línea sin acoplar esquemas. |
| Validación o conformidad de compra | `ref_tip = "CONFORMIDAD"`, `ref_ext = "<id>"` | `RefTip`, `RefExt` | Contemplado en `TIPO_RECURSO_CHOICES` como tipo válido en `F1T_REF_COMPRA`. |

### Restricciones y diferencia de alcance

- **Clave sustituta y unicidad (`RE_RefKComp`):** `RefCompra` utiliza `id` (`BigAutoField`) como clave primaria sustituta y garantiza mediante `uq_ref_compra_pk` que la terna `(obligacion, ref_tip, ref_ext)` no se repita, además de indexar `(ref_tip, ref_ext)` con `ix_ref_compra_tipo_ext`.
- **Sin *3-way matching* ni cantidades en HU-01 (`RE_RefCuant`):** `F1T_REF_COMPRA` guarda identificadores externos opacos de forma opcional. La validación de existencia, obligatoriedad por tipo de gasto y conciliación por cantidades con el módulo de Compras quedan **pendientes de contrato bilateral** con dicho equipo.
