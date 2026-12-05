# Modelo entidad-relación de Cuentas por Pagar

Diagrama físico-lógico del esquema PostgreSQL generado a partir de `backend/cuentas_por_pagar/models.py` y las migraciones aplicadas (`0001_initial`, `0002_estado_anulacion_concepto`, `0003_huella_alta_obligacion` y `0004_integracion_compras`).

Las tablas `f1t_pago`, `f1t_reverso_pago`, `f1z_medio_pago` y `f1z_banco` permanecen en el esquema para el incremento posterior de pagos. La tabla `f1t_evento_integracion` almacena los eventos referenciales recibidos de Compras sin clave foránea física hacia `f1t_obligacion` ni `f1t_ref_compra`, manteniendo el desacoplamiento por código de orden (`oc_cod`).

## Diagrama entidad-relación

```mermaid
erDiagram
    f1m_proveedor {
        varchar prv_cod PK
        varchar prv_doc_tip UK
        varchar prv_doc_num UK
        varchar prv_nom
        varchar prv_est_reg
    }
    f1z_tipo_comprobante {
        varchar doc_tip_cod PK
        varchar doc_tip_des
        boolean doc_req_ser
        varchar doc_tip_est_reg
    }
    f1z_moneda {
        varchar mon_cod PK
        varchar mon_des
        varchar mon_est_reg
    }
    f1z_medio_pago {
        varchar med_cod PK
        varchar med_des
        varchar med_est_reg
    }
    f1z_banco {
        varchar ban_cod PK
        varchar ban_des
        varchar ban_est_reg
    }
    f1t_obligacion {
        varchar obl_cod PK
        varchar obl_sol_cod UK
        varchar prv_cod FK
        varchar doc_tip_cod FK
        varchar obl_doc_ser
        varchar obl_doc_num
        date obl_fec_emi
        date obl_fec_ven
        varchar mon_cod FK
        numeric obl_imp
        varchar obl_con
        varchar obl_est
        varchar obl_anu_mot
        timestamptz obl_anu_ins
        varchar obl_anu_act
        timestamptz obl_reg_ins
        varchar obl_reg_act
    }
    f1t_ref_compra {
        bigint id PK
        varchar obl_cod FK
        varchar ref_tip
        varchar ref_ext
    }
    f1t_huella_alta_obligacion {
        varchar obl_cod PK
        jsonb datos
    }
    f1t_pago {
        varchar pag_cod PK
        varchar pag_sol_cod UK
        varchar obl_cod FK
        date pag_fec
        numeric pag_imp
        varchar med_cod FK
        varchar ban_cod FK
        varchar pag_ref_ban
        timestamptz pag_reg_ins
        varchar pag_reg_act
    }
    f1t_reverso_pago {
        varchar pag_cod PK
        varchar rev_sol_cod UK
        varchar rev_mot
        timestamptz rev_reg_ins
        varchar rev_reg_act
    }
    f1t_evento_integracion {
        bigint id PK
        varchar evento_id UK
        varchar empresa
        varchar usuario
        varchar oc_cod
        varchar estado_orden
        varchar proveedor_doc_tip
        varchar proveedor_doc_num
        varchar moneda
        numeric importe_autorizado
        varchar procesado_por
        timestamptz procesado_en
    }

    f1m_proveedor ||--o{ f1t_obligacion : "prv_cod"
    f1z_tipo_comprobante ||--o{ f1t_obligacion : "doc_tip_cod"
    f1z_moneda ||--o{ f1t_obligacion : "mon_cod"
    f1t_obligacion ||--o{ f1t_ref_compra : "obl_cod"
    f1t_obligacion ||--o| f1t_huella_alta_obligacion : "obl_cod (1 a 0..1)"
    f1t_obligacion ||--o{ f1t_pago : "obl_cod"
    f1z_medio_pago ||--o{ f1t_pago : "med_cod"
    f1z_banco ||--o{ f1t_pago : "ban_cod (opcional)"
    f1t_pago ||--o| f1t_reverso_pago : "pag_cod (1 a 0..1)"
```

## Restricciones e índices en PostgreSQL

| Tabla | Nombre | Tipo | Regla o acceso garantizado |
|---|---|---|---|
| `f1m_proveedor` | `uq_proveedor_identidad` | `UNIQUE` | Pareja `(prv_doc_tip, prv_doc_num)` única. |
| `f1t_obligacion` | `f1t_obligacion_obl_sol_cod_key` | `UNIQUE` | Token de idempotencia `obl_sol_cod` único por obligación. |
| `f1t_obligacion` | `uq_obligacion_comprobante_vigente` | `UNIQUE` parcial | Tupla `(prv_cod, doc_tip_cod, obl_doc_ser, obl_doc_num)` única cuando `obl_est = 'REGISTRADA'`. |
| `f1t_obligacion` | `ck_obligacion_importe_positivo` | `CHECK` | `obl_imp > 0` (`NUMERIC(14, 2)`). |
| `f1t_obligacion` | `ck_obligacion_vencimiento_valido` | `CHECK` | `obl_fec_ven >= obl_fec_emi`. |
| `f1t_obligacion` | `ck_obligacion_estado_valido` | `CHECK` | `obl_est IN ('REGISTRADA', 'ANULADA')`. |
| `f1t_obligacion` | `ck_obligacion_anulacion_coherente` | `CHECK` | Coherencia de motivo, actor e instante según `obl_est`. |
| `f1t_ref_compra` | `uq_ref_compra_pk` | `UNIQUE` | Terna `(obl_cod, ref_tip, ref_ext)` única; sin FK física hacia Compras. |
| `f1t_ref_compra` | `ix_ref_compra_tipo_ext` | `INDEX` | Acelera la suma acumulada de obligaciones por `(ref_tip, ref_ext)`. |
| `f1t_huella_alta_obligacion` | `f1t_huella_alta_obli_obl_cod_a293508a_fk_f1t_oblig` | `PK` + `FK` | Relación `1:1` por `obl_cod` para verificar reenvíos idempotentes. |
| `f1t_pago` | `ck_pago_importe_positivo` | `CHECK` | `pag_imp > 0` (`NUMERIC(14, 2)`). |
| `f1t_reverso_pago` | `f1t_reverso_pago_pag_cod_a0a65b0a_fk_f1t_pago_pag_cod` | `PK` + `FK` | Máximo un reverso por pago. |
| `f1t_evento_integracion` | `f1t_evento_integracion_evento_id_key` | `UNIQUE` | Unicidad por `evento_id` para ingesta idempotente de Compras. |
| `f1t_evento_integracion` | `ix_evento_compra_empresa_oc` | `INDEX` | Consulta ordenada por `(empresa, oc_cod, -id)`. |
| `f1t_evento_integracion` | `ck_evento_compra_estado_datos` | `CHECK` | `ANULADA` admite nulos económicos; `APROBADA` exige proveedor, moneda e importe autorizado. |

## Referencias

- [Modelos ORM](../../../backend/cuentas_por_pagar/models.py)
- [Migración 0004](../../../backend/cuentas_por_pagar/migrations/0004_integracion_compras.py)
- [Referencia SQL de migraciones](../../../database/01_estructura.sql)
- [Diccionario de datos](../../diccionario/README.md)
