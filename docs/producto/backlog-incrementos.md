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
  - Aplicación íntegra de cada pago a una sola obligación, admitiendo pagos parciales sucesivos hasta cubrir el importe (`RE_PagInt`, `RE_PagDestino`).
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
