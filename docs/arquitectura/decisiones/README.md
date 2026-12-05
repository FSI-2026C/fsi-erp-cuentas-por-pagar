# Registro de decisiones de arquitectura (ADR)

Este directorio reúne las decisiones técnicas relevantes del módulo de **Cuentas por Pagar** (Tribu de Egresos), complementando la visión general en [ARQUITECTURA.md](../ARQUITECTURA.md) y la estructura en [GUIA_IMPLEMENTACION.md](../GUIA_IMPLEMENTACION.md).

## Leyenda de estados

| Estado | Significado |
|---|---|
| **Confirmada por el equipo** | Tecnología o convención de stack establecida previamente por el equipo del proyecto en la documentación base. |
| **Aceptada — implementada en el módulo** | Decisión técnica interna de Cuentas por Pagar verificable en el código y las migraciones del módulo. |
| **Propuesta — pendiente de contrato bilateral** | Propuesta preliminar cuyo formato, rutas o reglas definitivas dependen de acuerdo con otro módulo del ERP (`Compras`, `Almacén`, `Control de Activos`, `Motor Contable`). |

## Plantilla de ADR

Cada registro sigue esta estructura:

- **Estado**: uno de los estados definidos en la leyenda.
- **Fecha**: fecha de registro del documento (`AAAA-MM-DD`).
- **Contexto**: problema técnico o restricción que origina la decisión.
- **Decisión**: enfoque concreto adoptado y sus reglas esenciales.
- **Consecuencias**: impactos positivos y negativos asumidos.
- **Alternativas consideradas**: opciones descartadas y motivo técnico.
- **Ubicación en el código**: archivos, clases, funciones o restricciones reales donde se materializa.
- **Referencias**: documentos internos o relacionados.

## Índice de decisiones

| Código | Título | Estado | Fecha |
|---|---|---|---|
| [ADR-001](ADR-001-monolito-modular-django.md) | Monolito modular en Django por módulo | Confirmada por el equipo | 2026-12-01 |
| [ADR-002](ADR-002-integridad-restricciones-postgresql.md) | Integridad delegada en restricciones PostgreSQL | Aceptada — implementada en el módulo | 2026-12-01 |
| [ADR-003](ADR-003-separacion-estado-vencimiento-pago.md) | Separación de estado, vencimiento y pago | Aceptada — implementada en el módulo | 2026-12-01 |
| [ADR-004](ADR-004-anulacion-logica-sin-eliminacion.md) | Anulación lógica sin eliminación física | Aceptada — implementada en el módulo | 2026-12-01 |
| [ADR-005](ADR-005-unicidad-parcial-comprobante-vigente.md) | Unicidad parcial de comprobante vigente | Aceptada — implementada en el módulo | 2026-12-02 |
| [ADR-006](ADR-006-idempotencia-alta-token-huella.md) | Idempotencia de alta con token y huella | Aceptada — implementada en el módulo | 2026-12-02 |
| [ADR-007](ADR-007-importes-decimales-como-texto.md) | Importes decimales serializados como texto | Aceptada — implementada en el módulo | 2026-12-02 |
| [ADR-008](ADR-008-capa-servicios-transaccional.md) | Capa de servicios transaccional | Aceptada — implementada en el módulo | 2026-12-02 |
| [ADR-009](ADR-009-puertos-adaptadores-integracion.md) | Puertos y adaptadores para integración externa | Aceptada — implementada en el módulo (contratos externos pendientes de acuerdo) | 2026-12-04 |
| [ADR-010](ADR-010-bloqueo-consultivo-orden-compra.md) | Bloqueo consultivo por orden de compra | Aceptada — implementada en el módulo (reglas definitivas sujetas a contrato) | 2026-12-04 |
| [ADR-011](ADR-011-recepcion-idempotente-eventos-compras.md) | Recepción idempotente de eventos de Compras | Propuesta — pendiente de contrato bilateral | 2026-12-04 |
| [ADR-012](ADR-012-frontend-spa-enrutamiento-fragmento.md) | Frontend SPA con enrutamiento por fragmento | Aceptada — implementada en el módulo | 2026-12-04 |

## Diagramas relacionados

- [Modelo entidad-relación](../diagramas/modelo-datos.md)
- [Diagrama de contexto C4](../diagramas/c4-contexto.md)
- [Diagrama de contenedores C4](../diagramas/c4-contenedores.md)
- [Diagrama de componentes del backend](../diagramas/c4-componentes-backend.md)
- [Diagramas de secuencia](../diagramas/secuencias.md)
- [Límites y responsabilidades del módulo](../limites-modulo.md)
