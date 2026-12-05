# Guía de extensión de patrones para incrementos futuros

Esta guía define cómo incorporar los incrementos posteriores del módulo (registro de pagos, reversos, conciliación bancaria y activación de contratos bilaterales con otros módulos del ERP) preservando intacta la base implementada en `HU-01`.

## 1. Principio general: extender sin romper HU-01

Los flujos actuales de obligaciones (`/api/obligaciones/`, `/api/proveedores/`, `/api/catalogos/`) y sus invariantes (`RE_OblKDoc`, `RE_OblInmut`, `RE_OblAltaIdem`, anulación lógica) quedan cerrados para el primer incremento. Todo crecimiento posterior debe añadir módulos o estrategias nuevas en lugar de introducir ramas condicionales dentro de los flujos de obligaciones ya estabilizados.

## 2. Extensión de `P-01` (Capa de servicios) en pagos y reversos

Los modelos `Pago` (`f1t_pago`) y `ReversoPago` (`f1t_reverso_pago`) ya existen en `backend/cuentas_por_pagar/models.py` junto con `ObligacionQuerySet.con_saldo()`. Para implementar pagos y reversos sin sobrecargar `services.py`:

1. Crear `backend/cuentas_por_pagar/services_pagos.py` siguiendo exactamente las convenciones de `P-01` (`transaction.atomic()`, argumentos por nombre `*`, errores de `exceptions.py`).
2. Para aplicar `RE_PagConcur` y `RE_PagSaldo`, adquirir `Obligacion.objects.select_for_update().get(pk=obl_cod)` al inicio de la transacción, verificar `obl_est == EstadoObligacion.REGISTRADA`, recalcular `obligacion.saldo_calculado` y validar que `pag_imp <= saldo`.
3. Para reversos (`RE_RevUnico`, `RE_RevEfect`), bloquear el `Pago` con `select_for_update()` y crear el registro `ReversoPago` (`OneToOneField` sobre `Pago`) dentro de `transaction.atomic()`.
4. `ObligacionQuerySet.con_saldo()`, `Obligacion.calcular_total_pagado()` y `Obligacion.estado_pago` ya excluyen los pagos que tienen `reverso` asociado, por lo que los endpoints de obligaciones reflejarán el saldo actualizado sin modificar `views.py` ni `models.py`.

## 3. Extensión de `P-04` (Receptor idempotente) a pagos y reversos

`models.py` ya define claves únicas de solicitud para ambos incrementos:

- `Pago.pag_sol_cod` (`unique=True`, regla `RE_PagIdem`).
- `ReversoPago.rev_sol_cod` (`unique=True`, regla `RE_RevIdem`).

Para conservar la misma semántica de `registrar_obligacion`:

- Aceptar el token en el cuerpo o en la cabecera `Idempotency-Key` desde los nuevos serializers de entrada (`P-02`).
- Consultar la existencia previa por `pag_sol_cod` o `rev_sol_cod` bajo el bloqueo transaccional de la obligación/pago; si la carga útil coincide devolver `200`, y si difiere lanzar `ConflictoIdempotencia` (`409`).
- Reutilizar `traducir_integridad()` en `exceptions.py` registrando los nombres de restricciones únicas nuevas si se añaden huellas dedicadas.

## 4. Activación de `P-08` (Strategy) para medios de pago y conciliación

En el incremento de pagos debe activarse el diseño descrito en [P-08-strategy-pagos-propuesta.md](P-08-strategy-pagos-propuesta.md):

1. Implementar `VALIDADORES_MEDIO` en `services_pagos.py` con las estrategias iniciales `EFECTIVO` y `TRANSFERENCIA` (`RE_PagMed`, `RE_BanCond`, `RE_RefBanc`).
2. Si en conciliación bancaria o pagos futuros se agregan medios adicionales (por ejemplo, cheque, abono masivo o compensación), se añade la fila correspondiente en `MedioPago` y una nueva entrada en `VALIDADORES_MEDIO` sin alterar las estrategias existentes.
3. En el frontend (`P-06` y `P-07`), el formulario de pagos consumirá `/api/catalogos/medios-pago/` y `/api/catalogos/bancos/` ya expuestos en `views.py`, reutilizando `useConsulta` para la carga y `http<T>` para mantener todos los importes como `string`.

## 5. Activación de contratos bilaterales en `Puerto–Adaptador`

Cuando se firmen los acuerdos bilaterales con Compras, Control de Activos y Motor Contable ([docs/desarrollo/arquitectura.md](../../desarrollo/arquitectura.md#4-consideraciones-para-la-integración)):

| Módulo externo | Dónde extender sin romper `HU-01` | Regla de aislamiento |
|---|---|---|
| **Compras** | Sustituir los métodos de `ComprasHttpAdapter` en `integraciones/adaptadores/compras_http.py`, los esquemas en `integraciones/contratos.py` y el mapeo en `integraciones/traductores.py`. | `services.py` sigue llamando solo a `servicios_integracion.validar_facturacion_contra_oc`. |
| **Control de Activos** | Añadir `integraciones/adaptadores/control_activos_http.py` implementando `PuertoControlActivos` y registrar su fábrica en `integraciones/configuracion.py`. | Usar `transaction.on_commit(...)` al emitir eventos desde `services.py` tras confirmar el alta, edición o anulación. |
| **Motor Contable** | Añadir `integraciones/adaptadores/contabilidad_http.py` implementando `PuertoContabilidad` y ajustar `proyectar_para_motor_contable` en `traductores.py`. | Mantener la imputación contable y generación de asientos exclusivamente en el módulo propietario. |

## 6. Criterio de cierre para cualquier extensión

Antes de dar por cerrado un incremento futuro se debe verificar:

1. No se modifican las reglas contractuales ni las pruebas existentes de `HU-01` (`test_modelos.py`, `test_servicios_obligaciones.py`, `test_api_obligaciones.py`, `test_qa_matriz_aceptacion.py`, `test_patrones.py`).
2. Cada nueva regla o patrón añadido queda registrado en [matriz-trazabilidad.md](matriz-trazabilidad.md) y validado con las comprobaciones de [lista-verificacion-revision.md](lista-verificacion-revision.md).
