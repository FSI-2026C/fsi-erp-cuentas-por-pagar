# ADR-011: Recepción idempotente de eventos de Compras

- **Estado:** Propuesta — pendiente de contrato bilateral *(implementación preliminar sustituible en el módulo)*
- **Fecha:** 2026-12-04

## Contexto

En el escenario `HTTP` de integración con Compras, la validación de órdenes durante el alta o modificación de obligaciones no debe quedar bloqueada por latencia o indisponibilidad puntual del servicio remoto de Compras. Asimismo, un mecanismo basado en eventos está expuesto a reintentos de entrega y llegadas fuera de orden entre eventos `compra.registrada` y `compra.anulada`.

## Decisión

Implementar una proyección local idempotente de eventos referenciales de Compras mediante `RegistroEventoIntegracion` (`f1t_evento_integracion`, migración `0004_integracion_compras`) y el endpoint preliminar `POST /api/integracion/compras/eventos/`:

1. **Validación y traducción (`traductores.traducir_evento_compra`):** acepta `compra.registrada` (exige `proveedor_doc_tip`, `proveedor_doc_num`, `moneda` `PEN`/`USD` e `importe_autorizado` acorde a `PATRON_IMPORTE_AUTORIZADO`) y `compra.anulada` (permite nulos en esos cuatro campos). Exige que `empresa` coincida con `settings.ERP_CODIGO_EMPRESA`.
2. **Idempotencia por `evento_id`:** `procesar_evento_compra` adquiere `_bloquear_orden(evento.oc_cod)` y ejecuta `RegistroEventoIntegracion.objects.get_or_create(evento_id=...)`. El primer procesamiento devuelve HTTP `201` (`procesado_previamente=false`); un reintento válido devuelve HTTP `200` (`procesado_previamente=true`) conservando el registro original.
3. **Resolución ante entregas sin versión:** `_consultar_orden_sincronizada` ordena por prioridad `estado_orden="ANULADA"` antes que `APROBADA` (y luego por `-pk`), indexado por `ix_evento_compra_empresa_oc` (`("empresa", "oc_cod", "-id")`), de modo que una anulación prevalece si un evento de registro previo llega tarde.
4. **Preservación histórica:** recibir `compra.anulada` actualiza el estado referencial local de la OC para futuras validaciones, sin alterar ni anular automáticamente obligaciones ya registradas.

## Consecuencias

### Positivas

- Desacopla las transacciones de escritura de HU-01 frente a llamadas HTTP síncronas en tiempo real hacia Compras.
- Absorbe reintentos duplicados de mensajería o pull sin duplicar estado.
- Conserva un registro auditable (`usuario`, `procesado_por`, `procesado_en`) respaldado en PostgreSQL por `ck_evento_compra_estado_datos`.

### Negativas

- Tanto la ruta `evento-compra`, los nombres de campo del JSON, la ausencia de autenticación específica de emisor y el supuesto de que una OC anulada no se reactiva sin nueva versión son preliminares y deberán ajustarse al firmar el contrato bilateral con Compras.

## Alternativas consideradas

- **Consultar síncronamente a Compras en cada `POST /api/obligaciones/`:** descartada en modo `HTTP` por acoplar disponibilidad y tiempos de transacción de CxP al sistema remoto.
- **Mantener una tabla mutable con una sola fila por `oc_cod` sin historial de `evento_id`:** descartada porque impediría responder idempotentemente sobre `evento_id` repetidos.

## Ubicación en el código

- `backend/cuentas_por_pagar/models.py` (`RegistroEventoIntegracion`)
- `backend/cuentas_por_pagar/migrations/0004_integracion_compras.py`
- `backend/cuentas_por_pagar/views.py` (`EventoCompraAPIView`)
- `backend/cuentas_por_pagar/urls.py` (`evento-compra`)
- `backend/cuentas_por_pagar/serializers.py` (`EventoCompraEntradaSerializer`, `CompraRegistradaSerializer`, `CompraAnuladaSerializer`, `ResultadoEventoCompraSerializer`)
- `backend/cuentas_por_pagar/integraciones/servicios_integracion.py` (`procesar_evento_compra`, `_consultar_orden_sincronizada`)

## Referencias

- [Arquitectura de integración externa](../../desarrollo/arquitectura.md)
- [Arquitectura del módulo](../ARQUITECTURA.md)
- [ADR-009: Puertos y adaptadores para integración externa](ADR-009-puertos-adaptadores-integracion.md)
- [ADR-010: Bloqueo consultivo por orden de compra](ADR-010-bloqueo-consultivo-orden-compra.md)
