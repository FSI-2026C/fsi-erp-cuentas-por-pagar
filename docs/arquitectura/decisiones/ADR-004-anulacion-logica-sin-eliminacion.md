# ADR-004: Anulación lógica sin eliminación física

- **Estado:** Aceptada — implementada en el módulo
- **Fecha:** 2026-12-01

## Contexto

Los comprobantes de deuda con proveedores constituyen documentos de trazabilidad financiera y auditoría (`CA-07` en `T-02`). Borrar filas de `f1t_obligacion` destruiría el rastro de documentos anulados, rompería referencias hacia `f1t_ref_compra` y `f1t_pago`, e impediría investigar correcciones operativas.

## Decisión

Prohibir la eliminación física de obligaciones y modelar la baja únicamente como **anulación lógica irreversible**:

1. La transición permitida es exclusivamente `REGISTRADA -> ANULADA` mediante el cambio explícito de `obl_est`. No se contempla reactivación de obligaciones anuladas.
2. Toda anulación debe registrar obligatoriamente motivo (`obl_anu_mot`), instante (`obl_anu_ins`) y actor (`obl_anu_act`), garantizados conjuntamente en PostgreSQL por `ck_obligacion_anulacion_coherente`.
3. Las tablas hijas (`Pago`, `RefCompra`) protegen la obligación padre con `on_delete=models.PROTECT`. En la exposición REST prevista (`P-05`), no se habilita el método `DELETE`.

## Consecuencias

### Positivas

- Conserva el historial íntegro de obligaciones anuladas con trazabilidad de quién, cuándo y por qué se anuló.
- Protege la integridad referencial frente a pagos o referencias de compra vinculadas.

### Negativas

- Obliga a distinguir explícitamente las consultas de registros vigentes (`ObligacionQuerySet.vigentes()`) de las consultas históricas.
- Exige diseñar la unicidad documental para permitir el reingreso de un comprobante previamente anulado (`ADR-005`).

## Alternativas consideradas

- **Eliminación física (`DELETE`) con copia en tabla histórica separada:** descartada por complejidad de mantenimiento de dos esquemas paralelos y pérdida de integridad directa con `f1t_ref_compra`.
- **Indicador booleano simple `anulada` sin campos de auditoría:** descartada porque no satisface la exigencia funcional de registrar motivo, actor e instante verificables.

## Ubicación en el código

- `backend/cuentas_por_pagar/models.py` (`Obligacion.obl_est`, `obl_anu_mot`, `obl_anu_ins`, `obl_anu_act`, `ck_obligacion_estado_valido`, `ck_obligacion_anulacion_coherente`)
- `backend/cuentas_por_pagar/migrations/0002_estado_anulacion_concepto.py`

## Referencias

- [Criterios de aceptación HU-01](../../desarrollo/producto.md)
- [Patrones de diseño](../../patrones/PATRONES_DISENO.md)
- [ADR-003: Separación de estado, vencimiento y pago](ADR-003-separacion-estado-vencimiento-pago.md)
