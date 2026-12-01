# ADR-003: Separación de estado, vencimiento y pago

- **Estado:** Aceptada — implementada en el módulo
- **Fecha:** 2026-12-01

## Contexto

Durante la definición funcional (`T-02`) y el análisis de patrones (`T-05`) se detectó el riesgo de mezclar en un único campo de estado tres conceptos de distinta naturaleza: el ciclo de vida documental (`REGISTRADA` / `ANULADA`), la vigencia temporal frente a la fecha de vencimiento (`VIGENTE` / `VENCIDA`) y el progreso financiero de cancelación (`PENDIENTE` / `PARCIAL` / `PAGADA`).

Unificarlos en una sola columna impediría distinguir una obligación vencida con pago parcial o obligaría a actualizar registros almacenados cada medianoche y con cada pago o reverso.

## Decisión

Separar explícitamente los tres conceptos en el modelo de datos y en la capa de consultas:

1. **Estado persistido (`Obligacion.obl_est`):** almacena únicamente `EstadoObligacion.REGISTRADA` o `EstadoObligacion.ANULADA`.
2. **Condición de vencimiento (`Obligacion.condicion_vencimiento`):** se calcula dinámicamente comparando `obl_fec_ven` contra `timezone.localdate()` (zona horaria `America/Lima`); devuelve `VIGENTE` o `VENCIDA` cuando `obl_est == REGISTRADA`, y `NO_APLICA` cuando está `ANULADA`.
3. **Saldo y estado de pago (`Obligacion.saldo_calculado`, `estado_pago`, `ObligacionQuerySet.con_saldo()`):** se derivan en tiempo de consulta sumando `pagos__pag_imp` donde `pagos__reverso__isnull=True`. En obligaciones anuladas, `saldo_calculado` retorna `Decimal("0.00")` y `estado_pago` retorna `NO_APLICA`.

## Consecuencias

### Positivas

- Elimina estados inconsistentes o desactualizados (`RE_OblEstDer`, `RE_RevEfect`) sin requerir procesos nocturnos para marcar vencimientos.
- Mantiene el esquema y las consultas preparadas para el incremento posterior de pagos y reversos sin modificar columnas de `f1t_obligacion`.

### Negativas

- Los listados y filtros por `estado_pago` requieren agregación SQL (`Coalesce(Sum(...))`) sobre `f1t_pago` y `f1t_reverso_pago` mediante `ObligacionQuerySet.con_saldo()`.

## Alternativas consideradas

- **Campo único de estado combinado (`PENDIENTE`, `VENCIDA`, `PAGADA`, `ANULADA`):** descartada porque un mismo registro puede estar simultáneamente vencido y parcialmente pagado, y porque exigiría tareas programadas para transicionar a `VENCIDA`.
- **Columna `saldo` materializada en `f1t_obligacion`:** descartada en este incremento para evitar duplicación de datos derivados antes de implementar el flujo transaccional completo de pagos.

## Ubicación en el código

- `backend/cuentas_por_pagar/models.py` (`EstadoObligacion`, `ObligacionQuerySet.vigentes`, `anuladas`, `vencidas`, `con_saldo`, `Obligacion.condicion_vencimiento`, `calcular_total_pagado`, `saldo_calculado`, `estado_pago`)
- `backend/cuentas_por_pagar/migrations/0002_estado_anulacion_concepto.py`
- `backend/config/settings.py` (`TIME_ZONE = "America/Lima"`)

## Referencias

- [Criterios de aceptación HU-01](../../desarrollo/producto.md)
- [Patrones de diseño](../../patrones/PATRONES_DISENO.md)
- [Diccionario de datos](../../diccionario/README.md)
