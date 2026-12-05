# Manual de Usuario — Cuentas por Pagar (HU-01)

**Módulo:** Cuentas por Pagar — Tribu de Egresos (`UNSA · ERP Financiero`)  
**Alcance:** Gestión de obligaciones con proveedores y maestro local de proveedores (`HU-01`)

---

## 1. Requisitos de acceso en entorno local

Para operar el módulo en un entorno local de trabajo o demostración deben estar en ejecución:

1. **Base de datos PostgreSQL:** base `cxp_erp_fsi` activa en `localhost:5432` con las migraciones aplicadas (`python manage.py migrate`) y los catálogos base cargados (`python manage.py cargar_catalogos`). Opcionalmente, pueden cargarse los datos de prueba de [database/02_datos_prueba.sql](../../database/02_datos_prueba.sql).
2. **Backend (Django + DRF):** servidor REST en ejecución en `http://localhost:8000` (la documentación interactiva Swagger UI está disponible en `http://localhost:8000/api/docs/`).
3. **Frontend (React + Vite):** aplicación web en ejecución en `http://localhost:5173`, configurada mediante `VITE_API_URL` (por defecto `http://localhost:8000/api`).

Para la configuración completa del entorno véase la [guía de implementación](../arquitectura/GUIA_IMPLEMENTACION.md#9-configuración-y-ejecución).

---

## 2. Estructura general y navegación

La interfaz organiza el espacio de trabajo en tres zonas permanentes (`LayoutErp`):

- **Barra superior:** muestra la marca `UNSA · ERP Financiero` (enlace directo al listado `#/obligaciones`) y la identificación institucional *Universidad Nacional de San Agustín de Arequipa*.
- **Menú lateral izquierdo (`CUENTAS POR PAGAR`):** ofrece acceso directo a las dos áreas operativas del módulo:
  - **Obligaciones** (`#/obligaciones`): gestión completa de comprobantes y deudas con proveedores.
  - **Proveedores** (`#/proveedores`): administración del maestro local de proveedores.
- **Área principal de contenido:** presenta la cabecera del módulo (*GESTIÓN FINANCIERA · Cuentas por Pagar*), la pantalla activa y el pie de página.

### Mapa de rutas del módulo

| Ruta en navegador | Pantalla | Acceso principal |
|---|---|---|
| `#/obligaciones` (o raíz) | Listado de obligaciones | Menú lateral **Obligaciones** o enlace **← Volver al listado** |
| `#/obligaciones/registrar` | Registro de nueva obligación | Botón **Registrar obligación** en el listado |
| `#/obligaciones/{obl_cod}` | Detalle de obligación | Acción **Ver** en la tabla o redirección tras guardar |
| `#/obligaciones/{obl_cod}/editar` | Edición controlada de obligación | Acción **Editar** en el listado o en la cabecera del detalle |
| `#/proveedores` | Maestro local de proveedores | Menú lateral **Proveedores** |

Si se introduce una ruta no reconocida en la barra de direcciones, el sistema muestra **«Página no encontrada»** junto con el enlace **«← Volver al listado»**.

> [!NOTE]
> Para verificar estados especiales en el listado durante revisiones visuales, la ruta `#/obligaciones` admite el parámetro de diagnóstico `?estado=vacio`, `?estado=carga` o `?estado=error` (el botón **Reintentar** restablece la consulta real al servidor).

---

## 3. Consulta y filtrado del listado de obligaciones

Al ingresar a **Obligaciones** (`#/obligaciones`), la cabecera muestra el título **Listado de obligaciones** y el botón primario **Registrar obligación**.

### 3.1 Filtros disponibles

En la barra principal se ubican los controles inmediatos:

- **Buscar obligación:** campo de búsqueda textual (*«Proveedor, RUC o serie y número»*) insensible a mayúsculas. Busca coincidencias por código de obligación (`obl_cod`), serie, número, comprobante completo (`serie-número`), concepto, nombre o número de documento del proveedor y referencia de compra.
- **Estado:** selector rápido que combina el estado persistido y la condición de vencimiento:
  - *Todos los estados*
  - *Registradas vigentes* (`REGISTRADA` con condición `VIGENTE`)
  - *Vencidas* (`REGISTRADA` con condición `VENCIDA`)
  - *Anuladas* (`ANULADA`)
- **Limpiar filtros:** restablece todos los criterios de búsqueda y vuelve a la página `1`.

Al expandir **Filtros adicionales** se habilitan:

- **Moneda:** *Todas* o las monedas activas del catálogo (`PEN`, `USD`).
- **Tipo de comprobante:** *Todos* o cualquier tipo activo (`Factura`, `Recibo por honorarios`, `Boleta de venta`, `Nota de débito`, `Recibo por servicios públicos`).
- **Estado de pago:** *Todos*, *Pendiente*, *Parcial*, *Pagada* o *No aplica*.
- **Rangos de fechas:** *Emisión desde*, *Emisión hasta*, *Vencimiento desde* y *Vencimiento hasta*.

### 3.2 Columnas de la tabla y paginación

La tabla de obligaciones presenta desplazamiento horizontal en pantallas estrechas y muestra las siguientes columnas:

| Columna | Contenido mostrado |
|---|---|
| **Comprobante** | `serie-número` (o solo `número` si no tiene serie) y debajo la descripción del tipo de comprobante. |
| **Proveedor** | Nombre o razón social y debajo tipo y número de documento (`RUC` o `DNI`). |
| **Emisión** | Fecha de emisión en formato `DD/MM/AAAA`. |
| **Vencimiento** | Fecha de vencimiento en formato `DD/MM/AAAA`. |
| **Moneda** | Código de moneda (`PEN` o `USD`). |
| **Importe** | Importe alineado a la derecha con símbolo (`S/` o `$`), separador de miles y dos decimales exactos. |
| **Estado** | Etiqueta de estado (`Registrada` en verde o `Anulada` en gris); si la condición de vencimiento es `VENCIDA`, se añade la etiqueta `Vencida` en ámbar. |
| **Acciones** | Botones **Ver**, **Editar** y **Anular**. En obligaciones anuladas, **Editar** y **Anular** permanecen deshabilitados. |

- **Paginación:** muestra **8 registros por página**, el rango visible (por ejemplo, *«1–6 de 6 obligaciones»*), el indicador *«Página X de Y»* y los botones **Anterior** y **Siguiente**.
- **Estados especiales:** durante la consulta muestra *«Cargando obligaciones…»*; si no existen filas muestra *«No hay obligaciones para mostrar.»* (o *«No se encontraron obligaciones con los filtros aplicados.»* cuando hay filtros activos); ante fallos de conexión muestra el mensaje de error y el botón **Reintentar**.

---

## 4. Registro de una nueva obligación

Desde el listado, presione **Registrar obligación** (`#/obligaciones/registrar`). Los campos marcados con asterisco (`*`) son obligatorios.

### 4.1 Secciones y campos del formulario

1. **Proveedor y comprobante**
   - **Proveedor (`*`):** lista únicamente los proveedores con estado **Activo** (`A`). Al seleccionar un proveedor, se muestra debajo su tipo y número de documento de identidad.
   - **Tipo de comprobante (`*`):** tipos habilitados del catálogo.
   - **Serie:** su obligatoriedad se adapta dinámicamente al tipo elegido (`doc_req_ser`). Para tipos como *Factura (`01`)* o *Boleta de venta (`03`)* es obligatoria (`*`); para *Recibo por servicios públicos (`14`)* aparece como opcional y puede dejarse vacía. Al enviar se normaliza a mayúsculas y espacios simples (hasta 64 caracteres).
   - **Número (`*`):** texto de hasta 64 caracteres; conserva ceros iniciales y guiones (por ejemplo, `00001248`).
   - El sistema impide registrar dos obligaciones vigentes (`REGISTRADA`) con la misma combinación de proveedor, tipo de comprobante, serie normalizada y número.

2. **Fechas e importe**
   - **Fecha de emisión (`*`):** fecha válida (`AAAA-MM-DD`).
   - **Fecha de vencimiento (`*`):** fecha válida igual o posterior a la fecha de emisión.
   - **Moneda (`*`):** admite únicamente las monedas habilitadas `PEN` (Sol peruano) o `USD` (Dólar estadounidense).
   - **Importe (`*`):** valor decimal estrictamente mayor que cero, con hasta 12 dígitos enteros y 2 decimales (por ejemplo, `125.50`). Si se digita coma decimal, el cliente la normaliza a punto antes de validar.

3. **Concepto y referencia de compra**
   - **Concepto (opcional):** glosa comercial de hasta 500 caracteres.
   - **Referencia de compra (opcional):** código de orden de compra (`OC`, hasta 128 caracteres). Si la orden de compra existe en la integración configurada con Compras, el sistema verifica coincidencia de proveedor, moneda, estado no anulado y saldo disponible por facturar.

### 4.2 Idempotencia y confirmación

Al abrir la pantalla de registro, el navegador genera automáticamente un token único de solicitud (`obl_sol_cod`). Si ocurre un fallo temporal de red y el operador vuelve a presionar **Registrar obligación** sin salir del formulario, se reutiliza el mismo token para evitar duplicar el registro.

- Al pulsar **Registrar obligación**, si los datos son válidos, la obligación se crea con estado `REGISTRADA` y el sistema redirige a su vista de detalle (`#/obligaciones/{obl_cod}`).
- Si existen errores de validación, aparece el aviso superior *«Revise los campos marcados.»* y el mensaje específico debajo de cada campo afectado.
- El botón **Cancelar** regresa al listado sin guardar cambios.

---

## 5. Edición controlada de una obligación

Se accede pulsando **Editar** desde la fila del listado o desde la vista de detalle (`#/obligaciones/{obl_cod}/editar`). El título muestra **Editar obligación**.

### 5.1 Restricciones según estado y regla `RE_OblInmut`

| Condición | Comportamiento en el formulario |
|---|---|
| **Obligación `ANULADA`** | No permite editar. Muestra el mensaje *«La obligación está anulada.»* y el enlace **Ver obligación**. |
| **Campos económicos (`RE_OblInmut`)** | **Proveedor**, **Moneda** e **Importe** permanecen deshabilitados con la ayuda *«Dato económico inmutable (RE_OblInmut).»*. Para corregir un error económico se debe anular lógicamente la obligación y registrar una nueva. |
| **Con pagos vigentes (`PARCIAL` o `PAGADA`)** | Adicionalmente, se bloquean **Tipo de comprobante**, **Serie** y **Número** y se muestra el aviso *«El comprobante tiene pagos vigentes.»*. |

### 5.2 Campos editables y guardado

En una obligación `REGISTRADA` sin pagos vigentes pueden modificarse:

- **Tipo de comprobante**, **Serie** y **Número** (sujetos a validación de unicidad documental y serie obligatoria según tipo).
- **Fecha de emisión** y **Fecha de vencimiento** (manteniendo `vencimiento >= emisión`).
- **Concepto** y **Referencia de compra** (`OC`).

Al pulsar **Guardar cambios**, la aplicación envía únicamente los campos modificados (`PATCH`) y, tras guardar con éxito, redirige al detalle de la obligación. Si no hubo modificaciones respecto al registro original, regresa directamente al detalle sin enviar cambios innecesarios.

---

## 6. Detalle de obligación y anulación lógica

### 6.1 Consulta del detalle (`#/obligaciones/{obl_cod}`)

Al presionar **Ver** en la tabla, la cabecera presenta **Detalle de obligación**, el identificador `{comprobante} · {obl_cod}` y los botones **Editar** y **Anular obligación** (ambos deshabilitados si el estado es `ANULADA`).

La ficha se divide en secciones:

1. **Datos de la obligación:** incluye el badge de **Estado** (`Registrada` o `Anulada`), **Proveedor** (con tipo y número de documento), **Tipo de comprobante**, **Serie** (`—` si está vacía), **Número**, **Fecha de emisión**, **Fecha de vencimiento**, **Moneda**, **Importe**, **Referencia de compra** (lista de referencias asociadas o `—`), **Condición de vencimiento** (`Vigente`, `Vencida` o `No aplica`), **Estado de pago** (`Pendiente`, `Parcial`, `Pagada` o `No aplica`), **Saldo pendiente** y **Concepto**.
2. **Datos de registro:** muestra **Registrado por**, **Fecha de registro** (zona horaria `America/Lima`) y **Token de alta** (`obl_sol_cod`).
3. **Datos de anulación** *(visible únicamente cuando `obl_est` es `ANULADA`)*: muestra **Anulado por**, **Fecha de anulación** y **Motivo de anulación**. En estado `ANULADA`, el saldo pendiente es `0.00` y tanto la condición de vencimiento como el estado de pago muestran `No aplica`.

### 6.2 Confirmación de anulación lógica

Al pulsar **Anular** en el listado o **Anular obligación** en el detalle, se abre el diálogo modal **Confirmar anulación**:

1. Muestra el resumen de la obligación (**Proveedor**, **Comprobante**, **Importe** y el cambio **Registrada → Anulada**).
2. Advierte explícitamente que **el registro no se eliminará**, sino que cambiará su estado a «Anulada», seguirá disponible para consulta y no podrá editarse ni revertirse.
3. Exige ingresar el **Motivo de anulación** con una longitud entre **10 y 500 caracteres** (el campo muestra un contador en tiempo real).
4. Al confirmar, si la obligación tiene pagos vigentes o ya fue anulada previamente, el modal muestra el mensaje de rechazo devuelto por el servidor sin cerrar el diálogo. Si procede, el estado cambia a `ANULADA`, el saldo pasa a `0.00` y se libera la clave documental para registrar un nuevo comprobante corregido.

---

## 7. Gestión del maestro local de proveedores

Desde el menú lateral **Proveedores** (`#/proveedores`) se administra el catálogo local `F1M_PROVEEDOR`.

### 7.1 Consulta y filtros

- **Buscar proveedor:** búsqueda por nombre, RUC o DNI (y código interno desde API).
- **Estado:** filtro por *Todos los estados*, *Activos* (`A`), *Inactivos* (`I`) o *Reservados* (`*`).
- **Tabla de proveedores:** columnas **Código** (`PRV-NNNN`), **Proveedor**, **Documento** (`RUC` / `DNI` + número), **Estado** y **Acciones** (**Editar**, **Inactivar** / **Activar**).

### 7.2 Alta, edición e inactivación

Al presionar **Registrar proveedor** (o **Editar** en una fila) se despliega el formulario con los campos obligatorios:

| Campo | Reglas de captura |
|---|---|
| **Tipo de documento** | `6` (**RUC**) o `1` (**DNI**). Si un registro previo tuviera otro código, se conserva disponible al editar. |
| **Número de documento** | Para **RUC**: exactamente **11 dígitos** numéricos. Para **DNI**: exactamente **8 dígitos** numéricos. Conserva ceros iniciales. No puede repetirse la pareja `(tipo, número)`. |
| **Razón social o nombre** | Texto obligatorio de hasta 200 caracteres. |
| **Estado** | **Activo** (`A`) o **Inactivo** (`I`). |

La acción rápida **Inactivar** / **Activar** cambia el estado de habilitación del proveedor. Conforme a la regla `RE_PrvEst`, inactivar un proveedor impide seleccionarlo en nuevas obligaciones, pero **no invalida ni oculta sus obligaciones históricas**.

---

## 8. Mensajes de error frecuentes y resolución

Todas las respuestas de error del backend utilizan la estructura JSON `{"codigo": "...", "mensaje": "...", "errores": {...}}`, que la interfaz presenta en el banner superior o debajo del campo afectado.

| Código (`codigo`) | HTTP | Causa habitual | Qué hacer |
|---|---:|---|---|
| `ERROR_VALIDACION` | `400` | Datos de entrada inválidos: importe `<= 0` o con más de 2 decimales, vencimiento anterior a emisión, serie omitida en tipo que la exige, proveedor/tipo/moneda inactivos, motivo de anulación `< 10` caracteres, RUC/DNI con longitud incorrecta o intento de editar campo económico (`RE_OblInmut`). | Revisar los mensajes marcados debajo de cada campo y corregir el valor antes de reenviar. |
| `COMPROBANTE_DUPLICADO` | `409` | Ya existe una obligación en estado `REGISTRADA` para el mismo `(proveedor, tipo_comprobante, serie_normalizada, numero_normalizado)`. | Buscar la obligación existente en el listado. Si el comprobante previo tuvo un error económico, anularlo lógicamente antes de registrar el correcto. |
| `CONFLICTO_IDEMPOTENCIA` | `409` | El token `obl_sol_cod` (o cabecera `Idempotency-Key`) ya fue usado para registrar otra obligación con datos distintos. | Abrir un formulario nuevo desde **Registrar obligación** para generar un nuevo token si se trata de una obligación distinta. |
| `ESTADO_INVALIDO` | `409` | Intento de editar o volver a anular una obligación `ANULADA`, o intento de anular o modificar el comprobante de una obligación con pagos vigentes. | Verificar el estado en la vista de detalle. Las obligaciones `ANULADA` son de solo lectura; las que tienen pagos vigentes requieren reverso previo (incremento futuro). |
| `PROVEEDOR_DUPLICADO` | `409` | Ya existe un proveedor registrado con el mismo par `(prv_doc_tip, prv_doc_num)`. | Buscar el proveedor existente en `#/proveedores` por su RUC o DNI en lugar de crear uno nuevo. |
| `ORDEN_COMPRA_ANULADA` | `409` | La referencia `OC` indicada corresponde a una orden de compra anulada en Compras. | Verificar el código de orden de compra o coordinar con el área de Compras antes de registrar la obligación. |
| `MONEDA_OC_NO_COINCIDE` | `409` | La moneda de la obligación difiere de la moneda autorizada en la orden de compra referenciada. | Corregir la moneda de la obligación o revisar la orden de compra asociada. |
| `PROVEEDOR_OC_NO_COINCIDE` | `409` | El documento de identidad del proveedor seleccionado no coincide con el proveedor de la orden de compra referenciada. | Seleccionar el proveedor correcto o validar el código de `OC` ingresado. |
| `SALDO_OC_EXCEDIDO` | `409` | El importe ingresado supera el saldo disponible por facturar de la orden de compra (`errores.saldo_disponible`). | Ajustar el importe al saldo disponible informado o verificar obligaciones previas asociadas a esa `OC`. |
| `NO_ENCONTRADO` | `404` | El código de obligación o proveedor indicado en la ruta no existe. | Regresar al listado mediante **← Volver al listado** y verificar el código. |
| `METODO_NO_PERMITIDO` | `405` | Intento de usar `DELETE` sobre el recurso de obligaciones (la eliminación física está deshabilitada). | Utilizar la acción **Anular** desde la interfaz o `POST /api/obligaciones/{obl_cod}/anular/`. |
| `INTEGRACION_NO_DISPONIBLE` | `502` | El adaptador de integración con Compras falló al comunicarse o devolvió un formato inválido. | Reintentar la operación y verificar el estado del servicio de Compras o la configuración `INTEGRACION_COMPRAS_MODO`. |
| `BASE_DATOS_NO_DISPONIBLE` | `503` | El backend no logra ejecutar la verificación contra PostgreSQL. | Comprobar que PostgreSQL esté activo y que las credenciales en `backend/.env` sean válidas. |
| `ERROR_RED` *(cliente)* | `0` | *«No se pudo conectar con el servidor.»* El navegador no alcanza la URL configurada en `VITE_API_URL`. | Verificar que el servidor Django esté ejecutándose en el puerto esperado (`8000`) y pulsar **Reintentar**. |
