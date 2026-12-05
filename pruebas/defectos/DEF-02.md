# DEF-02: El servicio `registrar_obligacion` acepta importes con escala o precisión incompatible con `NUMERIC(14,2)`

- **Estado:** Cerrado
- **Severidad:** Alta
- **Prioridad:** P2
- **Caso / Criterio afectado:** `CP-03` / `CA-01`
- **Componente:** `backend/cuentas_por_pagar/services.py` (`registrar_obligacion`, `_validar_importe_alta`)
- **Reportado por:** Flor de Liz Velazque Quispe (`Deliz23`)

## Descripción

Al invocar directamente la función de dominio `registrar_obligacion` con `obl_imp = Decimal("1.234")`, el servicio no rechazaba el valor con `ValidationError` pese a que el campo `obl_imp` del modelo `Obligacion` admite como máximo `14` dígitos totales y `2` decimales (`NUMERIC(14,2)`).

## Pasos para reproducir

1. Preparar un diccionario válido `datos` con `obl_imp = Decimal("1.234")`.
2. Invocar `registrar_obligacion(datos=datos, actor="qa.cxp")`.
3. Resultado observado previo a la corrección: no se producía `ValidationError` antes de persistir, por lo que la aserción de rechazo en `CP-03` fallaba. Resultado esperado: rechazo inmediato con `ValidationError` sobre `obl_imp` sin persistir filas ni huellas de idempotencia.

## Evidencia previa a la corrección

La prueba directa sobre el servicio con `Decimal("1.234")` falló porque no se lanzó `ValidationError` al validar el alta fuera del serializer REST.

## Causa raíz

La validación de dígitos totales y escala decimal residía únicamente en `ObligacionCreateSerializer` (`DecimalField(max_digits=14, decimal_places=2)`), dejando sin validación equivalente de precisión, escala y valores no finitos (`NaN`, `Infinity`) la entrada directa a `services.registrar_obligacion`.

## Corrección y verificación

- **Corrección (`43cfb05`):** Se incorporó `_validar_importe_alta` en `backend/cuentas_por_pagar/services.py` empleando `DecimalValidator(CAMPO_IMPORTE.max_digits, CAMPO_IMPORTE.decimal_places)` y validación de importe mayor que cero antes de calcular la huella y persistir en PostgreSQL.
- **Verificación:** `test_cp03_servicio_rechaza_importe_incompatible_con_la_precision` en `backend/cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py` comprobó el rechazo con `ValidationError` en `obl_imp` para `"1.234"`, `"1000000000000.00"`, `"NaN"` e `"Infinity"` sin registrar obligaciones en PostgreSQL.
