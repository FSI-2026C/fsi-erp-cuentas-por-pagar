# Límites y responsabilidades del módulo de Cuentas por Pagar

**Fecha:** 2026-12-02  
**Alcance:** Primer incremento (`HU-01` — CRUD de obligaciones con proveedores) y fronteras previstas hacia el resto del ERP FSI 2026.

Este documento delimita qué responsabilidades pertenecen a **Cuentas por Pagar (CxP)**, qué corresponde a los demás módulos de la Tribu de Egresos o módulos relacionados, qué datos son propiedad exclusiva de CxP y qué puntos quedan abiertos hasta firmar los contratos bilaterales.

---

## 1. Principio de aislamiento

Cuentas por Pagar controla las deudas documentadas de la empresa con sus proveedores desde el registro del comprobante hasta su anulación o cancelación financiera. CxP **no** sustituye procesos operativos previos (compras, recepciones, conformidades) ni procesos posteriores de registro contable o control patrimonial.

Ningún otro módulo accede directamente a las tablas `f1t_*`, `f1m_*` o `f1z_*` de CxP mediante SQL directo ni claves foráneas físicas entre bases o esquemas distintos.

---

## 2. Matriz de responsabilidades entre módulos

| Módulo | Responsabilidad propia | Qué NO hace | Estado de frontera respecto a CxP |
|---|---|---|---|
| **Cuentas por Pagar (CxP)** | Registrar, consultar, modificar de forma controlada y anular lógicamente obligaciones (`f1t_obligacion`); conservar huella de idempotencia (`f1t_huella_alta_obligacion`); guardar referencias externas (`f1t_ref_compra`); administrar proveedores locales en HU-01 (`f1m_proveedor`) y catálogos SUNAT locales (`f1z_*`); preparar esquema para pagos y reversos (`f1t_pago`, `f1t_reverso_pago`). | Emitir órdenes de compra, recibir mercadería en almacén, dar de alta activos fijos, generar asientos contables ni realizar conversión cambiaria en HU-01. | Implementado en el módulo para HU-01 (`models.py`, `services.py`, `views.py`). |
| **Compras** | Emitir, aprobar y anular órdenes de compra (`OC`) y sus líneas (`OC_LINEA`); gobernar condiciones comerciales y montos autorizados de compra. | Registrar facturas/obligaciones de proveedores ni gestionar pagos o saldos financieros de CxP. | **Pendiente de contrato bilateral.** En HU-01, CxP solo almacena códigos opacos en `f1t_ref_compra`. |
| **Almacén** | Registrar ingresos físicos (`RECEPCION`, `RECEPCION_LINEA`) y conformidades operativas (`CONFORMIDAD`). | Validar duplicidad tributaria de comprobantes ni administrar cuentas por pagar. | **Pendiente de contrato bilateral.** La conciliación por cantidades queda fuera de HU-01. |
| **Control de Activos** | Determinar criterios de capitalización patrimonial, alta de bienes de activo fijo y depreciación. | Registrar comprobantes por pagar ni aplicar pagos a proveedores. | **Pendiente de contrato bilateral.** |
| **Motor Contable** | Definir plan de cuentas, reglas tributarias, asientos contables y reversiones en libro diario/mayor. | Gestionar estados documentales de obligaciones ni el maestro operativo de proveedores de CxP. | **Pendiente de contrato bilateral.** |

---

## 3. Propiedad de los datos: poseídos vs. referenciados

| Recurso / Tabla | Naturaleza en CxP | Propiedad en HU-01 | Notas de evolución e integración |
|---|---|---|---|
| `f1t_obligacion` (`Obligacion`) | Dato transaccional principal | **Propiedad de CxP** | Fuente única de estado (`REGISTRADA`/`ANULADA`), comprobante normalizado, fechas, moneda e importe. |
| `f1t_huella_alta_obligacion` (`HuellaAltaObligacion`) | Dato técnico de idempotencia | **Propiedad de CxP** | Conserva la huella JSON original del alta por `obl_cod`. |
| `f1t_pago` (`Pago`) y `f1t_reverso_pago` (`ReversoPago`) | Datos de cancelación financiera | **Propiedad de CxP** | Modelados en el esquema para evitar migraciones disruptivas; sin endpoints ni UI en HU-01. |
| `f1z_tipo_comprobante`, `f1z_moneda`, `f1z_medio_pago`, `f1z_banco` | Catálogos referenciales locales | **Propiedad local de CxP** | Cargados de forma idempotente con `cargar_catalogos`; en HU-01 solo `PEN` y `USD` están habilitados para obligaciones. |
| `f1m_proveedor` (`Proveedor`) | Maestro operativo de proveedores | **Administrado localmente en HU-01** *(sujeto a acuerdo)* | CxP valida identidad única `(prv_doc_tip, prv_doc_num)` y vigencia `RE_PrvEst`. Si el ERP centraliza proveedores en Compras o un maestro compartido, **requerirá contrato bilateral**. |
| `f1t_ref_compra` (`RefCompra`) | Vínculo con documentos previos | **Referencia opaca en CxP** | Guarda `(obl_cod, ref_tip, ref_ext)` sin FK física. `ref_tip` admite `OC`, `OC_LINEA`, `RECEPCION`, `RECEPCION_LINEA` y `CONFORMIDAD`; la existencia y validez remota requieren **contrato bilateral**. |

---

## 4. Puntos explícitamente pendientes de acuerdo bilateral

Los siguientes aspectos **no** se asumen como cerrados ni acordados con otros equipos al 2026-12-02:

1. **Fuente maestra de proveedores:** confirmar si `f1m_proveedor` permanece replicado/sincronizado o si Compras provee un servicio maestro autoritativo.
2. **Validación y obligatoriedad de referencias de Compras/Almacén:** definir cuándo una obligación exige `OC`, `RECEPCION` o `CONFORMIDAD`, qué estados externos son facturables y cómo se controla la facturación parcial acumulada.
3. **Autenticación e identidad de actores:** `obl_reg_act` y `obl_anu_act` aceptan texto con valor por defecto `operador.cxp` hasta acordar el esquema transversal de usuarios/identidad del ERP.
4. **Proyecciones hacia Control de Activos y Motor Contable:** definir contratos DTO, eventos o endpoints de publicación tras confirmar transacciones en `services.py`.

---

## Referencias

- [Arquitectura del módulo](ARQUITECTURA.md)
- [Guía de implementación](GUIA_IMPLEMENTACION.md)
- [Criterios de aceptación HU-01](../desarrollo/producto.md)
- [Diccionario de datos](../diccionario/README.md)
- [Modelos del backend](../../backend/cuentas_por_pagar/models.py)
