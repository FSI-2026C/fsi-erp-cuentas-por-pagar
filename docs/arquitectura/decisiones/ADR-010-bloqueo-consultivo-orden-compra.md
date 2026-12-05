# ADR-010: Bloqueo consultivo por orden de compra

- **Estado:** Aceptada — implementada en el módulo *(la obligatoriedad de OC y la autoridad definitiva sobre facturación parcial son Propuesta — pendiente de contrato bilateral)*
- **Fecha:** 2026-12-04

## Contexto

Cuando `registrar_obligacion` o `modificar_obligacion` vinculan referencias `ref_tip="OC"` a una orden de compra conocida, debe comprobarse que la orden no esté anulada, coincidan proveedor y moneda, y el importe de la obligación no exceda el saldo disponible (`importe_autorizado - sum(obligaciones REGISTRADA vinculadas)`).

Sin serialización por orden de compra, dos solicitudes concurrentes de S/ 600.00 contra una OC de S/ 1 000.00 superarían ambas la lectura del acumulado inicial (`0.00`), comprometiendo S/ 1 200.00. Además, una misma obligación puede referenciar múltiples OC, lo que introduce riesgo de interbloqueo (*deadlock*) si cada transacción adquiere bloqueos en distinto orden.

## Decisión

Serializar la validación y la sincronización de cada orden de compra en PostgreSQL mediante **bloqueos consultivos transaccionales ordenados**:

1. `services._validar_referencias_oc` ordena lexicográficamente los códigos `oc_cod` (`sorted(...)`) antes de invocar `validar_facturacion_contra_oc` por cada orden referenciada.
2. `servicios_integracion._bloquear_orden(oc_cod)` ejecuta `SELECT pg_advisory_xact_lock(hashtext(%s))` con la clave `f"cxp:oc:{oc_cod}"`, compartida también por `procesar_evento_compra` y liberada automáticamente al cerrar la transacción.
3. Bajo el bloqueo, `validar_facturacion_contra_oc` consulta primero `_consultar_orden_sincronizada(oc_cod)` y luego el puerto `PuertoCompras.consultar_orden(oc_cod)`. Las OC desconocidas continúan como referencia informativa; las conocidas validan estado (`409 ORDEN_COMPRA_ANULADA`), moneda (`409 MONEDA_OC_NO_COINCIDE`), identidad del proveedor (`409 PROVEEDOR_OC_NO_COINCIDE`) y saldo exacto con `Decimal` (`409 SALDO_OC_EXCEDIDO` con `errores.saldo_disponible`), excluyendo la obligación en edición y las obligaciones `ANULADA`.

## Consecuencias

### Positivas

- Evita sobrefacturación por condiciones de carrera incluso cuando aún no existe ninguna fila previa en `f1t_ref_compra` para esa OC.
- El ordenamiento estable de `oc_cod` previene interbloqueos en obligaciones con múltiples referencias `OC`.
- No bloquea operaciones sobre órdenes de compra distintas ni mantiene bloqueos tras finalizar la transacción.

### Negativas

- Depende de `pg_advisory_xact_lock` de PostgreSQL (`connection.vendor == "postgresql"`).
- Asume que en modo `HTTP` la consulta de orden se resuelve contra eventos ya persistidos localmente (`ComprasHttpAdapter.consultar_orden` retorna `None`), evitando llamadas de red bloqueantes dentro de la transacción de escritura.

## Alternativas consideradas

- **Bloquear filas existentes de `f1t_ref_compra` con `select_for_update()`:** descartada porque no protege el caso inicial en que dos facturas concurrentes intentan vincularse por primera vez a una OC sin filas previas en `f1t_ref_compra`.
- **Reintentar transacciones serializables (`SERIALIZABLE`) tras fallo de serialización:** descartada porque requiere bucles de reintento completos en toda la capa de servicios y no serializa de forma homogénea con la ingesta de eventos.

## Ubicación en el código

- `backend/cuentas_por_pagar/integraciones/servicios_integracion.py` (`_bloquear_orden`, `_consultar_orden_sincronizada`, `validar_facturacion_contra_oc`)
- `backend/cuentas_por_pagar/services.py` (`_validar_referencias_oc`, `registrar_obligacion`, `modificar_obligacion`)
- `backend/cuentas_por_pagar/exceptions.py` (`EstadoInvalidoError`, `ConflictoNegocio`)

## Referencias

- [Arquitectura de integración externa](../../desarrollo/arquitectura.md)
- [ADR-008: Capa de servicios transaccional](ADR-008-capa-servicios-transaccional.md)
- [ADR-009: Puertos y adaptadores para integración externa](ADR-009-puertos-adaptadores-integracion.md)
