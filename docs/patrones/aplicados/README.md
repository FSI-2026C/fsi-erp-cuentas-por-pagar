# Patrones de diseño aplicados en el módulo

Este directorio documenta la aplicación concreta, verificación y criterios de mantenimiento de los patrones de diseño del módulo de Cuentas por Pagar (`HU-01`) sobre el código fuente real de `backend/` y `frontend/`.

- **Base conceptual y revisión de Arquitectura:** [PATRONES_DISENO.md](../PATRONES_DISENO.md) (`T-05`, `#6`).
- **Resumen consolidado de seguimiento:** [docs/desarrollo/patrones.md](../../desarrollo/patrones.md).
- **Nota técnica de integración externa:** [docs/desarrollo/arquitectura.md](../../desarrollo/arquitectura.md) (`T-18`, `#19`).

## 1. Catálogo de patrones documentados

| Código | Patrón | Capa / Ámbito | Estado | Documento |
|---|---|---|---|---|
| `P-01` | Capa de servicios transaccional | Backend (`services.py`) | Implementada en el módulo | [P-01-capa-servicios.md](P-01-capa-servicios.md) |
| `P-02` | Serializers como DTO y validadores | Backend (`serializers.py`) | Implementada en el módulo | [P-02-serializers-dto.md](P-02-serializers-dto.md) |
| `P-03` | QuerySet personalizado de obligaciones | Backend (`models.py`) | Implementada en el módulo | [P-03-queryset-personalizado.md](P-03-queryset-personalizado.md) |
| `P-04` | Receptor idempotente de altas | Backend (`services.py`, `normalizadores.py`, `models.py`) | Implementada en el módulo | [P-04-receptor-idempotente.md](P-04-receptor-idempotente.md) |
| `P-05` | ViewSet con acción explícita de anulación | Backend (`views.py`, `urls.py`, `pagination.py`) | Implementada en el módulo | [P-05-viewset-accion-explicita.md](P-05-viewset-accion-explicita.md) |
| `P-06` | Cliente API tipado del frontend | Frontend (`src/api/`, `src/types/`) | Implementada en el módulo | [P-06-cliente-api-tipado.md](P-06-cliente-api-tipado.md) |
| `P-07` | Hooks y componentes de presentación | Frontend (`src/hooks/`, `src/components/`, `src/pages/`) | Implementada en el módulo | [P-07-hooks-componentes.md](P-07-hooks-componentes.md) |
| `P-08` | Strategy para validación de medios de pago | Backend (incremento de pagos) | Pospuesta (propuesta no implementada en `HU-01`) | [P-08-strategy-pagos-propuesta.md](P-08-strategy-pagos-propuesta.md) |
| — | Puerto–Adaptador–Traductor | Backend (`integraciones/`) | Implementada con contratos preliminares (pendiente de acuerdo bilateral) | [puerto-adaptador.md](puerto-adaptador.md) |

## 2. Documentos transversales y verificación

| Documento | Contenido | Enlace |
|---|---|---|
| Diagramas de arquitectura de patrones | Diagrama de clases del backend CRUD y frontera Puerto–Adaptador–Traductor | [diagramas.md](diagramas.md) |
| Antipatrones evitados | Alternativas descartadas y su reemplazo real en el código | [antipatrones-evitados.md](antipatrones-evitados.md) |
| Lista de verificación de revisión | Criterios de revisión de código (PRs) por capa | [lista-verificacion-revision.md](lista-verificacion-revision.md) |
| Matriz de trazabilidad | Relación patrón → reglas → código fuente → pruebas automatizadas | [matriz-trazabilidad.md](matriz-trazabilidad.md) |
| Guía de extensión para incrementos futuros | Cómo extender `P-01`, `P-04`, `P-08` y `Puerto–Adaptador` en pagos, reversos y conciliación sin alterar `HU-01` | [guia-extension-incrementos.md](guia-extension-incrementos.md) |

## 3. Suites de verificación asociadas

- Backend (`P-01`..`P-05`, Puerto–Adaptador y Traductor anti-corrupción): [backend/cuentas_por_pagar/tests/test_patrones.py](../../../backend/cuentas_por_pagar/tests/test_patrones.py)
- Frontend (`P-07` ciclo de `useConsulta`): [frontend/src/__tests__/useConsulta.test.tsx](../../../frontend/src/__tests__/useConsulta.test.tsx)
