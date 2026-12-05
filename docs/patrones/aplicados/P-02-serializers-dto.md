# P-02 — Serializers como DTO y validadores

**Estado:** Implementada en el módulo (`HU-01`).  
**Reglas asociadas:** `RE_DocSerCan`, `RE_DocNumCan`, `RE_OblImpPos`, `RE_TipDocAct`, `RE_OblInmut`.

## 1. Problema que resuelve

La estructura que recibe la API al crear o modificar una obligación no coincide con la representación enriquecida que debe devolver en consultas: la salida incluye objetos anidados de proveedor, tipo de comprobante y moneda, campos derivados (`condicion_vencimiento`, `estado_pago`, `total_pagado`, `saldo`) y auditoría no editable. Usar un único `ModelSerializer` mezclaría campos de solo lectura con la entrada y dificultaría mantener contratos claros en OpenAPI.

## 2. Solución aplicada

En `backend/cuentas_por_pagar/serializers.py` se separa explícitamente la lectura de la escritura:

- **DTO de lectura:** `ObligacionReadSerializer` expone únicamente campos de solo lectura (`read_only_fields = fields`), serializa los montos exactos como texto (`coerce_to_string=True`) e incluye detalles anidados y `RefCompraSerializer`.
- **DTO de escritura:** `ObligacionEscrituraSerializer` agrupa la normalización documental común (`validate_obl_doc_ser`, `validate_obl_doc_num`) y la captura de referencias (`referencias_compra` y `referencia_compra_oc`). De él heredan `ObligacionCreateSerializer` (alta con token de idempotencia e importe positivo `min_value=Decimal("0.01")`) y `ObligacionUpdateSerializer` (campos opcionales en `PATCH` y protección de `RE_OblInmut`).

## 3. Ubicación exacta en el código

| Clase | Archivo | Rol en el contrato |
|---|---|---|
| `ObligacionReadSerializer` | `backend/cuentas_por_pagar/serializers.py` | DTO de salida con `proveedor_detalle`, `tipo_comprobante_detalle`, `moneda_detalle`, estados derivados, `saldo`, `total_pagado` y referencias. |
| `ObligacionEscrituraSerializer` | `backend/cuentas_por_pagar/serializers.py` | Clase base con campos editables compartidos y normalización canónica de serie y número. |
| `ObligacionCreateSerializer` | `backend/cuentas_por_pagar/serializers.py` | DTO de alta (`POST`); concilia `obl_sol_cod` con la cabecera `Idempotency-Key` y delega a `services.validar_alta_obligacion`. |
| `ObligacionUpdateSerializer` | `backend/cuentas_por_pagar/serializers.py` | DTO de actualización (`PUT`/`PATCH`); delega a `services.validar_modificacion_obligacion` y `services.modificar_obligacion`. |
| `AnularObligacionSerializer` | `backend/cuentas_por_pagar/serializers.py` | DTO para `POST /anular/` (`motivo` entre 10 y 500 caracteres y `actor`). |
| `FiltrosObligacionSerializer`, `FiltrosProveedorSerializer`, `FiltrosCatalogoSerializer` | `backend/cuentas_por_pagar/serializers.py` | Validadores tipados de parámetros de consulta (`query_params`) y rangos de fechas. |
| `ProveedorSerializer` | `backend/cuentas_por_pagar/serializers.py` | DTO de lectura/escritura del maestro `Proveedor`; delega validación y persistencia en `services`. |
| `TipoComprobanteSerializer`, `MonedaSerializer`, `MedioPagoSerializer`, `BancoSerializer` | `backend/cuentas_por_pagar/serializers.py` | Serializers de solo consulta de tablas referenciales. |
| `ErrorRespuestaSerializer`, `SaludSerializer` | `backend/cuentas_por_pagar/serializers.py` | Esquemas del formato uniforme de errores (`codigo`, `mensaje`, `errores`) y del endpoint de salud. |

## 4. Extracto de implementación real

```python
class ObligacionEscrituraSerializer(serializers.Serializer):
    tipo_comprobante = serializers.PrimaryKeyRelatedField(queryset=TipoComprobante.objects.all())
    obl_doc_ser = serializers.CharField(max_length=64, required=False, allow_blank=True)
    obl_doc_num = serializers.CharField(max_length=64)
    obl_fec_emi = serializers.DateField()
    obl_fec_ven = serializers.DateField()
    obl_con = serializers.CharField(max_length=500, required=False, allow_blank=True)
    referencias_compra = RefCompraSerializer(
        many=True, required=False,
        help_text="Lista completa de referencias. Tiene prioridad si se envían ambos formatos.",
    )
    referencia_compra_oc = serializers.CharField(
        max_length=128, required=False, allow_blank=True,
        help_text="Forma abreviada para una sola OC. Vacía equivale a una lista vacía.",
    )

    def validate_obl_doc_ser(self, valor):
        serie = normalizar_serie(valor)
        if len(serie) > 64:
            raise serializers.ValidationError("La serie normalizada admite hasta 64 caracteres.")
        return serie

    def validate_obl_doc_num(self, valor):
        return normalizar_numero(valor)
```

## 5. Pruebas que lo verifican

- `backend/cuentas_por_pagar/tests/test_api_obligaciones.py`: comprueba la estructura completa de salida, validación de importes, fechas, serie requerida, `RE_OblInmut` y filtros inválidos.
- `backend/cuentas_por_pagar/tests/test_patrones.py`: verifica la separación estricta de campos entre `ObligacionReadSerializer`, `ObligacionCreateSerializer` y `ObligacionUpdateSerializer`, la normalización de entrada y el rechazo de modificaciones económicas.

## 6. Límites y cuándo no usarlo

- Los serializers no deben adquirir bloqueos ni ejecutar operaciones compuestas de persistencia directamente; cuando una validación requiere concurrencia o múltiples tablas (`_verificar_comprobante_unico`, `_bloquear_altas`), se delega en `services.py` (`P-01`).
- En `ObligacionCreateSerializer.validate`, si el token `obl_sol_cod` ya existe en base de datos se omite `validar_alta_obligacion` para permitir que `services.registrar_obligacion` resuelva el reenvío idempotente aun si el proveedor o catálogo pasaron a inactivos después del alta original.
