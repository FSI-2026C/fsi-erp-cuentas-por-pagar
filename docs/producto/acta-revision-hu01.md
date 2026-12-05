# Acta de Revisión y Aceptación Funcional — HU-01

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Historia de usuario:** [HU-01 — Gestionar las obligaciones de Cuentas por Pagar (#1)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/1)  
**Tarea asociada:** [T-21 (#22)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/22)  
**Versión evaluada:** `v0.2.0` (rama `main`)  
**Estado del acta:** **Borrador pendiente de sesión de demostración y firma del Product Owner**

> [!IMPORTANT]
> **Documento sin firma.** Las columnas de conformidad presencial del Product Owner permanecen intencionalmente pendientes hasta la ejecución de la sesión de demostración siguiendo el [guion de demostración](guion-demostracion.md). La verificación técnica automatizada previa puede consultarse en [docs/desarrollo/producto.md](../desarrollo/producto.md#5-verificaciones-realizadas).

---

## 1. Datos de la sesión

| Campo | Valor |
|---|---|
| **Product Owner** | Fernando Rafael Solsol Choque (`Fernando-Solsol`) |
| **Fecha de sesión** | *Pendiente de programar* |
| **Entorno de revisión** | Local (`PostgreSQL` + `Django/DRF` + `React/Vite`) |
| **Guion utilizado** | [guion-demostracion.md](guion-demostracion.md) |

---

## 2. Lista de verificación por criterio de aceptación (`CA-01` a `CA-08`)

| Criterio | Descripción resumida | Evidencia demostrada en sesión | Conformidad del PO | Observaciones |
|---|---|---|---|---|
| `CA-01` | Registro de obligaciones (validación de campos, serie condicional, monedas `PEN`/`USD`, importes positivos y fechas). | *Pendiente* | `[ ] Conforme` / `[ ] Con observaciones` | |
| `CA-02` | Control de duplicidad documental en `REGISTRADA` y reingreso permitido tras `ANULADA`. | *Pendiente* | `[ ] Conforme` / `[ ] Con observaciones` | |
| `CA-03` | Idempotencia de alta con `obl_sol_cod` / `Idempotency-Key` y rechazo `409` ante carga distinta. | *Pendiente* | `[ ] Conforme` / `[ ] Con observaciones` | |
| `CA-04` | Consulta, búsqueda textual y filtros combinados (estado, vencimiento, pago, moneda, tipo, fechas y paginación). | *Pendiente* | `[ ] Conforme` / `[ ] Con observaciones` | |
| `CA-05` | Vista de detalle completa con importes en texto exacto, referencias de compra y bloques de auditoría. | *Pendiente* | `[ ] Conforme` / `[ ] Con observaciones` | |
| `CA-06` | Modificación controlada en `REGISTRADA`, inmutabilidad económica (`RE_OblInmut`) y bloqueo en `ANULADA`. | *Pendiente* | `[ ] Conforme` / `[ ] Con observaciones` | |
| `CA-07` | Anulación lógica irreversible con motivo (10–500 caracteres), saldo `0.00` y prohibición de borrado físico. | *Pendiente* | `[ ] Conforme` / `[ ] Con observaciones` | |
| `CA-08` | Gestión local de proveedores (RUC/DNI únicos, ceros iniciales, `RE_PrvEst`) y consulta de catálogos SUNAT. | *Pendiente* | `[ ] Conforme` / `[ ] Con observaciones` | |

---

## 3. Alcance diferido e integraciones pendientes

Se deja constancia de que quedan fuera del alcance de aceptación de **HU-01** y sujetos a incrementos posteriores o acuerdos bilaterales:

- Registro, consulta y reverso de pagos (`F1T_PAGO`, `F1T_REVERSO_PAGO`).
- Contratos bilaterales definitivos con **Compras**, **Control de Activos** y **Motor Contable** (validados en `v0.2.0` únicamente con adaptadores preliminares/simulados).

---

## 4. Cierre y firmas

| Rol | Integrante | Estado | Fecha |
|---|---|---|---|
| **Product Owner** | Fernando Rafael Solsol Choque (`Fernando-Solsol`) | *Pendiente de firma* | *Pendiente* |
| **QA / Tester (testigo)** | Flor de Liz Velazque Quispe (`Deliz23`) | *Pendiente* | *Pendiente* |
| **Scrum Master (testigo)** | José León Enrique Hatches Curo (`LeonHatches`) | *Pendiente* | *Pendiente* |
