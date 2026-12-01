# Mapeo de campos: Facturas de proveedor en Odoo 17.0 hacia Cuentas por Pagar

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Tarea:** [T-06 (#7)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/7)  
**Base de referencia:** [odoo-primer-crud.md](odoo-primer-crud.md), [models.py](../../backend/cuentas_por_pagar/models.py) y [diccionario de datos](../diccionario/README.md)

Este documento traduce el modelo de facturas de proveedor de **Odoo 17.0** (`account.move` con subtipo `in_invoice`) a las entidades implementadas en el módulo de Cuentas por Pagar (`F1T_OBLIGACION` y `F1M_PROVEEDOR`), distinguiendo los campos adoptados, los adaptados a reglas locales y los excluidos del alcance de HU-01.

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
