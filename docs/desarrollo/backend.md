# Backend del primer CRUD de Cuentas por Pagar

## 1. Responsabilidad y alcance

El backend implementa HU-01 para registrar, consultar, modificar y anular obligaciones, administrar el maestro local de proveedores y consultar catálogos. T-13 (#14) define el contrato REST y T-16 (#17) implementa sus operaciones sobre PostgreSQL. Los pagos y sus reversos se consultan para calcular el saldo y aplicar las reglas de edición y anulación. [Criterios de aceptación](producto.md)

## 2. Implementación actual

### Contrato API T-13

| Método y ruta | Comportamiento |
|---|---|
| `GET /api/salud/` | Ejecuta `SELECT 1` en PostgreSQL. Si la consulta tiene éxito, informa el estado, el módulo, la versión `0.2.0`, la conexión y el modo configurado de Compras. Una conexión indisponible devuelve `503`. |
| `GET /api/catalogos/{catálogo}/` | Lista `tipos-comprobante`, `monedas`, `medios-pago` y `bancos`. `solo_activos=true` es el valor predeterminado. `false` incluye todos los estados. |
| `GET /api/proveedores/`, `POST /api/proveedores/` | Lista los proveedores con los filtros `q` y `estado`, o registra un proveedor con respuesta `201`. |
| `GET`, `PUT`, `PATCH /api/proveedores/{prv_cod}/` | Consulta o actualiza el proveedor identificado por su código. |
| `GET /api/obligaciones/` | Combina búsqueda insensible a mayúsculas, filtros de proveedor, moneda, tipo, estado, vencimiento, pago y rangos de fechas inclusivos. La paginación devuelve `count`, `next`, `previous` y `results`. El tamaño predeterminado es 10 y el boceto puede solicitar `page_size=8`. |
| `POST /api/obligaciones/` | Registra una obligación y sus referencias con `201`, recupera una solicitud equivalente con `200` o responde con `409` ante un conflicto de idempotencia o de comprobante. |
| `GET`, `PUT`, `PATCH /api/obligaciones/{obl_cod}/` | Lee el detalle o aplica los campos editables enviados. La salida incluye los datos referenciales, auditoría, estados derivados e importes exactos en texto. |
| `POST /api/obligaciones/{obl_cod}/anular/` | Aplica la anulación lógica con motivo y actor. `DELETE` sobre el detalle devuelve `405`. |
| `GET /api/schema/`, `GET /api/docs/` | Sirve el contrato OpenAPI y su interfaz Swagger UI. |

Los errores de la API contienen `codigo`, `mensaje` y `errores`. Los errores de validación utilizan `400` y los conflictos de negocio utilizan `409`. La API traduce las restricciones de PostgreSQL a mensajes de negocio o de campo según corresponda. [Contrato OpenAPI](../../backend/openapi.yaml)

### Reglas de negocio e idempotencia

- El alta exige proveedor, moneda y tipo de comprobante activos. Solo acepta `PEN` y `USD`. El importe debe ser positivo y la fecha de vencimiento debe ser igual o posterior a la emisión. La serie se normaliza a mayúsculas con espacios simples y se exige cuando el tipo la requiere. Los números de documento se tratan como texto y conservan los ceros iniciales y los guiones.
- La clave documental normalizada es única entre obligaciones `REGISTRADA`. Anular una obligación libera esa clave para un alta con un token nuevo. Los códigos automáticos usan `OBL-AAAA-NNNN` y `PRV-NNNN`. PostgreSQL coordina la asignación con bloqueos consultivos transaccionales.
- El alta recibe el token en `obl_sol_cod` o en `Idempotency-Key`. Cuando se envían ambos, deben coincidir. La huella compara los identificadores referenciales, comprobante, fechas, importe, concepto y conjunto de referencias normalizadas. Los códigos internos y los actores son metadatos ajenos a la comparación.
- La obligación, las referencias y la huella original se guardan en la misma transacción. Un reenvío equivalente devuelve la representación actual de la obligación, incluso si se modificó o anuló después del alta. Una carga distinta devuelve `409 CONFLICTO_IDEMPOTENCIA`. Para las obligaciones anteriores a la migración, la API toma como base los datos disponibles y los conserva antes de la primera modificación.
- Si se envía `referencias_compra`, la lista prevalece sobre `referencia_compra_oc`. Si se envía solo la forma abreviada, sustituye la lista por una OC, o por una lista vacía si el texto está vacío. El detalle devuelve como abreviatura la primera OC registrada o una cadena vacía.
- `RE_OblInmut` protege proveedor, moneda e importe. Los pagos vigentes protegen también tipo, serie y número del comprobante. La anulación requiere un motivo de 10 a 500 caracteres, conserva el historial y registra actor e instante. La anulación se rechaza si la obligación ya está anulada o tiene pagos sin reverso.
- La vigencia se evalúa con la fecha local de Lima. El saldo y el estado de pago se calculan con pagos sin reverso. Las obligaciones anuladas muestran `NO_APLICA` en ambos estados derivados y saldo `"0.00"`.
- El maestro de proveedores exige un documento de identidad único por tipo y número. RUC (`6`) y DNI (`1`) tienen 11 y 8 dígitos respectivamente. El estado admite `A`, `I` y `*`.

## 3. Componentes y archivos relevantes

| Archivo o componente | Responsabilidad |
|---|---|
| `backend/config/settings.py`, `backend/config/urls.py` | Registro del manejador de errores, autorización de la cabecera de idempotencia en CORS y rutas raíz de OpenAPI. |
| `backend/cuentas_por_pagar/views.py`, `urls.py`, `pagination.py` | Enrutamiento, coordinación de solicitudes, documentación OpenAPI y paginación de obligaciones. |
| `backend/cuentas_por_pagar/serializers.py`, `normalizadores.py`, `exceptions.py` | Validación de entradas, forma de salida, normalización y traducción de errores. |
| `backend/cuentas_por_pagar/services.py` | Operaciones de escritura, transacciones, bloqueos e idempotencia. |
| `backend/cuentas_por_pagar/models.py` | Modelos, restricciones, filtros y cálculo del saldo derivado. |
| `backend/cuentas_por_pagar/migrations/0003_huella_alta_obligacion.py` | Crea `f1t_huella_alta_obligacion`, una tabla auxiliar vinculada por código de obligación para guardar la solicitud original. La migración solo crea esta tabla. |
| `backend/cuentas_por_pagar/management/commands/cargar_catalogos.py` | Carga las filas ausentes de los catálogos base. `--con-proveedores-demo` agrega dos identidades de prueba mediante el servicio de proveedores. |
| `backend/cuentas_por_pagar/tests/`, `backend/openapi.yaml` | Pruebas automatizadas y contrato generado. |

## 4. Consideraciones para la integración

Las referencias de Compras se almacenan como identificadores externos y la ruta de salud informa el modo configurado. La resolución de referencias, su obligatoriedad y el estado de facturación requieren el contrato bilateral. Los siguientes cambios tienen ubicaciones previstas. [Criterios de integración](producto.md#4-consideraciones-para-la-integración)

| Contrato definitivo | Archivos y puntos de cambio |
|---|---|
| Consultas y validación de referencias de Compras | Incorporar el puerto `ComprasGateway.obtener_referencia` en `backend/cuentas_por_pagar/integraciones/contratos.py`, su implementación HTTP en `integraciones/compras.py` y la traducción `traducir_referencia_compra` en `integraciones/traductores.py`. Conectar la validación de referencias nuevas en `services.py::registrar_obligacion` y `services.py::modificar_obligacion`. Las consultas externas deben ejecutarse antes de adquirir los bloqueos de escritura, tras resolver los reenvíos idempotentes. El error de transporte se representa mediante `exceptions.py::ErrorIntegracionExterna`. |
| Fuente maestra de proveedores | Actualizar `views.py::ProveedorViewSet.get_queryset`, `serializers.py::ProveedorSerializer.create` y `ProveedorSerializer.update`, y `services.py::registrar_proveedor` y `actualizar_proveedor` según las operaciones que Cuentas por Pagar conserve. Ajustar el puerto y la traducción de proveedores en `integraciones/contratos.py` e `integraciones/traductores.py` si la fuente se delega a Compras. |
| Actor autenticado | Obtener el actor de la identidad autenticada en `views.py::ObligacionViewSet.create` y `ObligacionViewSet.anular`. Ajustar `ObligacionCreateSerializer.obl_reg_act` y `AnularObligacionSerializer.actor`, que actualmente aceptan texto y usan `operador.cxp` por omisión. |
| Control de Activos y Motor Contable | Incorporar los puertos de publicación en `integraciones/contratos.py` y las proyecciones en `integraciones/traductores.py` cuando se acuerden sus esquemas. Los puntos de integración en `services.py` son `registrar_obligacion` y `anular_obligacion`, para emitir eventos luego de confirmar la transacción. |

## 5. Verificaciones realizadas

- La suite completa se ejecutó desde `backend/` con `.\.venv\Scripts\python.exe -m pytest -v` sobre PostgreSQL local. Incluyó pruebas de restricciones y de tres altas concurrentes, dos de ellas con el mismo token.

  ```text
  collecting ... collected 83 items
  ============================= 83 passed in 7.64s ==============================
  ```

- Generación de `backend/openapi.yaml` con `backend\.venv\Scripts\python.exe backend\manage.py spectacular --file backend\openapi.yaml --validate`. La orden devolvió código `0` y salida vacía. La comprobación adicional con `--fail-on-warn` también devolvió código `0`.
- La migración `0003` se aplicó al PostgreSQL local, se cargaron los catálogos base y Django confirmó que el esquema quedó al día.

  ```text
  Applying cuentas_por_pagar.0003_huella_alta_obligacion... OK
  Catálogos base cargados.
  System check identified no issues (0 silenced).
  No changes detected
  ```

- Comprobación de lectura mediante el cliente de Django sobre el PostgreSQL local. Respondieron con `200` salud, los cuatro catálogos, proveedores, obligaciones con `page_size=8`, OpenAPI y Swagger UI.

## 6. Registro de cambios

| Fecha y hora | Cambio realizado | Archivos o componentes | Issue o commit |
|---|---|---|---|
| 2026-12-02 18:30 | Implementación y verificación local del CRUD, servicios transaccionales, catálogo base y publicación del contrato OpenAPI | `backend/cuentas_por_pagar/`, `backend/config/settings.py`, `backend/openapi.yaml`, `docs/desarrollo/backend.md` | T-13 (#14), T-16 (#17) |
