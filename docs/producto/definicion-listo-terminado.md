# Definición de Listo (DoR) y Definición de Terminado (DoD) — HU-01

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Fernando Rafael Solsol Choque (`Fernando-Solsol`) — Product Owner  
**Historia asociada:** [HU-01 (#1)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/1)  
**Estado del documento:** Propuesta del Product Owner (pendiente de validación del equipo)

---

## 1. Propósito

Establecer criterios explícitos de entrada (*Definition of Ready*, DoR) y de cierre (*Definition of Done*, DoD) para **HU-01: Gestionar las obligaciones de Cuentas por Pagar** y sus tareas derivadas, de modo que el equipo comparta una misma referencia antes de implementar y antes de considerar aceptado el incremento.

> [!NOTE]
> Este documento constituye una **propuesta del Product Owner pendiente de validación del equipo** en coordinación con Arquitectura, Backend, Frontend, QA y Scrum Master.

---

## 2. Definición de Listo (DoR) — Propuesta

Una tarea o subcomponente de **HU-01** se considera lista para pasar a implementación cuando cumple las siguientes condiciones:

1. **Alcance y criterios definidos:** Los criterios de aceptación (`CA-01` a `CA-08`) y los límites del incremento están documentados en [producto.md](../desarrollo/producto.md) sin ambigüedades bloqueantes.
2. **Modelo de datos y reglas trazadas:** Las entidades (`F1M_PROVEEDOR`, `F1Z_TIPO_COMPROBANTE`, `F1Z_MONEDA`, `F1T_OBLIGACION`, `F1T_REF_COMPRA`) y las reglas `RE_*` aplicables están identificadas en el [diccionario de datos](../diccionario/README.md).
3. **Referencia visual revisada:** Para tareas de interfaz, existen bocetos revisados funcionalmente ([bocetos](../bocetos/README.md) y revisión `T-10`) con las observaciones incorporadas.
4. **Dependencias identificadas:** Se distinguen claramente las capacidades locales de HU-01 frente a integraciones externas pendientes de acuerdo bilateral (Compras, Control de Activos y Motor Contable).
5. **Criterios de verificación previstos:** Existen casos de prueba trazables a cada criterio de aceptación que permiten comprobar el comportamiento esperado en datos, servicios e interfaz.

---

## 3. Definición de Terminado (DoD) — Propuesta

El incremento **HU-01** se considera terminado desde la perspectiva de producto cuando se satisfacen todos los puntos siguientes:

| Dimensión | Criterio propuesto de terminado |
|---|---|
| **Reglas e integridad de datos** | Las reglas obligatorias (`RE_OblKDoc`, `RE_OblEstVal`, `RE_OblAnuCoh`, `RE_OblImpPos`, `RE_OblVenVal`, `RE_OblInmut`, `RE_OblAltaIdem`, `RE_PrvIdUni`, `RE_TipDocAct`, `RE_MonPEN`) se cumplen tanto en la lógica de negocio como en restricciones de base de datos. |
| **Precisión monetaria** | Los importes (`OblImp` y saldo calculado) se almacenan, intercambian y presentan con exactamente dos decimales sin aritmética de punto flotante. |
| **Auditoría y no borrado** | Toda obligación conserva actor e instante de registro; la anulación lógica impide el borrado físico y exige motivo (10 a 500 caracteres), actor e instante. |
| **Experiencia operativa** | Las cuatro vistas acordadas (listado con búsqueda y filtros, formulario de alta/edición con protección de campos inmutables, detalle completo y confirmación de anulación) operan conectadas sobre datos reales y cubren estados de carga, vacío y error. |
| **Verificación de calidad** | Se han ejecutado y superado las verificaciones automatizadas de backend, frontend y la matriz de casos trazada a `CA-01`..`CA-08`, con los defectos críticos resueltos. |
| **Documentación de producto y entrega** | La documentación funcional, el manual operativo, el guion de demostración y el acta de revisión están disponibles en `docs/producto/`. |
| **Aceptación formal** | El Product Owner valida el flujo completo en sesión de demostración y registra la conformidad en el acta de revisión de HU-01. |
