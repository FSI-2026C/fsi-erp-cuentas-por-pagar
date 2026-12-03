# P-05 — ViewSet con acción explícita de anulación

**Estado:** Implementada en el módulo (`HU-01`).  
**Reglas asociadas:** `RE_OblKDoc`, `RE_OblAnuCoh`.

## 1. Problema que resuelve

En Cuentas por Pagar anular una obligación no equivale a borrar una fila de la base de datos: el registro debe conservarse con estado `ANULADA`, motivo, actor e instante de anulación para trazabilidad y auditoría. Exponer el verbo HTTP `DELETE` sobre el recurso sugeriría eliminación física y no exigiría los datos obligatorios de la anulación.

## 2. Solución aplicada

`ObligacionViewSet` en `backend/cuentas_por_pagar/views.py` compone explícitamente los mixins de creación, listado, consulta y actualización (`CreateModelMixin`, `ListModelMixin`, `RetrieveModelMixin`, `UpdateModelMixin` sobre `GenericViewSet`) omitiendo `DestroyModelMixin`, por lo que `DELETE /api/obligaciones/{obl_cod}/` responde `405 METODO_NO_PERMITIDO`. En su lugar expone la acción explícita `@action(detail=True, methods=["post"])` `anular`, que valida con `AnularObligacionSerializer`, delega en `services.anular_obligacion` y devuelve la representación completa mediante `_respuesta_obligacion()`. El mismo criterio de no eliminación física se aplica en `ProveedorViewSet`.

## 3. Ubicación exacta en el código

| Elemento | Archivo | Responsabilidad |
|---|---|---|
| `ObligacionViewSet` | `backend/cuentas_por_pagar/views.py` | Coordina CRUD sin `DestroyModelMixin`, selecciona serializer por acción (`get_serializer_class`), filtra con `ObligacionQuerySet.filtrar` y expone `anular`. |
| `ObligacionViewSet.anular` | `backend/cuentas_por_pagar/views.py` | Acción `POST /api/obligaciones/{obl_cod}/anular/` que ejecuta `services.anular_obligacion`. |
| `ObligacionViewSet._respuesta_obligacion` | `backend/cuentas_por_pagar/views.py` | Reconsulta con `con_saldo()` y serializa la respuesta con `ObligacionReadSerializer`. |
| `ProveedorViewSet` | `backend/cuentas_por_pagar/views.py` | Expone alta, listado, consulta y edición sin `DestroyModelMixin`. |
| `ObligacionPagination` | `backend/cuentas_por_pagar/pagination.py` | Configura `page_size = 10` y `page_size_query_param = "page_size"`. |
| `router` / `urlpatterns` | `backend/cuentas_por_pagar/urls.py` | Registra `obligaciones` y `proveedores` con `SimpleRouter`, catálogos, salud y `RutaApiNoEncontrada`. |

## 4. Extracto de implementación real

```python
class ObligacionViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin, viewsets.GenericViewSet,
):
    queryset = Obligacion.objects.con_saldo().select_related(
        "proveedor", "tipo_comprobante", "moneda",
    ).prefetch_related(Prefetch("referencias_compra", queryset=RefCompra.objects.order_by("pk")))
    serializer_class = ObligacionReadSerializer
    lookup_field = "obl_cod"
    pagination_class = ObligacionPagination

    @action(detail=True, methods=["post"])
    def anular(self, request, obl_cod=None):
        entrada = self.get_serializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        obligacion = services.anular_obligacion(obl_cod=obl_cod, **entrada.validated_data)
        return self._respuesta_obligacion(obligacion.pk)
```

## 5. Pruebas que lo verifican

- `backend/cuentas_por_pagar/tests/test_api_obligaciones.py`: verifica `405 METODO_NO_PERMITIDO` ante `DELETE` en obligaciones y proveedores, ausencia de `delete` en el esquema OpenAPI y funcionamiento completo de `POST .../anular/`.
- `backend/cuentas_por_pagar/tests/test_patrones.py`: comprueba que ambos `ViewSet` excluyen `DestroyModelMixin` y que `anular` conserva el registro en PostgreSQL.

## 6. Límites y cuándo no usarlo

- Las vistas deben permanecer delgadas: la consulta compuesta vive en `ObligacionQuerySet` (`P-03`), la validación de entrada en `serializers.py` (`P-02`) y la lógica transaccional en `services.py` (`P-01`).
- En `create` y `anular`, el actor se recibe actualmente en el payload con el valor por defecto `ACTOR_PREDETERMINADO = "operador.cxp"` de forma provisional mientras no se incorpore autenticación del ERP.
