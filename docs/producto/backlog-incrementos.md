# Backlog de Incrementos Posteriores y Dependencias — Cuentas por Pagar

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Fernando Rafael Solsol Choque (`Fernando-Solsol`) — Product Owner  
**Referencias:** [Alcance oficial HU-01](../desarrollo/producto.md) y [Reglas del diccionario de datos](../diccionario/DICCIONARIO%20DE%20DATOS%20-%20Reglas.csv)

Este documento reúne las propuestas de historias de usuario posteriores a **HU-01** y las dependencias funcionales identificadas con otros módulos del ERP.

> [!IMPORTANT]
> Todas las historias y capacidades descritas en este documento son **PROPUESTAS fuera del alcance de HU-01**, pendientes de priorización, estimación y validación por parte del equipo y de los acuerdos bilaterales entre módulos.

---

## 1. Propuesta de incremento de pagos (fuera de HU-01)

El esquema de datos ya reserva las tablas `F1T_PAGO`, `F1Z_MEDIO_PAGO` y `F1Z_BANCO`, pero la operación funcional pertenece a un incremento posterior a HU-01.

### HU-02 (Propuesta) — Registrar y aplicar pagos a obligaciones

- **Objetivo:** Como usuario de Tesorería / Cuentas por Pagar, quiero registrar pagos totales o parciales contra una obligación en estado `REGISTRADA` para reducir su saldo pendiente de forma exacta y auditable.
- **Alcance funcional propuesto:**
  - Aplicación íntegra de cada pago a una sola obligación, admitiendo pagos parciales sucesivos hasta cubrir el importe (`RE_PagInt`, `RE_PagSaldo`, `RE_PagDestino`).
  - Exigencia de coincidencia estricta entre la moneda del pago y la moneda de la obligación (`RE_MonCoin`).
  - Control de saldo disponible bajo concurrencia para evitar sobrepagos (`RE_PagSaldo`, `RE_PagConcur`, `RE_PagAtom`).
  - Validación de importe positivo y fecha de pago no anterior a la fecha de emisión del comprobante (`RE_PagImpPos`, `RE_PagFecVal`).
  - Reglas diferenciadas por medio de pago (`RE_MedAct`, `RE_PagMed`, `RE_BanUso`, `RE_BanCond`, `RE_RefBanc`): `EFECTIVO` sin banco ni referencia bancaria; `TRANSFERENCIA` con banco activo y referencia bancaria obligatorios.
  - Idempotencia de registro mediante `PagSolCod` (`RE_PagIdem`) y trazabilidad de actor e instante (`RE_PagActor`).

### HU-03 (Propuesta) — Consultar historial de pagos y estado de liquidación

- **Objetivo:** Como usuario de Cuentas por Pagar, quiero visualizar los pagos aplicados a cada obligación y el recálculo automático de su saldo y estado de pago (`PENDIENTE`, `PARCIAL`, `PAGADA`).
- **Alcance funcional propuesto:**
  - Listado cronológico de pagos por obligación dentro de la ficha de detalle.
  - Consulta consolidada de obligaciones con saldo pendiente próximo a vencer.
  - Administración de los catálogos `F1Z_MEDIO_PAGO` y `F1Z_BANCO` (habilitación/inactivación sin afectar pagos previos).

---

## 2. Propuesta de reversos de pago y conciliación bancaria (fuera de HU-01)

### HU-04 (Propuesta) — Revertir pagos erróneos de forma íntegra

- **Objetivo:** Como supervisor autorizado de Cuentas por Pagar, quiero revertir íntegramente un pago registrado por error sin eliminar su registro para recomponer el saldo exigible de la obligación y preservar la pista de auditoría.
- **Alcance funcional propuesto (`F1T_REVERSO_PAGO`):**
  - Reversión íntegra vinculada a un único pago (`RE_RevPagPK`), admitiendo como máximo un reverso por pago y prohibiendo revertir un reverso (`RE_RevUnico`).
  - Exclusión automática del pago revertido en el cálculo de `total_pagado`, `saldo` y `estado_pago` de la obligación (`RE_RevEfect`).
  - Exigencia de motivo obligatorio (`RE_RevMot`), autorización restringida por rol (`RE_RevPerm`) e idempotencia mediante `RevSolCod` (`RE_RevIdem`).
  - Al revertirse el último pago vigente de una obligación, esta vuelve a estar habilitada para edición documental o anulación lógica si el negocio lo requiere.

### HU-05 (Propuesta) — Conciliación bancaria referencial de transferencias

- **Objetivo:** Como responsable de Tesorería / Cuentas por Pagar, quiero contrastar las transferencias registradas con los movimientos bancarios reportados para validar que la referencia bancaria (`PagRefBan`) corresponda a un desembolso confirmado.
- **Alcance funcional propuesto:**
  - Definición del ámbito de unicidad de `PagRefBan` por banco y fecha en coordinación con el módulo o fuente bancaria correspondiente.
  - Reporte de pagos por transferencia pendientes de verificación o con discrepancia entre referencia bancaria e importe.
  - El catálogo `F1Z_BANCO` continúa siendo referencial y no sustituye una contabilidad de cuentas bancarias salvo ampliación explícita de alcance.

---

## 3. Dependencias funcionales con otros módulos del ERP

La operación integrada del módulo de Cuentas por Pagar requiere acuerdos explícitos con otros equipos del ERP. **Ninguna de estas integraciones sustituye la autonomía de HU-01 hasta su formalización bilateral.**

| Módulo externo | Objeto de dependencia funcional | Estado | Responsabilidad fuera de Cuentas por Pagar |
|---|---|---|---|
| **Compras (`ERP_Mostrito_Modulo_Compras`)** | Fuente maestra de proveedores, obligatoriedad de referencia a orden de compra (`OC`, `OC_LINEA`, `RECEPCION`, `RECEPCION_LINEA`, `CONFORMIDAD`), validación de saldo por facturar y conciliación por cantidades (`RE_RefCuant`). | **Pendiente de acuerdo bilateral** | Emisión, aprobación y anulación de órdenes de compra, gestión de recepciones y conformidades. |
| **Control de Activos** | Identificación de obligaciones vinculadas a compras patrimoniales frente a gastos corrientes y notificación de alta o anulación de obligaciones con impacto en activos fijos. | **Pendiente de acuerdo bilateral** | Alta patrimonial, clasificación de bienes, depreciación y control físico de activos. |
| **Motor Contable** | Esquema de proyección de obligaciones, pagos y reversos para contabilización automática de provisiones, egresos e impuestos. | **Pendiente de acuerdo bilateral** | **Los asientos contables, cuentas del plan contable, impuestos y libros corresponden exclusivamente al Motor Contable.** |

### Puntos por cerrar en acuerdos bilaterales

1. **Con Compras:** confirmar si el maestro de proveedores será sincronizado desde Compras o consultado de forma federada, qué tipos de gasto exigen orden de compra previa y qué módulo actualiza el estado de facturación de la orden (`RE_RefExt`, `RE_RefCuant`).
2. **Con Control de Activos:** acordar qué atributos de identificación comercial y de referencia de compra necesita consumir cuando una obligación corresponde a adquisición de activo fijo.
3. **Con Motor Contable:** definir los eventos y campos mínimos que requiere para generar los asientos de provisión de obligación, cancelación por pago y reversión, sin trasladar lógica de asientos contables al módulo de Cuentas por Pagar.
