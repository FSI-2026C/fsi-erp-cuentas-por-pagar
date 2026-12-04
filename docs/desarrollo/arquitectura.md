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

## 4. Consideraciones para la integración

Las ubicaciones abreviadas de esta sección corresponden a `backend/cuentas_por_pagar/`. Los cambios de activación dependen de las decisiones que se firmen con cada equipo.

### Compras

| Acuerdo pendiente | Punto de cambio al recibirlo |
|---|---|
| Identificadores, moneda, estados y autorización | Adaptar `integraciones/contratos.py::OrdenCompraExternaDTO`, `EventoCompraDTO`, `EstadoOrden`, `TipoEventoCompra` y `PATRON_IMPORTE_AUTORIZADO`. Ajustar `integraciones/traductores.py::traducir_evento_compra` y los serializers `EventoCompraEntradaSerializer`, `CompraRegistradaSerializer` y `CompraAnuladaSerializer` en `serializers.py`. |
| Consulta por código, paginación, ack y autenticación de transporte | Adaptar `integraciones/puertos.py::PuertoCompras.consultar_orden`, `obtener_eventos_pendientes` y `confirmar_evento`. Sustituir `integraciones/adaptadores/compras_http.py::ComprasHttpAdapter.ruta_eventos`, su `__init__`, los tres métodos del puerto y `_solicitar` con las rutas, cabeceras, identidad y esquema acordados. Adaptar los datos de `ComprasSimuladoAdapter.__init__` y la selección en `integraciones/configuracion.py::obtener_puerto_compras`. Configurar `INTEGRACION_COMPRAS_MODO`, `COMPRAS_BASE_URL`, `COMPRAS_TIMEOUT_SEG` y `ERP_CODIGO_EMPRESA` en el entorno integrado conforme a `backend/config/settings.py`. |
| Identidad del emisor, versiones, reintentos y aislamiento | Adaptar la autenticación y permisos de `views.py::EventoCompraAPIView` y la extracción de actor en `EventoCompraAPIView.post`. Cambiar la ruta `evento-compra` en `urls.py` y el serializer de respuesta si el esquema firmado lo requiere. Ajustar `integraciones/servicios_integracion.py::procesar_evento_compra`, `_consultar_orden_sincronizada` y `_bloquear_orden` para la versión y el alcance de unicidad acordados. Si cambia la persistencia, modificar `models.py::RegistroEventoIntegracion` mediante una nueva migración y añadir su SQL a `database/01_estructura.sql`. Regenerar `backend/openapi.yaml`. |
| Fuente de proveedores, estados facturables, referencias obligatorias y distribución del importe | Ajustar `integraciones/servicios_integracion.py::validar_facturacion_contra_oc` y `services.py::_validar_referencias_oc` conforme a la autoridad y el cálculo pactados. Si se modifica la entrada de HU-01, revisar `serializers.py::ObligacionEscrituraSerializer` y `services.py::_extraer_referencias`. Si la fuente maestra cambia, revisar `views.py::ProveedorViewSet.get_queryset`, `serializers.py::ProveedorSerializer` y `services.py::registrar_proveedor` y `actualizar_proveedor`. |

La ruta de recepción usa actualmente los permisos generales de la API de desarrollo. Antes del intercambio intermodular se debe definir la autenticación del emisor y si se utilizará recepción directa o un consumidor que confirme cada evento después de que se confirme su persistencia local.

### Control de Activos

- Sustituir el esquema de `integraciones/contratos.py::ProyeccionActivoFijoDTO`, la firma de `integraciones/puertos.py::PuertoControlActivos.proyectar_obligacion_activo` y el mapeo de `integraciones/traductores.py::proyectar_para_control_activos` según los identificadores de obligación, compra y recepción acordados.
- Si se acuerda transporte, añadir `integraciones/adaptadores/control_activos_http.py::ControlActivosHttpAdapter` e `integraciones/configuracion.py::obtener_puerto_control_activos`. Los nombres propuestos de configuración en `backend/config/settings.py` son `CONTROL_ACTIVOS_BASE_URL` y `CONTROL_ACTIVOS_TIMEOUT_SEG`, con `ERP_CODIGO_EMPRESA` como posible identificador de contexto. Si se pacta publicación de CxP, evaluar `services.py::registrar_obligacion`, `modificar_obligacion` y `anular_obligacion` como puntos de emisión después de confirmar la escritura. Control de Activos define y aplica los criterios patrimoniales.

### Motor Contable

- Sustituir el esquema de `integraciones/contratos.py::ProyeccionContableDTO`, la firma de `integraciones/puertos.py::PuertoContabilidad.proyectar_obligacion_contable` y el mapeo de `integraciones/traductores.py::proyectar_para_motor_contable` según la identidad del comprobante, las fechas, la moneda y la referencia de correlación acordadas.
- Si se acuerda transporte, añadir `integraciones/adaptadores/contabilidad_http.py::ContabilidadHttpAdapter` e `integraciones/configuracion.py::obtener_puerto_contabilidad`. Los nombres propuestos de configuración en `backend/config/settings.py` son `CONTABILIDAD_BASE_URL` y `CONTABILIDAD_TIMEOUT_SEG`, con `ERP_CODIGO_EMPRESA` como posible identificador de contexto. Si se pacta publicación de CxP, evaluar `services.py::registrar_obligacion`, `modificar_obligacion` y `anular_obligacion` como puntos de emisión después de confirmar la escritura. Motor Contable define y aplica la imputación, la generación de asientos y su reversión.

## 5. Verificaciones realizadas

- `backend/cuentas_por_pagar/tests/test_integracion_compras.py` valida el caso de dos facturas de S/ 500.00, el rechazo por duplicado o exceso de saldo, la reposición del saldo al anular, las discrepancias con la OC, los eventos y sus reintentos, los adaptadores y las proyecciones de lectura.
- Las pruebas transaccionales abren conexiones independientes a PostgreSQL local. Con dos solicitudes concurrentes de S/ 600.00 se verifica un alta con `201`, un rechazo con `409 SALDO_OC_EXCEDIDO` y un acumulado de S/ 600.00. Otra prueba comprueba que el bloqueo de una OC se conserva hasta el cierre de la transacción y permite bloquear otra OC en una conexión independiente.
- El transporte HTTP se verifica con `urlopen` simulado. Se comprueban las rutas, las dos cabeceras, el timeout, el ack y la traducción de fallos a `502 INTEGRACION_NO_DISPONIBLE`.
- La suite completa ejecutada en `backend/` con `.\.venv\Scripts\python.exe -m pytest -v` terminó con la siguiente salida.

  ```text
  ============================= 108 passed in 8.37s =============================
  ```

- `backend\.venv\Scripts\python.exe backend\manage.py spectacular --file backend\openapi.yaml --validate --fail-on-warn` devolvió código `0` y salida vacía. El SQL de la migración `0004` coincidió con el bloque correspondiente en `database/01_estructura.sql`.

## 6. Registro de cambios

| Fecha y hora | Cambio realizado | Archivos o componentes | Issue o commit |
|---|---|---|---|
| 2026-12-04 14:30 | Preparación preliminar de integración externa, validación transaccional contra OC, eventos idempotentes y proyecciones para Activos y Contabilidad | `backend/cuentas_por_pagar/integraciones/`, `docs/arquitectura/`, `docs/desarrollo/arquitectura.md` | T-18 (#19) |
