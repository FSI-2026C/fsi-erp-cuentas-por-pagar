# Arquitectura de integración externa de Cuentas por Pagar

Bloque D, Parte 1 · T-18 (#19)

## 1. Responsabilidad y alcance

Cuentas por Pagar (CxP) registra obligaciones, conserva las referencias de compra y comprueba el saldo por facturar de una orden conocida. Compras conserva la autoridad sobre la orden y sus condiciones. Almacén, Control de Activos y Motor Contable conservan la responsabilidad sobre recepciones, patrimonio y contabilización, respectivamente.

Los DTO, las rutas, las cabeceras, los códigos externos, la prioridad de eventos y las proyecciones de este incremento constituyen propuestas preliminares de CxP. Cada equipo debe confirmar su contrato bilateral antes de utilizarlos en un entorno integrado.

## 2. Implementación actual

### Validación del saldo de una OC

`registrar_obligacion` y `modificar_obligacion` validan las referencias efectivas con `ref_tip="OC"` dentro de la transacción de escritura. Si hay varias OC, el servicio adquiere sus bloqueos en orden de código. PostgreSQL conserva cada `pg_advisory_xact_lock(hashtext(%s))` de clave `cxp:oc:{oc_cod}` hasta que concluye la transacción. El procesamiento de eventos utiliza la misma clave.

Se consulta primero el estado sincronizado para `ERP_CODIGO_EMPRESA` y después el puerto. Una OC desconocida se guarda como referencia informativa, incluidas `OC-2026-0142` y `OC-XYZ`. Una OC conocida exige coincidencia de moneda y de la pareja de tipo y número de documento del proveedor. Se suma el importe de las obligaciones `REGISTRADA` vinculadas a cada OC, excluyendo la obligación que se modifica. Cuando una obligación tiene varias referencias `OC`, se comprueba su importe íntegro para cada una. Una factura anulada deja de integrar el acumulado.

| Respuesta | Motivo |
|---|---|
| `409 ORDEN_COMPRA_ANULADA` | La orden está anulada. |
| `409 MONEDA_OC_NO_COINCIDE` | La moneda de la obligación difiere de la OC. |
| `409 PROVEEDOR_OC_NO_COINCIDE` | La identidad documental del proveedor difiere de la OC. |
| `409 SALDO_OC_EXCEDIDO` | El importe excede el saldo por facturar. `errores.saldo_disponible` contiene el saldo exacto en texto decimal. |
| `502 INTEGRACION_NO_DISPONIBLE` | El adaptador señala un fallo de transporte, de configuración o de formato de respuesta. |

El cálculo usa `Decimal`. La orden `OC-2026-1000` autoriza S/ 1 000.00. Dos facturas de S/ 500.00 agotan su saldo. El simulador incorpora también `OC-2026-0999` (anulada en PEN) y `OC-2026-2000` (aprobada en USD).

### Recepción y transporte de eventos

- `POST /api/integracion/compras/eventos/` recibe un objeto JSON plano con `evento_id`, `tipo_evento`, `empresa`, `usuario` y `oc_cod`. La empresa debe coincidir con `ERP_CODIGO_EMPRESA`. En `compra.registrada` se requieren `proveedor_doc_tip`, `proveedor_doc_num`, `moneda` (`PEN` o `USD`) e `importe_autorizado`. En `compra.anulada` se admiten omisiones o valores nulos para estos cuatro campos. El importe se recibe como texto con hasta doce dígitos enteros y dos decimales, como `"500.25"`.
- `RegistroEventoIntegracion` conserva el identificador de evento único, el estado referencial de la OC, los datos económicos presentes, el usuario de origen y el actor local. Un evento nuevo devuelve `201` con `procesado_previamente=false`. El reenvío válido de un identificador aceptado devuelve `200` con `procesado_previamente=true` y conserva los datos originales. La anulación prevalece en la consulta ante una entrega sin versión y fuera de orden. La recepción de un evento actualiza la referencia local de la orden y conserva las obligaciones ya registradas.
- El modo `SIMULADO` permite registrar órdenes y encolar eventos por instancia. El modo `HTTP` realiza `GET {base}/api/v1/integracion/eventos?destino=cuentas-por-pagar&estado=P`, que espera un arreglo JSON, y `POST {base}/api/v1/integracion/eventos/{id}/ack`, que acepta respuesta vacía o JSON. Envía `X-Empresa` y `X-Usuario`, cuyo valor por defecto es `integracion.cxp`. En ese modo los eventos persistidos son la fuente de información de OC. La consulta HTTP individual y la ejecución programada de pull y ack requieren definición bilateral.
- Las funciones de proyección de Control de Activos y Motor Contable leen datos de la obligación y devuelven DTO inmutables. La proyección patrimonial incluye las referencias de compra. La proyección contable incluye el comprobante, las fechas y el concepto comercial.

## 3. Componentes y archivos relevantes

| Archivo | Clases, métodos o variables |
|---|---|
| `backend/cuentas_por_pagar/integraciones/contratos.py` | `OrdenCompraExternaDTO`, `EventoCompraDTO`, `ProyeccionActivoFijoDTO`, `ProyeccionContableDTO`, `EstadoOrden`, `TipoEventoCompra` y `PATRON_IMPORTE_AUTORIZADO`. |
| `backend/cuentas_por_pagar/integraciones/puertos.py` | `PuertoCompras`, `PuertoControlActivos` y `PuertoContabilidad`. |
| `backend/cuentas_por_pagar/integraciones/configuracion.py` | `obtener_puerto_compras()` selecciona el adaptador. Las pruebas pueden pasar `puerto_compras` a la validación o sustituir la fábrica. |
| `backend/config/settings.py` | `INTEGRACION_COMPRAS_MODO`, `COMPRAS_BASE_URL`, `COMPRAS_TIMEOUT_SEG` y `ERP_CODIGO_EMPRESA`. |
| `backend/cuentas_por_pagar/integraciones/adaptadores/compras_simulado.py` y `compras_http.py` | `ComprasSimuladoAdapter` y `ComprasHttpAdapter` implementan el puerto preliminar. |
| `backend/cuentas_por_pagar/integraciones/traductores.py` | `traducir_evento_compra`, `proyectar_para_control_activos` y `proyectar_para_motor_contable`. |
| `backend/cuentas_por_pagar/integraciones/servicios_integracion.py` y `backend/cuentas_por_pagar/services.py` | `validar_facturacion_contra_oc`, `procesar_evento_compra`, `_consultar_orden_sincronizada`, `_bloquear_orden`, `_validar_referencias_oc`, `registrar_obligacion` y `modificar_obligacion`. |
| `backend/cuentas_por_pagar/models.py`, `migrations/0004_integracion_compras.py` y `database/01_estructura.sql` | Modelo `RegistroEventoIntegracion` con unicidad de `evento_id` e índices para consultar eventos por empresa y OC y sumar obligaciones por referencia. |
| `backend/cuentas_por_pagar/views.py`, `serializers.py`, `urls.py` y `backend/openapi.yaml` | `EventoCompraAPIView.post`, los esquemas de los dos tipos de evento, `ResultadoEventoCompraSerializer` y la ruta `evento-compra`. |

