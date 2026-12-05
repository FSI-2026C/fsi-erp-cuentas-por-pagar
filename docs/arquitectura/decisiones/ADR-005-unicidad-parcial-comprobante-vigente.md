# ADR-005: Unicidad parcial de comprobante vigente

- **Estado:** Aceptada — implementada en el módulo
- **Fecha:** 2026-12-02

## Contexto

La regla `RE_OblKDoc` (`CA-02`) impide registrar dos obligaciones vigentes para el mismo comprobante `(proveedor, tipo_comprobante, obl_doc_ser, obl_doc_num)`. Al mismo tiempo, `RE_OblInmut` (`CA-06`) prohíbe modificar proveedor, moneda o importe tras el registro; por tanto, corregir un error económico exige anular lógicamente la obligación incorrecta (`ADR-004`) y volver a registrar el mismo comprobante.

La restricción inicial `uq_obligacion_comprobante` de `0001_initial` aplicaba unicidad absoluta sobre toda la tabla, bloqueando el reingreso tras una anulación. Además, variantes de espacios o minúsculas en la serie (`" f001 "` vs `"F001"`) podrían evadir la comparación si no se normalizan canónicamente (`RE_DocSerCan`).

## Decisión

1. Sustituir la restricción absoluta por el **índice único parcial** `uq_obligacion_comprobante_vigente` en `Obligacion.Meta.constraints` (`0002_estado_anulacion_concepto`), acotado mediante `condition=Q(obl_est=EstadoObligacion.REGISTRADA)` sobre `(proveedor, tipo_comprobante, obl_doc_ser, obl_doc_num)`.
2. Normalizar de forma canónica serie y número antes de comparar o guardar mediante `normalizadores.normalizar_serie` (mayúsculas y espacios internos simples) y `normalizadores.normalizar_numero` (recorte de espacios extremos conservando ceros iniciales y guiones).

## Consecuencias

### Positivas

- Permite anular una obligación con datos económicos erróneos y reingresar el mismo comprobante manteniendo íntegro el registro anulado en `f1t_obligacion`.
- Garantiza en PostgreSQL la unicidad entre registros activos incluso bajo solicitudes concurrentes.

### Negativas

- La sintaxis de índice único parcial (`CREATE UNIQUE INDEX ... WHERE ...`) depende de PostgreSQL, en coherencia con el stack confirmado (`ADR-002`).

## Alternativas consideradas

- **Incluir `obl_est` dentro de una restricción `UNIQUE` convencional:** descartada porque impediría tener más de un registro `ANULADA` para el mismo comprobante ante dos correcciones sucesivas.
- **Validar la unicidad únicamente mediante consulta previa en Python:** descartada por vulnerabilidad a condiciones de carrera entre dos transacciones simultáneas.

## Ubicación en el código

- `backend/cuentas_por_pagar/models.py` (`uq_obligacion_comprobante_vigente`)
- `backend/cuentas_por_pagar/migrations/0002_estado_anulacion_concepto.py`
- `backend/cuentas_por_pagar/normalizadores.py` (`normalizar_serie`, `normalizar_numero`)

## Referencias

- [Criterios de aceptación HU-01](../../desarrollo/producto.md)
- [Diccionario de datos](../../diccionario/README.md)
- [ADR-002: Integridad delegada en restricciones PostgreSQL](ADR-002-integridad-restricciones-postgresql.md)
- [ADR-004: Anulación lógica sin eliminación física](ADR-004-anulacion-logica-sin-eliminacion.md)
