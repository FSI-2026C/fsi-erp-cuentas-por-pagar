# ADR-007: Importes decimales serializados como texto

- **Estado:** Aceptada — implementada en el módulo
- **Fecha:** 2026-12-02

## Contexto

Los importes de obligaciones y pagos alcanzan hasta `NUMERIC(14, 2)` (`0.01` hasta `999 999 999 999.99` según `RE_OblImpPos` y el diccionario de datos). El estándar JSON no distingue enteros de decimales exactos y los analizadores de JavaScript convierten los números JSON en punto flotante binario IEEE-754 (`number`), introduciendo imprecisiones de redondeo en sumas, restas o valores de gran magnitud.

## Decisión

Representar los valores monetarios con **precisión decimal exacta de extremo a extremo** evitando el tipo flotante en almacenamiento, lógica y transporte JSON:

1. **Base de datos y modelos:** `Obligacion.obl_imp` y `Pago.pag_imp` se declaran como `models.DecimalField(max_digits=14, decimal_places=2)` (`NUMERIC(14, 2)` en PostgreSQL).
2. **Cálculo en backend:** todas las validaciones y cálculos de saldo (`calcular_total_pagado`, `saldo_calculado`, `ObligacionQuerySet.con_saldo`) operan exclusivamente con `decimal.Decimal`.
3. **Serialización REST:** `ObligacionReadSerializer`, `ObligacionCreateSerializer` y `ObligacionUpdateSerializer` configuran explícitamente `coerce_to_string=True` en `obl_imp`, `total_pagado` y `saldo`, exponiendo siempre cadenas con dos decimales (por ejemplo `"1000.00"` o `"0.00"`).
4. **Contrato cliente:** según [ARQUITECTURA.md](../ARQUITECTURA.md) y [GUIA_IMPLEMENTACION.md](../GUIA_IMPLEMENTACION.md), el cliente frontend declara los montos como `string` en TypeScript y evita aritmética en punto flotante.

## Consecuencias

### Positivas

- Preserva exactitud decimal desde PostgreSQL hasta el cliente HTTP sin pérdida por representación binaria.
- Mantiene coherencia con la configuración de DRF y con el contrato OpenAPI (`backend/openapi.yaml`).

### Negativas

- Cualquier consumidor de la API que necesite operar o formatear importes en el navegador debe tratarlos como texto decimal o utilidades decimales explícitas en lugar de números nativos de JavaScript.

## Alternativas consideradas

- **Serializar importes como `number` JSON (`coerce_to_string=False`):** descartada por pérdida de precisión IEEE-754 en el cliente.
- **Transportar importes como enteros en céntimos:** descartada para evitar conversiones de escala repetidas en serializers, consultas SQL y pruebas de contrato.

## Ubicación en el código

- `backend/cuentas_por_pagar/models.py` (`Obligacion.obl_imp`, `Pago.pag_imp`, `ObligacionQuerySet.con_saldo`)
- `backend/cuentas_por_pagar/serializers.py` (`ObligacionReadSerializer`, `ObligacionCreateSerializer`, `ObligacionUpdateSerializer`)
- `backend/openapi.yaml`

## Referencias

- [Arquitectura del módulo](../ARQUITECTURA.md)
- [Guía de implementación](../GUIA_IMPLEMENTACION.md)
- [Diccionario de datos](../../diccionario/README.md)
