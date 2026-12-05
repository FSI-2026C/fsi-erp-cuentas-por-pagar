# Diagramas de secuencia — Cuentas por Pagar

Recorrido detallado de los flujos críticos implementados en `backend/cuentas_por_pagar/` y verificados frente a PostgreSQL.

## 1. Alta idempotente de obligación (`POST /api/obligaciones/`)

Cubre la validación de entrada, la verificación de token y huella idempotente (`ADR-006`), la unicidad de comprobante vigente (`ADR-005`), la comprobación transaccional contra órdenes de compra (`ADR-010`) y la persistencia atómica.

```mermaid
sequenceDiagram
    actor U as Usuario / Frontend
    participant V as ObligacionViewSet.create
    participant S as ObligacionCreateSerializer
    participant SV as services.registrar_obligacion
    participant INT as servicios_integracion
    participant DB as PostgreSQL

    U->>V: POST /api/obligaciones/ (JSON + Idempotency-Key)
    V->>S: is_valid(raise_exception=True)
    S->>S: Verifica obl_sol_cod == Idempotency-Key y normaliza serie/numero
    alt Payload o reglas basicas invalidas
        S-->>U: 400 ERROR_VALIDACION
    else Entrada valida
        V->>SV: registrar_obligacion(datos, actor)
        SV->>SV: construir_huella_alta(datos)
        SV->>DB: BEGIN transaction.atomic() + pg_advisory_xact_lock(obligacion)
        SV->>DB: SELECT FOR UPDATE por_token(obl_sol_cod)
        alt Token ya registrado
            SV->>DB: Lee HuellaAltaObligacion (o reconstruye si es previa)
            alt Huella coincide
                SV-->>V: (obligacion, creada=False)
                V-->>U: 200 OK (ObligacionReadSerializer)
            else Huella distinta
                SV-->>U: 409 CONFLICTO_IDEMPOTENCIA
            end
        else Token nuevo
            SV->>DB: SELECT FOR UPDATE NO KEY (proveedor, tipo_comprobante, moneda)
            SV->>SV: validar_alta_obligacion + _verificar_comprobante_unico
            alt Comprobante vigente duplicado
                SV-->>U: 409 COMPROBANTE_DUPLICADO
            else Comprobante disponible
                loop Cada OC ordenada en referencias_compra
                    SV->>INT: validar_facturacion_contra_oc(oc_cod)
                    INT->>DB: pg_advisory_xact_lock(cxp:oc:oc_cod)
                    INT->>DB: Consulta RegistroEventoIntegracion o PuertoCompras
                    alt OC anulada, discrepancia o saldo excedido
                        INT-->>U: 409 (ORDEN_COMPRA_ANULADA | MONEDA_OC_NO_COINCIDE | PROVEEDOR_OC_NO_COINCIDE | SALDO_OC_EXCEDIDO)
                    else Fallo de transporte o configuracion HTTP
                        INT-->>U: 502 INTEGRACION_NO_DISPONIBLE
                    end
                end
                SV->>DB: Genera OBL-AAAA-NNNN e INSERT Obligacion + RefCompra + HuellaAltaObligacion
                DB-->>SV: COMMIT
                SV-->>V: (obligacion, creada=True)
                V-->>U: 201 Created (ObligacionReadSerializer)
            end
        end
    end
```

## Referencias

- [Vistas del módulo](../../../backend/cuentas_por_pagar/views.py)
- [Servicios transaccionales](../../../backend/cuentas_por_pagar/services.py)
- [Servicios de integración](../../../backend/cuentas_por_pagar/integraciones/servicios_integracion.py)
- [ADR-006: Idempotencia de alta](../decisiones/ADR-006-idempotencia-alta-token-huella.md)
