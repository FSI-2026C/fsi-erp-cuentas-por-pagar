# Documentación de Producto — Cuentas por Pagar (HU-01)

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Fernando Rafael Solsol Choque (`Fernando-Solsol`) — Product Owner  
**Historia de usuario:** [HU-01 (#1)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/1) · **Criterios:** [T-02 (#3)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/3) · **Validación:** [T-21 (#22)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/22)

## Propósito

Esta carpeta reúne la documentación funcional elaborada desde el rol de Product Owner para detallar, ejemplificar, operar y respaldar la aceptación de **HU-01: Gestionar las obligaciones de Cuentas por Pagar**.

La definición oficial consolidada de los criterios de aceptación (`CA-01` a `CA-08`), las decisiones reversibles adoptadas sobre estados e inmutabilidad, la revisión funcional de los bocetos (`T-10`) y la matriz de verificación técnica (`T-21`) residen en [docs/desarrollo/producto.md](../desarrollo/producto.md).

## Documentos disponibles

| Documento | Propósito | Estado |
|---|---|---|
| [escenarios-aceptacion.md](escenarios-aceptacion.md) | Escenarios Gherkin (`CA-01` a `CA-08`) trazados a las reglas del diccionario de datos. | Publicado |
| [definicion-listo-terminado.md](definicion-listo-terminado.md) | Criterios propuestos de *Definition of Ready* (DoR) y *Definition of Done* (DoD) para HU-01. | Publicado (propuesta para validación del equipo) |
| [glosario.md](glosario.md) | Glosario funcional de términos de Cuentas por Pagar y distinción de conceptos. | Publicado |
| [backlog-incrementos.md](backlog-incrementos.md) | Propuesta de backlog posterior (pagos, reversos, conciliación) y dependencias intermodulares. | Publicado (propuestas fuera de HU-01) |
| [priorizacion-reglas.md](priorizacion-reglas.md) | Priorización MoSCoW de las reglas `RE_*` aplicables a HU-01 e incrementos posteriores. | Publicado |
| [manual-usuario.md](manual-usuario.md) | Guía operativa de navegación, listado, registro, edición, detalle, anulación, proveedores y errores frecuentes. | Publicado |
| [guion-demostracion.md](guion-demostracion.md) | Guion paso a paso por criterio (`CA-01`..`CA-08`) usando los datos de prueba reproducibles. | Publicado |
| [acta-revision-hu01.md](acta-revision-hu01.md) | Plantilla de acta de revisión y conformidad funcional de HU-01. | Pendiente de sesión y firma del PO |

## Documentos de referencia del proyecto

- [Criterios oficiales, revisión de bocetos y matriz de verificación](../desarrollo/producto.md)
- [Planificación del primer CRUD](../planificacion/primer-crud.md)
- [Diccionario de datos](../diccionario/README.md) y [reglas de negocio](../diccionario/DICCIONARIO%20DE%20DATOS%20-%20Reglas.csv)
- [Bocetos de pantallas](../bocetos/README.md)
- [Referencias funcionales de Odoo](../referencias/odoo-primer-crud.md)
- [Datos reproducibles de prueba](../../database/02_datos_prueba.sql)
