# Lista de verificación de patrones para revisión de código

Criterios concretos para revisar Pull Requests del módulo de Cuentas por Pagar y verificar que no se degraden los patrones aplicados.

## 1. Backend — Capa de dominio y servicios (`P-01`, `P-03`, `P-04`)

- [ ] **Transacciones explícitas:** toda operación que cree, modifique o anule registros compuestos ejecuta dentro de `transaction.atomic()` en `services.py` (no en `views.py` ni en señales `post_save`).
- [ ] **Bloqueos en orden determinista:** cuando se bloquean múltiples recursos (por ejemplo, referencias `OC`), los bloqueos se adquieren ordenados por código (`sorted(...)`) para evitar interbloqueos.
- [ ] **Sin lógica HTTP en servicios:** `services.py` no importa `Response` ni `status` de DRF; reporta rechazos con `ValidationError`, `NotFound` o subclases de `ErrorNegocio` (`exceptions.py`).
- [ ] **Consultas reutilizables en QuerySet:** filtros frecuentes y cálculos derivados de saldo se agregan a `ObligacionQuerySet` (`models.py`), sin introducir clases repositorio paralelas.
- [ ] **Precisión monetaria:** importes, saldos y acumulados usan exclusivamente `Decimal` y `DecimalField(max_digits=14, decimal_places=2)`; no usar `float`.
- [ ] **Normalización única e idempotencia:** toda normalización documental pasa por `normalizadores.py`; las altas idempotentes preservan la huella original en `HuellaAltaObligacion` y devuelven `409 CONFLICTO_IDEMPOTENCIA` si cambia la carga útil.

## 2. Backend — DTOs y API REST (`P-02`, `P-05`)

- [ ] **Separación lectura/escritura:** los endpoints mantienen DTOs de lectura de solo lectura (`ObligacionReadSerializer`) separados de los serializers de entrada (`ObligacionCreateSerializer`, `ObligacionUpdateSerializer`).
- [ ] **Inmutabilidad económica:** los campos protegidos por `RE_OblInmut` (`proveedor`, `moneda`, `obl_imp`) y las restricciones ante pagos vigentes se revalidan dentro del servicio bajo bloqueo.
- [ ] **Sin eliminación física:** ningún `ViewSet` de entidades transaccionales o maestras hereda `DestroyModelMixin`; las bajas se modelan como acciones explícitas de cambio de estado (`anular`) con auditoría.
- [ ] **Contrato OpenAPI al día:** cualquier cambio en serializers, parámetros o códigos de error actualiza `backend/openapi.yaml` mediante `manage.py spectacular --validate --fail-on-warn`.

## 3. Integración externa (`Puerto–Adaptador–Traductor`)

- [ ] **Aislamiento de frontera:** `services.py` no importa adaptadores concretos (`ComprasHttpAdapter`, `ComprasSimuladoAdapter`); interactúa únicamente a través de `servicios_integracion.py` y `obtener_puerto_compras()`.
- [ ] **DTOs inmutables:** los datos cruzados en `integraciones/contratos.py` y las proyecciones de `traductores.py` usan `@dataclass(frozen=True)` y no exponen instancias ORM hacia módulos externos.
- [ ] **Frontera preliminar explícita:** todo cambio en rutas, cabeceras o esquemas de `integraciones/` indica si corresponde a una propuesta preliminar o a un contrato bilateral confirmado.

## 4. Frontend — Cliente tipado, hooks y componentes (`P-06`, `P-07`)

- [ ] **Importes como texto:** ningún tipo en `src/types/` declara `obl_imp`, `total_pagado` o `saldo` como `number`; los cálculos y formatos usan `src/utils/formato.ts`.
- [ ] **Acceso centralizado:** las páginas y componentes no invocan `fetch` directamente ni construyen URLs fuera de `src/api/`.
- [ ] **Ciclo de consulta seguro:** las consultas de lectura reutilizan `useConsulta` (o un hook de recurso en `src/hooks/`) propagando `AbortSignal` y mostrando errores normalizados con `extraerErroresCampo`.
- [ ] **Presentación desacoplada:** los componentes en `src/components/` reciben datos y callbacks por `props` sin acoplarse a la capa de transporte.
- [ ] **Verificación estática y unitaria:** `npx tsc --noEmit` y `npm test` pasan sin errores ni supresiones de tipos (`any`).
