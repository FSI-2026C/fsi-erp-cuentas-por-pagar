# Diagrama de contexto C4 — Cuentas por Pagar

Nivel 1 del modelo C4 para el módulo **Cuentas por Pagar** (`HU-01` + preparación técnica de integración `T-18`). Las interacciones con otros módulos del ERP se distinguen explícitamente como **pendientes de contrato bilateral**.

## Diagrama de contexto

```mermaid
flowchart TB
    operador["Operador de Cuentas por Pagar (Usuario del módulo)"]
    admin["Administrador o Auditor técnico"]
    cxp["Módulo Cuentas por Pagar (React SPA + Django REST API + PostgreSQL)"]
    compras["Módulo de Compras (Pendiente de contrato bilateral)"]
    activos["Control de Activos (Pendiente de contrato bilateral)"]
    contabilidad["Motor Contable (Pendiente de contrato bilateral)"]

    operador -- "Registra, consulta, edita y anula obligaciones vía SPA" --> cxp
    admin -- "Consulta esquema OpenAPI y panel Django Admin" --> cxp
    compras -. "Eventos preliminares de OC o consulta HTTP / simulador" .-> cxp
    cxp -. "Proyección de lectura ProyeccionActivoFijoDTO (propuesta)" .-> activos
    cxp -. "Proyección de lectura ProyeccionContableDTO (propuesta)" .-> contabilidad
```

## Relaciones y estado de cada frontera

| Elemento externo | Interacción con Cuentas por Pagar | Estado |
|---|---|---|
| Operador de Cuentas por Pagar | Opera listado, formulario de alta/edición, detalle, anulación lógica y proveedores en la SPA web. | Implementada en el módulo |
| Administrador o Auditor técnico | Revisa datos en `/admin/` y prueba contratos en `/api/docs/` (`/api/schema/`). | Implementada en el módulo |
| Módulo de Compras | Valida referencias `OC` (en modo `SIMULADO` o desde eventos locales persistidos) y recibe eventos preliminares `compra.registrada` / `compra.anulada` en `/api/integracion/compras/eventos/`. | Propuesta preliminar — pendiente de contrato bilateral |
| Control de Activos | Expone la interfaz `PuertoControlActivos` y el traductor `proyectar_para_control_activos` sobre `Obligacion`. | Propuesta — pendiente de contrato bilateral |
| Motor Contable | Expone la interfaz `PuertoContabilidad` y el traductor `proyectar_para_motor_contable` sobre `Obligacion`. | Propuesta — pendiente de contrato bilateral |

## Referencias

- [Arquitectura de integración externa](../../desarrollo/arquitectura.md)
- [Límites del módulo](../limites-modulo.md)
- [ADR-009: Puertos y adaptadores](../decisiones/ADR-009-puertos-adaptadores-integracion.md)
