# Patrones de diseño aplicados en el módulo

Este directorio documenta la aplicación concreta de los patrones de diseño aprobados para el módulo de Cuentas por Pagar (`HU-01`) sobre el código fuente real de `backend/cuentas_por_pagar/`.

- **Base conceptual y decisiones de Arquitectura:** [PATRONES_DISENO.md](../PATRONES_DISENO.md) (`T-05`, `#6`).
- **Resumen consolidado de seguimiento:** [docs/desarrollo/patrones.md](../../desarrollo/patrones.md).

## Índice de patrones aplicados (Backend CRUD)

| Código | Patrón | Ubicación real | Documento de detalle |
|---|---|---|---|
| `P-01` | Capa de servicios transaccional | `backend/cuentas_por_pagar/services.py` | `P-01-capa-servicios.md` |
| `P-02` | Serializers como DTO y validadores | `backend/cuentas_por_pagar/serializers.py` | `P-02-serializers-dto.md` |
| `P-03` | QuerySet personalizado | `backend/cuentas_por_pagar/models.py` (`ObligacionQuerySet`) | `P-03-queryset-personalizado.md` |
| `P-04` | Receptor idempotente de altas | `services.py`, `normalizadores.py`, `HuellaAltaObligacion` | `P-04-receptor-idempotente.md` |
| `P-05` | ViewSet con acción explícita de anulación | `backend/cuentas_por_pagar/views.py`, `urls.py` | `P-05-viewset-accion-explicita.md` |

Este índice se ampliará conforme se incorporen y verifiquen los patrones de frontend, integración externa y documentos transversales.
