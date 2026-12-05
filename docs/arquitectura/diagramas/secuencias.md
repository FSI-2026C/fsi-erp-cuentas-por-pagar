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

## 2. Anulación lógica de obligación (`POST /api/obligaciones/{obl_cod}/anular/`)

La eliminación física mediante `DELETE` está deshabilitada (`405 METODO_NO_PERMITIDO`). La anulación cambia el estado a `ANULADA`, exige motivo de 10 a 500 caracteres y bloquea concurrentemente la fila en PostgreSQL (`ADR-004`).

```mermaid
sequenceDiagram
    actor U as Usuario / Frontend
    participant V as ObligacionViewSet.anular
    participant S as AnularObligacionSerializer
    participant SV as services.anular_obligacion
    participant DB as PostgreSQL

    U->>V: POST /api/obligaciones/{obl_cod}/anular/ (motivo, actor)
    V->>S: is_valid(raise_exception=True)
    alt Motivo ausente o menor a 10 caracteres
        S-->>U: 400 ERROR_VALIDACION
    else Datos validos
        V->>SV: anular_obligacion(obl_cod, motivo, actor)
        SV->>DB: BEGIN transaction.atomic() + SELECT FOR UPDATE (obl_cod)
        alt Obligacion no existe
            DB-->>SV: DoesNotExist
            SV-->>U: 404 NO_ENCONTRADO
        else Obligacion encontrada
            SV->>SV: Verifica obl_est != ANULADA y calcular_total_pagado() == 0
            alt Ya anulada o con pagos vigentes sin reverso
                SV-->>U: 409 ESTADO_INVALIDO
            else Anulacion permitida
                SV->>DB: UPDATE obl_est=ANULADA, obl_anu_mot, obl_anu_ins, obl_anu_act
                DB-->>SV: COMMIT (valida ck_obligacion_anulacion_coherente)
                SV-->>V: obligacion
                V-->>U: 200 OK (saldo 0.00, estado_pago y condicion_vencimiento NO_APLICA)
            end
        end
    end
```

## 3. Recepción idempotente de eventos de Compras (`POST /api/integracion/compras/eventos/`)

Flujo preliminar interno (`Propuesta — pendiente de contrato bilateral`, `ADR-011`) que recibe `compra.registrada` o `compra.anulada` desde Compras y persiste su estado referencial en `f1t_evento_integracion`.

```mermaid
sequenceDiagram
    actor C as Emisor Compras (preliminar)
    participant V as EventoCompraAPIView.post
    participant TR as traducir_evento_compra
    participant IS as procesar_evento_compra
    participant DB as PostgreSQL

    C->>V: POST /api/integracion/compras/eventos/ (JSON)
    V->>IS: procesar_evento_compra(payload)
    IS->>TR: traducir_evento_compra(payload)
    alt Tipo de evento o campos invalidos
        TR-->>C: 400 ERROR_VALIDACION
    else DTO valido
        IS->>IS: Verifica empresa == ERP_CODIGO_EMPRESA
        alt Empresa no corresponde
            IS-->>C: 400 ERROR_VALIDACION (empresa)
        else Empresa valida
            IS->>DB: BEGIN transaction.atomic() + pg_advisory_xact_lock(cxp:oc:oc_cod)
            IS->>DB: RegistroEventoIntegracion.objects.get_or_create(evento_id)
            alt Evento nuevo
                DB-->>IS: creado=True + COMMIT
                IS-->>V: evento_id y procesado_previamente=false
                V-->>C: 201 Created
            else Evento ya procesado previamente
                DB-->>IS: creado=False + COMMIT
                IS-->>V: evento_id y procesado_previamente=true
                V-->>C: 200 OK
            end
        end
    end
```

## Referencias

- [Vistas del módulo](../../../backend/cuentas_por_pagar/views.py)
- [Servicios transaccionales](../../../backend/cuentas_por_pagar/services.py)
- [Servicios de integración](../../../backend/cuentas_por_pagar/integraciones/servicios_integracion.py)
- [ADR-004: Anulación lógica](../decisiones/ADR-004-anulacion-logica-sin-eliminacion.md)
- [ADR-006: Idempotencia de alta](../decisiones/ADR-006-idempotencia-alta-token-huella.md)
- [ADR-011: Recepción idempotente de eventos de Compras](../decisiones/ADR-011-recepcion-idempotente-eventos-compras.md)
