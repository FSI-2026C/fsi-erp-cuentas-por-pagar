# P-03 — QuerySet personalizado de obligaciones

**Estado:** Implementada en el módulo (`HU-01`).  
**Reglas asociadas:** `RE_OblEstDer`, `RE_RevEfect`, `RE_OblImpPos`, `RE_OblAltaIdem`.

## 1. Problema que resuelve

Las consultas sobre `Obligacion` se repiten en el listado de la API, la verificación de duplicidad, la recuperación por token idempotente y el cálculo del saldo pendiente a partir de los pagos no revertidos. Dispersar estos filtros y anotaciones SQL en vistas o servicios generaría duplicación, riesgo de inconsistencia en el saldo y errores al combinar filtros con relaciones uno-a-muchos (`RefCompra` y `Pago`).

## 2. Solución aplicada

`backend/cuentas_por_pagar/models.py` define `ObligacionQuerySet(models.QuerySet)` y lo asigna como manager predeterminado del modelo mediante `objects = ObligacionQuerySet.as_manager()`. Sus métodos son encadenables (`vigentes().con_saldo()`, `con_saldo().filtrar(params)`), mantienen el cálculo monetario exacto en PostgreSQL (`DecimalField(max_digits=14, decimal_places=2)`) y restringen los criterios de ordenamiento a la lista blanca `ORDENES`.

## 3. Ubicación exacta en el código

| Elemento | Archivo | Comportamiento |
|---|---|---|
| `ObligacionQuerySet.vigentes()` | `backend/cuentas_por_pagar/models.py` | Filtra `obl_est=EstadoObligacion.REGISTRADA`. |
| `ObligacionQuerySet.anuladas()` | `backend/cuentas_por_pagar/models.py` | Filtra `obl_est=EstadoObligacion.ANULADA`. |
| `ObligacionQuerySet.vencidas(fecha_corte=None)` | `backend/cuentas_por_pagar/models.py` | Compone `vigentes().filter(obl_fec_ven__lt=fecha)` usando `timezone.localdate()` por defecto. |
| `ObligacionQuerySet.por_token(token)` | `backend/cuentas_por_pagar/models.py` | Retorna la obligación coincidente con `obl_sol_cod=token`, o `None` si el token es vacío o inexistente. |
| `ObligacionQuerySet.con_saldo()` | `backend/cuentas_por_pagar/models.py` | Anota `total_pagado` (suma de `pagos__pag_imp` con `reverso__isnull=True`) y `saldo` (`0.00` si `ANULADA`; `obl_imp - total_pagado` en otro caso). |
| `ObligacionQuerySet.filtrar(params)` | `backend/cuentas_por_pagar/models.py` | Aplica búsqueda textual `q` (usando subconsulta sobre `RefCompra` para no multiplicar pagos), filtros directos, `vencimiento`, `estado_pago` y orden seguro según `ORDENES`. |
| `ObligacionQuerySet.ORDENES` | `backend/cuentas_por_pagar/models.py` | Lista blanca de campos de ordenamiento admitidos por la API. |

## 4. Extracto de implementación real

```python
class ObligacionQuerySet(models.QuerySet):
    """Consultas reutilizables y cálculo derivado de saldo para obligaciones."""

    ORDENES = (
        "-obl_reg_ins", "obl_fec_emi", "-obl_fec_emi", "obl_fec_ven",
        "-obl_fec_ven", "obl_imp", "-obl_imp",
    )

    def vigentes(self):
        return self.filter(obl_est=EstadoObligacion.REGISTRADA)

    def anuladas(self):
        return self.filter(obl_est=EstadoObligacion.ANULADA)

    def vencidas(self, fecha_corte=None):
        fecha = fecha_corte or timezone.localdate()
        return self.vigentes().filter(obl_fec_ven__lt=fecha)

    def por_token(self, token):
        if not token:
            return None
        return self.filter(obl_sol_cod=token).first()
```

En la instancia del modelo, las propiedades `condicion_vencimiento`, `calcular_total_pagado()`, `saldo_calculado` y `estado_pago` reutilizan `total_pagado` y `saldo` cuando fueron anotados por `con_saldo()`, evitando consultas repetidas al serializar listados.

## 5. Pruebas que lo verifican

- `backend/cuentas_por_pagar/tests/test_modelos.py`: valida `vigentes()`, `anuladas()`, `vencidas()`, `por_token()` y `con_saldo()` (incluyendo pagos revertidos y obligaciones anuladas).
- `backend/cuentas_por_pagar/tests/test_patrones.py`: verifica la composición encadenada de `ObligacionQuerySet`, los filtros combinados y el respaldo al orden predeterminado ante valores fuera de `ORDENES`.

## 6. Límites y cuándo no usarlo

- Este patrón reemplaza la necesidad de una capa de repositorio separada sobre el ORM; no debe duplicarse creando clases `*Repository`.
- El filtro `estado_pago` dentro de `filtrar()` espera que `total_pagado` esté anotado previamente mediante `con_saldo()`.
- Para escrituras concurrentes, el QuerySet debe combinarse con `select_for_update()` dentro de `services.py` (`P-01`).
