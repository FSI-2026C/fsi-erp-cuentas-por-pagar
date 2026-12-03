# Patrones de Diseño — Aplicación y Verificación (T-05)

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Brigitte Noelia Mengoa Valeriano (`NoeliaMengoa`) — Patrones de Diseño  
**Tarea asociada:** [T-05 (#6)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/6)

## 1. Responsabilidad y alcance

Evaluar, contrastar y verificar la aplicación real de los patrones de diseño aceptados por Arquitectura en el código fuente del módulo (`backend/` y `frontend/`), evitando abstracciones artificiales o duplicación de lógica y manteniendo documentada su ubicación y finalidad concreta.

## 2. Implementación actual

| Código | Patrón | Ubicación real | Propósito verificado |
|---|---|---|---|
| `P-01` | Capa de servicios | `backend/cuentas_por_pagar/services.py` | Agrupa operaciones transaccionales (`registrar_obligacion`, `modificar_obligacion`, `anular_obligacion`, gestión de proveedores) en `transaction.atomic()`. |
| `P-02` | Serializer como DTO y validador | `backend/cuentas_por_pagar/serializers.py` | Separa lectura (`ObligacionReadSerializer`) de escritura (`ObligacionCreateSerializer`, `ObligacionUpdateSerializer`) compartiendo la base `ObligacionEscrituraSerializer` y protegiendo campos económicos (`RE_OblInmut`). |
| `P-03` | QuerySet personalizado | `backend/cuentas_por_pagar/models.py` (`ObligacionQuerySet`) | Centraliza `vigentes()`, `anuladas()`, `vencidas()`, `por_token()`, `con_saldo()` y `filtrar()` sin crear una capa de repositorio redundante sobre Django ORM. |
| `P-04` | Receptor idempotente | `services.py` + `HuellaAltaObligacion` + `normalizadores.py` | Garantiza `201` en primera creación, `200` en reenvío idéntico y `409 CONFLICTO_IDEMPOTENCIA` si cambia la carga útil aun después de editar la obligación. |
| `P-05` | ViewSet con acción explícita | `backend/cuentas_por_pagar/views.py` + `urls.py` | `ObligacionViewSet` expone CRUD sin `DestroyModelMixin` (`DELETE` responde `405`) y acción `POST /api/obligaciones/{obl_cod}/anular/`. |
| `P-06` | Cliente API tipado | `frontend/src/api/` + `frontend/src/types/` | Centraliza `fetch`, manejo de `ApiError` e interfaces con montos declarados como `string`. |
| `P-07` | Hooks y componentes de presentación | `frontend/src/hooks/` + `src/components/` + `src/pages/` | Desacopla estado/consumo HTTP (`useObligaciones`, `useCatalogos`, `useProveedores`) de la presentación tabular y formularios. |
| `P-08` | Strategy en medios de pago | Pospuesto (incremento de pagos) | Documentado en `PATRONES_DISENO.md`; no se implementa prematuramente en HU-01. |
| Puerto–Adaptador | Anti-corrupción externa | `backend/cuentas_por_pagar/integraciones/` | Aísla DTOs externos, puertos `Protocol`, traductores y adaptadores sustituibles (`SIMULADO` / `HTTP`) para Compras, Activos y Contabilidad. |

