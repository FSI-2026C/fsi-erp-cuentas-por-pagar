# Priorización de Reglas de Negocio (MoSCoW) — HU-01

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Fernando Rafael Solsol Choque (`Fernando-Solsol`) — Product Owner  
**Fuente:** [Reglas del diccionario de datos](../diccionario/DICCIONARIO%20DE%20DATOS%20-%20Reglas.csv) y [Criterios oficiales HU-01](../desarrollo/producto.md)

Esta priorización clasifica las reglas de negocio definidas en el diccionario de datos usando el criterio **MoSCoW** (*Must have*, *Should have*, *Could have*, *Won't have this time*) para delimitar con precisión qué reglas son obligatorias en **HU-01** y cuáles quedan diferidas para incrementos posteriores.

---

## 1. Reglas obligatorias para HU-01 (*Must have*)

| Código | Entidad / Dato | Descripción funcional | Criterio asociado |
|---|---|---|---|
| `RE_OblCodUni` | `F1T_OBLIGACION.OblCod` | Código de obligación único, obligatorio e inmutable. | `CA-01`, `CA-05` |
| `RE_OblAltaIdem` | `F1T_OBLIGACION.OblSolCod` | Reenviar la misma solicitud de alta no duplica la obligación; datos distintos con igual token producen conflicto. | `CA-03` |
| `RE_OblAltaAtom` | `F1T_OBLIGACION` | Obligación y referencias de compra se registran en una sola transacción atómica. | `CA-01` |
| `RE_OblKDoc` | `F1T_OBLIGACION` | Unicidad de `(PrvCod, DocTipCod, OblDocSer, OblDocNum)` entre registros con `OblEst = REGISTRADA`; la anulación habilita un nuevo registro. | `CA-02` |
| `RE_OblUnica` | `F1T_OBLIGACION` | Cada comprobante admite como máximo una obligación vigente con un único vencimiento. | `CA-01`, `CA-02` |
| `RE_OblImpPos` | `F1T_OBLIGACION.OblImp` | Importe positivo (`> 0`), exacto con hasta dos decimales (`NUMERIC(14,2)`), sin punto flotante. | `CA-01` |
| `RE_OblEmiVal` | `F1T_OBLIGACION.OblFecEmi` | Fecha de emisión civil válida en formato `AAAA-MM-DD`. | `CA-01` |
| `RE_OblVenVal` | `F1T_OBLIGACION.OblFecVen` | Fecha de vencimiento igual o posterior a la fecha de emisión. | `CA-01` |
| `RE_OblEstVal` | `F1T_OBLIGACION.OblEst` | Estado persistido únicamente `REGISTRADA` o `ANULADA` (valor por defecto `REGISTRADA`). | `CA-01`, `CA-07` |
| `RE_OblAnuCoh` | `F1T_OBLIGACION` | Coherencia de auditoría: en `REGISTRADA` motivo y actor vacíos e instante nulo; en `ANULADA` motivo, actor e instante informados. | `CA-05`, `CA-07` |
| `RE_OblActor` | `F1T_OBLIGACION.OblRegAct` | Conservación del identificador del usuario o servicio que registró la obligación. | `CA-05` |
| `RE_OblInmut` | `F1T_OBLIGACION` | Datos económicos aceptados (`proveedor`, `moneda`, `OblImp`) son inmutables tras el registro. | `CA-06` |
| `RE_OblEstDer` | `F1T_OBLIGACION` | Saldo y estado de pago calculados en consulta a partir de pagos efectivos; en `ANULADA`, saldo `0.00` y estado `NO_APLICA`. | `CA-05`, `CA-07` |
| `RE_DocTipFk` | `F1T_OBLIGACION.DocTipCod` | Tipo de comprobante existente en catálogo y parte de la clave documental. | `CA-01`, `CA-02` |
| `RE_TipDocAct` | `F1Z_TIPO_COMPROBANTE` | Solo tipos activos (`A`) admiten nuevas obligaciones; serie obligatoria si `DocReqSer = TRUE`. | `CA-01`, `CA-08` |
| `RE_DocSerCan` | `F1T_OBLIGACION.OblDocSer` | Normalización de serie a mayúsculas y espacios simples; vacía solo si `DocReqSer = FALSE`. | `CA-01`, `CA-02` |
| `RE_DocNumCan` | `F1T_OBLIGACION.OblDocNum` | Número textual no vacío conservando ceros iniciales y guiones significativos. | `CA-01`, `CA-02` |
| `RE_MonPEN` | `F1Z_MONEDA` | Operación habilitada en `PEN` y `USD` sin conversión cambiaria interna en HU-01. | `CA-01`, `CA-08` |
| `RE_PrvIdUni` | `F1M_PROVEEDOR.PrvDocNum` | Unicidad de `(PrvDocTip, PrvDocNum)` conservando ceros iniciales. | `CA-08` |
| `RE_PrvIdent` | `F1M_PROVEEDOR` | Código e identidad documental del proveedor no se duplican. | `CA-08` |
| `RE_PrvEst` | `F1M_PROVEEDOR.PrvEstReg` | Un proveedor inactivo no invalida sus obligaciones previas, pero no admite nuevas obligaciones. | `CA-01`, `CA-08` |

---

## 2. Reglas deseables en HU-01 (*Should have*)

| Código | Entidad / Dato | Descripción funcional | Alcance en HU-01 |
|---|---|---|---|
| `RE_RefTipDom` | `F1T_REF_COMPRA.RefTip` | Dominio válido de recurso externo (`OC`, `OC_LINEA`, `RECEPCION`, `RECEPCION_LINEA`, `CONFORMIDAD`). | Aplicada en registro/edición de referencias opcionales. |
| `RE_RefKComp` | `F1T_REF_COMPRA` | Unicidad de la terna `(OblCod, RefTip, RefExt)` por obligación. | Aplicada para evitar referencias repetidas en una misma obligación. |
| `RE_RefExt` | `F1T_REF_COMPRA.RefExt` | Identificador externo no vacío; verificación de pertenencia sujeta a integración con Compras. | En HU-01 se valida no vacío; la validación externa completa requiere contrato bilateral. |

---

## 3. Reglas opcionales / de contexto (*Could have*)

| Código | Entidad / Dato | Descripción funcional | Observación |
|---|---|---|---|
| `RE_OblEmpUnica` | `F1T_OBLIGACION` | Supuesto de una empresa por instancia en HU-01; el soporte multiempresa queda fuera del primer incremento. | Documentado como restricción de alcance; ampliación requiere nueva identidad de empresa. |

---

## 4. Reglas diferidas a incrementos posteriores (*Won't have* en HU-01)

Estas reglas pertenecen al ciclo de **pagos, reversos y conciliación por cantidades con Compras**; las tablas del modelo contemplan su estructura, pero su lógica operativa queda fuera de HU-01:

| Grupo funcional | Reglas diferidas | Incremento destino propuesto |
|---|---|---|
| **Registro y aplicación de pagos (`F1T_PAGO`)** | `RE_PagInt`, `RE_PagSaldo`, `RE_PagConcur`, `RE_PagAtom`, `RE_PagIdem`, `RE_PagImpPos`, `RE_PagFecVal`, `RE_PagMed`, `RE_PagActor`, `RE_PagDestino`, `RE_MonCoin` | Incremento de Pagos (`HU-02` propuesta) |
| **Medios de pago y bancos (`F1Z_MEDIO_PAGO`, `F1Z_BANCO`)** | `RE_MedAct`, `RE_BanUso`, `RE_BanCond`, `RE_RefBanc`, `RE_PagReenv` | Incremento de Pagos / Conciliación (`HU-02` / `HU-05` propuestas) |
| **Reversos de pago (`F1T_REVERSO_PAGO`)** | `RE_RevPagPK`, `RE_RevIdem`, `RE_RevMot`, `RE_RevUnico`, `RE_RevEfect`, `RE_RevPerm` | Incremento de Reversos (`HU-04` propuesta) |
| **Conciliación por cantidades (`F1T_REF_COMPRA`)** | `RE_RefCuant` (conciliación de cantidades y detalle de líneas con Compras) | Acuerdo bilateral e integración avanzada con Compras |
