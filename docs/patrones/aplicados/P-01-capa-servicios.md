# P-01 — Capa de servicios transaccional

**Estado:** Implementada en el módulo (`HU-01`).  
**Reglas asociadas:** `RE_OblAltaAtom`, `RE_OblKDoc`, `RE_OblInmut`, `RE_OblAnuCoh`, `RE_PrvIdent`.

## 1. Problema que resuelve

En operaciones de escritura como registrar, modificar o anular una obligación intervienen varias acciones coordinadas: normalizar datos, adquirir bloqueos de concurrencia en PostgreSQL, validar reglas cruzadas entre entidades, generar códigos correlativos sin colisiones, sincronizar referencias y persistir la huella de idempotencia. Mantener esta coordinación en las vistas HTTP o dentro de los modelos acoplaría la lógica de dominio al transporte HTTP y dificultaría su reutilización y prueba directa.

## 2. Solución aplicada

Toda la lógica de escritura y coordinación transaccional se concentra en `backend/cuentas_por_pagar/services.py` mediante funciones con nombre de negocio y argumentos por nombre (`*`). Cada operación crítica ejecuta dentro de `transaction.atomic()` y utiliza bloqueos explícitos en PostgreSQL (`pg_advisory_xact_lock` mediante `_bloquear_altas` y `select_for_update()` mediante `_bloquear_obligacion`).

## 3. Ubicación exacta en el código

| Función o constante | Archivo | Responsabilidad |
|---|---|---|
| `registrar_obligacion(*, datos, actor)` | `backend/cuentas_por_pagar/services.py` | Registra la obligación, referencias y huella original en una sola transacción atómica, resolviendo reenvíos idempotentes y colisiones de concurrencia. |
| `modificar_obligacion(*, obligacion, datos)` | `backend/cuentas_por_pagar/services.py` | Bloquea la obligación, valida inmutabilidad económica (`RE_OblInmut`), verifica pagos vigentes, actualiza campos permitidos y sincroniza referencias. |
| `anular_obligacion(*, obl_cod, motivo, actor)` | `backend/cuentas_por_pagar/services.py` | Ejecuta bajo `@transaction.atomic` el cambio lógico de estado a `ANULADA`, exigiendo ausencia de pagos vigentes y motivo entre 10 y 500 caracteres. |
| `registrar_proveedor(*, datos)` / `actualizar_proveedor(*, proveedor, datos)` | `backend/cuentas_por_pagar/services.py` | Administran el maestro local `Proveedor` garantizando unicidad de `(prv_doc_tip, prv_doc_num)` y formato de RUC/DNI. |
| `_bloquear_altas(modelo)` / `_bloquear_obligacion(obl_cod)` | `backend/cuentas_por_pagar/services.py` | Serializan la generación de códigos correlativos (`OBL-AAAA-NNNN`, `PRV-NNNN`) y bloquean la fila destino durante modificaciones o anulaciones. |
| `_siguiente_codigo(modelo, prefijo)` | `backend/cuentas_por_pagar/services.py` | Calcula el siguiente código secuencial bajo bloqueo transaccional. |
| `validar_alta_obligacion(datos)` / `validar_modificacion_obligacion(obligacion, datos)` | `backend/cuentas_por_pagar/services.py` | Validan vigencia de catálogos y proveedor, fechas, requisitos de serie, inmutabilidad económica y cambios documentales. |

## 4. Extracto de implementación real

```python
@transaction.atomic
def anular_obligacion(*, obl_cod, motivo, actor):
    obligacion = _bloquear_obligacion(obl_cod)
    if obligacion.obl_est == EstadoObligacion.ANULADA:
        raise EstadoInvalidoError("La obligación ya está anulada.")
    if obligacion.calcular_total_pagado() > 0:
        raise EstadoInvalidoError("No se puede anular una obligación con pagos vigentes.")
    motivo = motivo.strip()
    if not 10 <= len(motivo) <= 500:
        raise ValidationError({"motivo": ["El motivo debe tener entre 10 y 500 caracteres."]})
    obligacion.obl_est = EstadoObligacion.ANULADA
    obligacion.obl_anu_mot = motivo
    obligacion.obl_anu_ins = timezone.now()
    obligacion.obl_anu_act = actor
    obligacion.save(update_fields=["obl_est", "obl_anu_mot", "obl_anu_ins", "obl_anu_act"])
    return obligacion
```

Las excepciones `IntegrityError` que eventualmente alcance a emitir PostgreSQL en escrituras de `services.py` se traducen de forma uniforme mediante `traducir_integridad()` en `backend/cuentas_por_pagar/exceptions.py`.

## 5. Pruebas que lo verifican

- `backend/cuentas_por_pagar/tests/test_servicios_obligaciones.py`: verifica normalización en registro, idempotencia tras edición, inmutabilidad económica, anulación, gestión de proveedores, traducción de restricciones PostgreSQL y concurrencia con `ThreadPoolExecutor`.
- `backend/cuentas_por_pagar/tests/test_patrones.py`: verifica la atomicidad ante fallos internos en `registrar_obligacion`, `modificar_obligacion` y `anular_obligacion`.

## 6. Límites y cuándo no usarlo

- Las consultas de lectura, listado, filtros y cálculo derivado de saldos no deben encapsularse en servicios; utilizan directamente `ObligacionQuerySet` (`P-03`).
- La validación estructural de tipos, formatos JSON y campos de entrada/salida corresponde a `serializers.py` (`P-02`).
- Los servicios no construyen objetos `Response` ni dependen de códigos de estado HTTP; comunican rechazos mediante `ValidationError`, `NotFound` o subclases de `ErrorNegocio`.
