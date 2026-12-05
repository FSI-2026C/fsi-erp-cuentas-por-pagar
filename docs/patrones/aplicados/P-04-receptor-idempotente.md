# P-04 — Receptor idempotente de altas

**Estado:** Implementada en el módulo (`HU-01`).  
**Reglas asociadas:** `RE_OblAltaIdem`, `RE_DocSerCan`, `RE_DocNumCan`.

## 1. Problema que resuelve

Ante reintentos de red o dobles envíos desde el cliente durante el alta de una obligación (`POST /api/obligaciones/`), el sistema no debe duplicar comprobantes ni fallar de forma ambigua. Además, si la obligación ya creada fue editada o anulada después del alta, un reintento tardío con la solicitud original debe seguir reconociéndose como equivalente, mientras que reutilizar el mismo token con datos distintos debe rechazarse con conflicto (`409 CONFLICTO_IDEMPOTENCIA`).

## 2. Solución aplicada

El módulo implementa el patrón *Idempotent Receiver* combinando:

- **Clave única de solicitud:** `obl_sol_cod` en `Obligacion` (`unique=True`), enviada en el cuerpo o en la cabecera `Idempotency-Key` (si se envían ambas, `ObligacionCreateSerializer.validate` exige que coincidan).
- **Normalización canónica:** `backend/cuentas_por_pagar/normalizadores.py` transforma series, números, identidades y listas de referencias a una forma estable antes de construir la huella JSON.
- **Huella inmutable del alta original:** `HuellaAltaObligacion` (`f1t_huella_alta_obligacion`) guarda en PostgreSQL la representación JSON normalizada de la solicitud original vinculada `1:1` con `Obligacion`.
- **Resolución transaccional y ante concurrencia:** `services.registrar_obligacion` verifica `por_token()` bajo `_bloquear_altas(Obligacion)` y captura `IntegrityError` si dos hilos compiten con el mismo token.

## 3. Ubicación exacta en el código

| Componente | Archivo | Responsabilidad |
|---|---|---|
| `normalizar_serie(serie)` / `normalizar_numero(numero)` | `backend/cuentas_por_pagar/normalizadores.py` | Normaliza mayúsculas y espacios simples en serie, y recorta espacios externos en número. |
| `normalizar_referencias(referencias)` | `backend/cuentas_por_pagar/normalizadores.py` | Deduplica `(ref_tip, ref_ext)` recortando espacios y conservando orden determinista. |
| `construir_huella_alta(datos)` | `backend/cuentas_por_pagar/normalizadores.py` | Construye el diccionario JSON canónico con decimales a dos decimales, fechas ISO y referencias ordenadas. |
| `HuellaAltaObligacion` | `backend/cuentas_por_pagar/models.py` | Modelo `OneToOneField` que conserva la huella del alta aun tras modificaciones posteriores. |
| `registrar_obligacion` / `_resolver_reenvio` / `_huella_persistida` | `backend/cuentas_por_pagar/services.py` | Compara la huella entrante contra la original (`201` creada / `200` reenvío / `409 ConflictoIdempotencia`). |
| `ObligacionCreateSerializer.validate` | `backend/cuentas_por_pagar/serializers.py` | Concilia `obl_sol_cod` del cuerpo con `Idempotency-Key`. |

## 4. Extracto de implementación real

```python
def construir_huella_alta(datos: dict) -> dict:
    """Construye una huella JSON a partir de datos validados o persistidos."""
    referencias = datos.get("referencias_compra")
    if referencias is None:
        orden_compra = datos.get("referencia_compra_oc", "").strip()
        referencias = [{"ref_tip": "OC", "ref_ext": orden_compra}] if orden_compra else []
    return {
        "proveedor": getattr(datos["proveedor"], "pk", datos["proveedor"]),
        "tipo_comprobante": getattr(datos["tipo_comprobante"], "pk", datos["tipo_comprobante"]),
        "obl_doc_ser": normalizar_serie(datos.get("obl_doc_ser", "")),
        "obl_doc_num": normalizar_numero(datos["obl_doc_num"]),
        "obl_fec_emi": str(datos["obl_fec_emi"]),
        "obl_fec_ven": str(datos["obl_fec_ven"]),
        "moneda": getattr(datos["moneda"], "pk", datos["moneda"]),
        "obl_imp": format(Decimal(str(datos["obl_imp"])), ".2f"),
        "obl_con": datos.get("obl_con", "").strip(),
        "referencias_compra": sorted(
            normalizar_referencias(referencias),
            key=lambda referencia: (referencia["ref_tip"], referencia["ref_ext"]),
        ),
    }
```

## 5. Pruebas que lo verifican

- `backend/cuentas_por_pagar/tests/test_servicios_obligaciones.py`: verifica conservación de la huella tras editar, compatibilidad con obligaciones legacy sin huella previa y altas concurrentes con el mismo token.
- `backend/cuentas_por_pagar/tests/test_api_obligaciones.py`: comprueba `obl_sol_cod` en cuerpo y cabecera `Idempotency-Key`, respuestas `201` / `200` / `409 CONFLICTO_IDEMPOTENCIA`.
- `backend/cuentas_por_pagar/tests/test_patrones.py`: verifica el determinismo de `normalizadores.py` y `construir_huella_alta` ante variaciones de formato y orden de referencias.

## 6. Límites y cuándo no usarlo

- La clave de idempotencia no reemplaza la clave documental (`RE_OblKDoc`): un mismo comprobante enviado con un token distinto sigue rechazándose con `409 COMPROBANTE_DUPLICADO` mientras la obligación previa esté `REGISTRADA`.
- Los códigos internos autogenerados (`obl_cod`) y el actor (`obl_reg_act`) son metadatos de ejecución y quedan fuera de `construir_huella_alta` para no invalidar reenvíos legítimos.
