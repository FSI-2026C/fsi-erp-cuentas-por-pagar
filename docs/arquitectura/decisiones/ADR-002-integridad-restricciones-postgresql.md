# ADR-002: Integridad delegada en restricciones PostgreSQL

- **Estado:** Aceptada — implementada en el módulo
- **Fecha:** 2026-12-01

## Contexto

Las obligaciones con proveedores manejan montos monetarios, fechas de vencimiento, identidad única de proveedores y reglas de estado cuya violación corrompería la contabilidad de egresos. Las validaciones en la capa de aplicación pueden ser omitidas por scripts de carga, Django Admin o condiciones de carrera concurrentes.

## Decisión

Implementar **validación en dos niveles** haciendo de PostgreSQL la última barrera de integridad mediante restricciones declaradas directamente en `Meta.constraints` de `models.py` y versionadas mediante migraciones de Django:

1. **Integridad referencial estricta:** todas las llaves foráneas (`proveedor`, `tipo_comprobante`, `moneda`, `obligacion`, `medio_pago`, `banco`) usan `on_delete=models.PROTECT`.
2. **Restricciones `CHECK` en dominio:**
   - `ck_obligacion_importe_positivo` (`obl_imp > 0`) y `ck_pago_importe_positivo` (`pag_imp > 0`).
   - `ck_obligacion_vencimiento_valido` (`obl_fec_ven >= obl_fec_emi`).
   - `ck_obligacion_estado_valido` (`obl_est IN ('REGISTRADA', 'ANULADA')`).
   - `ck_obligacion_anulacion_coherente` (exige motivo, actor e instante vacíos/nulos en `REGISTRADA` y todos informados en `ANULADA`).
3. **Restricciones `UNIQUE`:** `uq_proveedor_identidad` sobre `(prv_doc_tip, prv_doc_num)`, `uq_ref_compra_pk` sobre `(obligacion, ref_tip, ref_ext)`, `obl_sol_cod` único y la unicidad parcial de comprobante vigente.
4. `database/01_estructura.sql` se conserva exclusivamente como referencia documental generada con `manage.py sqlmigrate`, sin edición manual ni ejecución directa en reemplazo de `manage.py migrate`.

## Consecuencias

### Positivas

- Ninguna operación de aplicación, consola administrativa o escritura concurrente puede persistir datos estructuralmente inválidos.
- Existe una única fuente de verdad del esquema (`models.py` + `migrations/`), eliminando desincronizaciones entre ORM y SQL.

### Negativas

- La aplicación queda ligada a capacidades de PostgreSQL (especialmente índices únicos parciales y diagnósticos de nombre de restricción en `IntegrityError`).
- Requiere traducir nombres concretos de restricciones (`constraint_name`) a mensajes de negocio legibles en la capa de excepciones.

## Alternativas consideradas

- **Validar únicamente en serializers o formularios:** descartada porque no protege contra condiciones de carrera ni escrituras directas desde `manage.py` o `admin.py`.
- **Mantener scripts DDL y triggers SQL escritos a mano fuera de Django:** descartada por alto riesgo de divergencia frente a los modelos del ORM.

## Ubicación en el código

- `backend/cuentas_por_pagar/models.py` (`Proveedor.Meta`, `Obligacion.Meta`, `Pago.Meta`, `RefCompra.Meta`)
- `backend/cuentas_por_pagar/migrations/0001_initial.py`
- `backend/cuentas_por_pagar/migrations/0002_estado_anulacion_concepto.py`
- `database/01_estructura.sql`

## Referencias

- [Arquitectura del módulo](../ARQUITECTURA.md)
- [Guía de implementación](../GUIA_IMPLEMENTACION.md)
- [Diccionario de datos](../../diccionario/README.md)
