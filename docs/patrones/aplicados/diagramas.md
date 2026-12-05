# Diagramas de patrones aplicados

Este documento resume visualmente la estructura real de los patrones implementados en el módulo de Cuentas por Pagar (`HU-01`).

## 1. Capa de dominio, servicios, serializers y vistas (Backend CRUD)

Representa la interacción entre `P-01` (`services.py`), `P-02` (`serializers.py`), `P-03` (`ObligacionQuerySet`), `P-04` (`normalizadores.py` y `HuellaAltaObligacion`) y `P-05` (`ObligacionViewSet`).

```mermaid
classDiagram
    class ObligacionViewSet {
        +lookup_field = "obl_cod"
        +pagination_class = ObligacionPagination
        +get_queryset()
        +get_serializer_class()
        +create(request)
        +update(request)
        +anular(request, obl_cod)
    }

    class ObligacionReadSerializer {
        +read_only_fields = fields
        +proveedor_detalle
        +tipo_comprobante_detalle
        +moneda_detalle
        +saldo
        +total_pagado
    }

    class ObligacionEscrituraSerializer {
        +validate_obl_doc_ser(valor)
        +validate_obl_doc_num(valor)
    }

    class ObligacionCreateSerializer {
        +obl_sol_cod
        +obl_imp
        +validate(attrs)
    }

    class ObligacionUpdateSerializer {
        +validate(attrs)
        +update(instance, validated_data)
    }

    class AnularObligacionSerializer {
        +motivo
        +actor
    }

    class ServiciosModulo {
        <<module services.py>>
        +registrar_obligacion(datos, actor)
        +modificar_obligacion(obligacion, datos)
        +anular_obligacion(obl_cod, motivo, actor)
        +registrar_proveedor(datos)
        +actualizar_proveedor(proveedor, datos)
    }

    class Normalizadores {
        <<module normalizadores.py>>
        +normalizar_serie(serie)
        +normalizar_numero(numero)
        +normalizar_referencias(referencias)
        +construir_huella_alta(datos)
    }

    class ObligacionQuerySet {
        +ORDENES
        +vigentes()
        +anuladas()
        +vencidas(fecha_corte)
        +por_token(token)
        +filtrar(params)
        +con_saldo()
    }

    class Obligacion {
        +obl_cod
        +obl_sol_cod
        +obl_est
        +obl_imp
        +condicion_vencimiento
        +saldo_calculado
        +estado_pago
    }

    class HuellaAltaObligacion {
        +obligacion
        +datos
    }

    class RefCompra {
        +obligacion
        +ref_tip
        +ref_ext
    }

    ObligacionEscrituraSerializer <|-- ObligacionCreateSerializer
    ObligacionEscrituraSerializer <|-- ObligacionUpdateSerializer

    ObligacionViewSet ..> ObligacionReadSerializer : serializa salida
    ObligacionViewSet ..> ObligacionCreateSerializer : valida POST
    ObligacionViewSet ..> ObligacionUpdateSerializer : valida PUT/PATCH
    ObligacionViewSet ..> AnularObligacionSerializer : valida anular
    ObligacionViewSet --> ServiciosModulo : delega escritura
    ObligacionViewSet --> ObligacionQuerySet : consulta y filtra

    ObligacionCreateSerializer ..> Normalizadores : normaliza serie/num
    ObligacionUpdateSerializer ..> ServiciosModulo : update()
    ServiciosModulo ..> Normalizadores : construir_huella_alta
    ServiciosModulo --> Obligacion : crea y modifica
    ServiciosModulo --> HuellaAltaObligacion : persiste huella 1:1
    ServiciosModulo --> RefCompra : sincroniza referencias
    Obligacion --> ObligacionQuerySet : objects = as_manager()
    Obligacion "1" -- "0..1" HuellaAltaObligacion : huella_alta
    Obligacion "1" -- "0..*" RefCompra : referencias_compra
```

## 2. Frontera de integración externa (Puerto–Adaptador–Traductor)

Representa el aislamiento de contratos preliminares en `backend/cuentas_por_pagar/integraciones/` respecto al núcleo transaccional de `services.py`.

```mermaid
flowchart LR
    subgraph nucleo["Núcleo CxP"]
        svc["services.py\nregistrar_obligacion / modificar_obligacion"]
        view["views.py\nEventoCompraAPIView"]
        db[("PostgreSQL\nRegistroEventoIntegracion\nRefCompra\npg_advisory_xact_lock")]
    end

    subgraph integracion["Frontera integraciones/ (contratos preliminares)"]
        si["servicios_integracion.py\nvalidar_facturacion_contra_oc\nprocesar_evento_compra"]
        trad["traductores.py\ntraducir_evento_compra\nproyectar_para_control_activos\nproyectar_para_motor_contable"]
        cfg["configuracion.py\nobtener_puerto_compras()"]
        puerto[["puertos.py (Protocol)\nPuertoCompras\nPuertoControlActivos\nPuertoContabilidad"]]
        sim["adaptadores/compras_simulado.py\nComprasSimuladoAdapter"]
        http["adaptadores/compras_http.py\nComprasHttpAdapter"]
    end

    subgraph externos["Módulos externos (pendiente de acuerdo bilateral)"]
        compras["Compras (HTTP)"]
        activos["Control de Activos"]
        conta["Motor Contable"]
    end

    svc --> si
    view --> si
    si --> trad
    si --> cfg
    si --> db
    cfg --> sim
    cfg --> http
    sim -. implementa .-> puerto
    http -. implementa .-> puerto
    http -- "GET eventos / POST ack" --> compras
    trad -- "ProyeccionActivoFijoDTO" --> activos
    trad -- "ProyeccionContableDTO" --> conta
```
