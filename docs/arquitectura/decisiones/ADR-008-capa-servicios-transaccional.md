# ADR-008: Capa de servicios transaccional

- **Estado:** Aceptada — implementada en el módulo
- **Fecha:** 2026-12-02

## Contexto

Las operaciones de escritura del CRUD (`registrar_obligacion`, `modificar_obligacion`, `anular_obligacion`, `registrar_proveedor`, `actualizar_proveedor`) combinan generación correlativa de códigos (`OBL-AAAA-NNNN`, `PRV-NNNN`), bloqueo de filas concurrentes, validación de reglas de negocio (`RE_OblInmut`, `RE_TipDocAct`, `RE_OblKDoc`), sincronización de referencias y persistencia de huella idempotente.

Colocar esta lógica en `views.py` o en señales de Django acoplaría las reglas al ciclo HTTP o ocultaría efectos secundarios fuera de límites transaccionales visibles (`P-01` en `PATRONES_DISENO.md`).

## Decisión

Concentrar todas las operaciones de escritura en **`backend/cuentas_por_pagar/services.py`** bajo límites explícitos de transacción y mantener `views.py` como coordinador HTTP delgado:

1. **Atomicidad:** cada caso de uso de escritura se ejecuta dentro de `transaction.atomic()`.
2. **Serialización de códigos correlativos:** `_bloquear_altas(modelo)` adquiere `pg_advisory_xact_lock(hashtext(%s), hashtext(%s))` sobre `("cuentas_por_pagar", db_table)` antes de calcular `_siguiente_codigo(...)`, evitando colisiones incluso cuando la tabla está vacía.
3. **Bloqueo pesimista en edición y anulación:** `_bloquear_obligacion` y `actualizar_proveedor` usan `select_for_update()`, y el alta bloquea referencias maestras con `select_for_update(no_key=True)`.
4. **Separación de responsabilidades:** `serializers.py` valida tipos, normaliza entradas y delega reglas compuestas y escritura a `services.py`; `exceptions.py` (`manejador_excepciones` y `traducir_integridad`) transforma errores de negocio (`ErrorNegocio`, `400`/`409`) e `IntegrityError` al formato uniforme `{codigo, mensaje, errores}`.

## Consecuencias

### Positivas

- Las operaciones compuestas (`Obligacion` + `RefCompra` + `HuellaAltaObligacion`) confirman o revierten en bloque.
- Las reglas transaccionales se prueban directamente desde `pytest` sobre `services.py` sin necesidad de simular peticiones HTTP, y también pueden reutilizarse desde comandos de gestión (`cargar_catalogos`).
- Las vistas quedan reducidas a validar parámetros/cuerpo, invocar el servicio y serializar la respuesta.

### Negativas

- Los desarrolladores deben evitar llamadas directas a `Model.objects.create()` o `.save()` en código de negocio fuera de `services.py`.
- El uso de `pg_advisory_xact_lock` requiere ejecutar la suite de pruebas sobre PostgreSQL real.

## Alternativas consideradas

- **Lógica de negocio en `ModelViewSet` y métodos `create`/`update` del serializer:** descartada por mezclar coordinación HTTP con bloqueos transaccionales y dificultad de reutilización desde comandos CLI.
- **Señales de Django (`pre_save`, `post_save`):** descartadas porque fragmentan el flujo de control y dificultan el razonamiento sobre el alcance de las transacciones.

## Ubicación en el código

- `backend/cuentas_por_pagar/services.py`
- `backend/cuentas_por_pagar/views.py` (`ObligacionViewSet`, `ProveedorViewSet`)
- `backend/cuentas_por_pagar/exceptions.py` (`ErrorNegocio`, `traducir_integridad`, `manejador_excepciones`)
- `backend/cuentas_por_pagar/management/commands/cargar_catalogos.py`
- `backend/config/settings.py` (`REST_FRAMEWORK["EXCEPTION_HANDLER"]`)

## Referencias

- [Guía de implementación](../GUIA_IMPLEMENTACION.md)
- [Patrones de diseño](../../patrones/PATRONES_DISENO.md)
- [Documentación del backend](../../desarrollo/backend.md)
