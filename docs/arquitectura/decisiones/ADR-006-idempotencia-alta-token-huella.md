# ADR-006: Idempotencia de alta con token y huella

- **Estado:** Aceptada — implementada en el módulo
- **Fecha:** 2026-12-02

## Contexto

Los reintentos de red o envíos repetidos del formulario (`CA-03`, `RE_OblAltaIdem`, `P-04`) no deben duplicar obligaciones cuando repiten la misma solicitud, pero sí deben rechazarse con conflicto (`409`) si se reutiliza una clave de idempotencia con datos distintos.

Adicionalmente, una obligación registrada puede editarse (`PATCH`) o anularse posteriormente. Si un reintento tardío comparara el payload original contra el estado *actualizado* en `f1t_obligacion`, la comparación fallaría falsamente.

## Decisión

Implementar idempotencia en dos componentes complementarios —token de solicitud y huella inmutable del alta original—:

1. **Token de solicitud:** el alta acepta `obl_sol_cod` en el cuerpo o en la cabecera `Idempotency-Key` (si se envían ambos, `ObligacionCreateSerializer` exige coincidencia exacta). La columna `obl_sol_cod` tiene unicidad en PostgreSQL.
2. **Huella canónica (`normalizadores.construir_huella_alta`):** normaliza los datos de negocio del alta (`proveedor`, `tipo_comprobante`, `obl_doc_ser`, `obl_doc_num`, `obl_fec_emi`, `obl_fec_ven`, `moneda`, `obl_imp` a dos decimales, `obl_con` y `referencias_compra` ordenadas y deduplicadas), omitiendo metadatos variables como `obl_cod` o `obl_reg_act`.
3. **Persistencia de huella (`HuellaAltaObligacion`):** se almacena la huella original en `f1t_huella_alta_obligacion` (`0003_huella_alta_obligacion`) dentro de la misma transacción que crea la obligación y sus referencias. Para registros anteriores a la migración o sin huella previa, `modificar_obligacion` materializa `_huella_persistida` antes de aplicar cambios.
4. **Resolución de reenvío (`services._resolver_reenvio`):** ante un token ya existente, si la huella coincide devuelve la representación vigente de la obligación con HTTP `200`; si difiere, lanza `ConflictoIdempotencia` (`409 CONFLICTO_IDEMPOTENCIA`). Si ocurre una carrera concurrente capturada como `IntegrityError`, la transacción revertida se recupera consultando en una nueva transacción el registro ganador por `obl_sol_cod`.

## Consecuencias

### Positivas

- Garantiza reintentos seguros (`200 OK`) incluso después de modificar campos editables o anular la obligación.
- Trata de forma equivalente los formatos `referencia_compra_oc` y `referencias_compra` en la comparación.
- Resiste solicitudes concurrentes simultáneas con el mismo token.

### Negativas

- Requiere una tabla auxiliar `f1t_huella_alta_obligacion` (`JSONField` / `jsonb` en PostgreSQL) y un `OneToOneField` adicional al crear cada obligación.

## Alternativas consideradas

- **Comparar el reenvío contra los campos actuales de `f1t_obligacion`:** descartada porque un `PATCH` legítimo posterior rompería la verificación de reintentos idempotentes.
- **Almacenar el cuerpo JSON crudo sin normalizar:** descartada porque diferencias irrelevantes (espacios en serie, formato de `referencia_compra_oc` frente a lista o espacios en concepto) producirían falsos conflictos `409`.

## Ubicación en el código

- `backend/cuentas_por_pagar/models.py` (`HuellaAltaObligacion`)
- `backend/cuentas_por_pagar/migrations/0003_huella_alta_obligacion.py`
- `backend/cuentas_por_pagar/normalizadores.py` (`construir_huella_alta`, `normalizar_referencias`)
- `backend/cuentas_por_pagar/serializers.py` (`ObligacionCreateSerializer`)
- `backend/cuentas_por_pagar/services.py` (`registrar_obligacion`, `_resolver_reenvio`, `_huella_persistida`, `modificar_obligacion`)
- `backend/cuentas_por_pagar/exceptions.py` (`ConflictoIdempotencia`)
- `backend/cuentas_por_pagar/views.py` (`ObligacionViewSet.create`)

## Referencias

- [Criterios de aceptación HU-01](../../desarrollo/producto.md)
- [Patrones de diseño](../../patrones/PATRONES_DISENO.md)
- [Documentación del backend](../../desarrollo/backend.md)
