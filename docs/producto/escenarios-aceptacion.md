# Escenarios de Aceptación — HU-01

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Fernando Rafael Solsol Choque (`Fernando-Solsol`) — Product Owner  
**Fuente normativa:** [Criterios oficiales CA-01..CA-08](../desarrollo/producto.md) y [Reglas del diccionario de datos](../diccionario/DICCIONARIO%20DE%20DATOS%20-%20Reglas.csv)

Este documento traduce los criterios de aceptación oficiales de **HU-01** a escenarios verificables en formato Gherkin en español, preservando la distinción entre el estado persistido de la obligación (`REGISTRADA` / `ANULADA`), la condición calculada de vencimiento (`VIGENTE` / `VENCIDA` / `NO_APLICA`) y el estado derivado de pago (`PENDIENTE` / `PARCIAL` / `PAGADA` / `NO_APLICA`).

---

## CA-01 — Registro de obligaciones

```gherkin
Característica: Registro controlado de obligaciones con proveedores (CA-01)
  Como usuario de Cuentas por Pagar
  Quiero registrar obligaciones respaldadas por un comprobante válido
  Para mantener el control exacto de las deudas contraídas con proveedores

  Antecedentes:
    Dado que existen en el catálogo monedas habilitadas "PEN" y "USD" (RE_MonPEN)
    Y existen tipos de comprobante activos como "01" (Factura, requiere serie) y "14" (Recibo por Servicios Públicos, no requiere serie)
    Y existe un proveedor activo en el maestro local

  Escenario: Registro válido en soles con comprobante que requiere serie
    Dado que el proveedor tiene estado "A" (Activo)
    Y el tipo de comprobante "01" está activo con indicador de serie obligatoria
    Cuando registro una obligación con serie "F001", número "00001248", fecha de emisión "2026-11-15", fecha de vencimiento "2026-12-20", moneda "PEN", importe "12450.00" y un token de alta único
    Entonces el sistema acepta el registro con estado persistido "REGISTRADA"
    Y el saldo inicial disponible equivale al importe "12450.00" (RE_OblEstDer)
    Y el sistema conserva los ceros iniciales del número "00001248" (RE_DocNumCan)
    Y registra el actor e instante de creación en auditoría (RE_OblActor)

  Escenario: Registro válido en dólares con tipo de comprobante que no requiere serie
    Dado que el proveedor tiene estado "A" (Activo)
    Y el tipo de comprobante "14" está activo sin requerimiento de serie
    Cuando registro una obligación en moneda "USD" con serie vacía, número "00099120", fecha de emisión "2026-11-22", fecha de vencimiento "2026-12-18" e importe "640.50"
    Entonces el sistema acepta el registro conservando la serie vacía (RE_TipDocAct, RE_DocSerCan)
    Y mantiene la moneda "USD" sin aplicar conversión cambiaria interna (RE_MonPEN)

  Escenario: Registro con fecha de vencimiento igual a la fecha de emisión
    Cuando registro una obligación válida cuya fecha de vencimiento es igual a la fecha de emisión
    Entonces el sistema acepta el registro cumpliendo la regla RE_OblVenVal

  Escenario: Rechazo por importe cero o negativo
    Cuando intento registrar una obligación con importe "0.00" o "-50.00"
    Entonces el sistema rechaza la operación (RE_OblImpPos)
    Y no persiste ninguna obligación en la base de datos

  Escenario: Rechazo por fecha de vencimiento anterior a la fecha de emisión
    Cuando intento registrar una obligación con fecha de emisión "2026-11-20" y fecha de vencimiento "2026-11-19"
    Entonces el sistema rechaza la operación indicando que el vencimiento no puede preceder a la emisión (RE_OblVenVal)

  Escenario: Rechazo por serie omitida cuando el tipo de comprobante la exige
    Dado que el tipo de comprobante "01" tiene indicador de serie obligatoria activado
    Cuando intento registrar una obligación de tipo "01" con serie vacía
    Entonces el sistema rechaza el registro exigiendo la serie del comprobante (RE_TipDocAct)

  Escenario: Rechazo por proveedor, tipo de comprobante o moneda inactivos
    Cuando intento registrar una obligación con un proveedor inactivo ("I"), un tipo de comprobante inactivo ("I") o una moneda distinta de "PEN" y "USD" o inactiva
    Entonces el sistema rechaza el registro señalando el dato referencial inválido (RE_TipDocAct, RE_MonPEN)
```

---

## CA-02 — Control de duplicidad documental

```gherkin
Característica: Control de unicidad documental en obligaciones vigentes (CA-02)
  Como usuario de Cuentas por Pagar
  Quiero evitar el registro duplicado de un mismo comprobante vigente
  Para impedir pagos dobles o deudas duplicadas por el mismo documento

  Escenario: Rechazo de comprobante duplicado con normalización de serie
    Dado que existe una obligación en estado "REGISTRADA" para el proveedor "PRV-001", tipo "01", serie "F001" y número "00001248"
    Cuando intento registrar con un token nuevo otra obligación para el mismo proveedor "PRV-001", tipo "01", serie " f001 " y número "00001248"
    Entonces el sistema normaliza la serie a "F001" (RE_DocSerCan)
    Y rechaza la solicitud por conflicto de duplicidad documental (RE_OblKDoc)
    Y conserva únicamente la obligación vigente original

  Escenario: Reingreso permitido tras anulación lógica del comprobante previo
    Dado que existe una obligación en estado "ANULADA" para el proveedor "PRV-002", tipo "01", serie "F002" y número "00000812"
    Cuando registro con un nuevo token de alta una obligación para el proveedor "PRV-002", tipo "01", serie "F002" y número "00000812"
    Entonces el sistema permite crear la nueva obligación en estado "REGISTRADA" (RE_OblKDoc)
    Y le asigna un código de obligación distinto al registro anulado
    Y conserva íntegro el registro anulado previo con su motivo, actor e instante para auditoría

  Escenario: Mismo número y serie permitido entre proveedores o tipos de comprobante distintos
    Dado que existe una obligación "REGISTRADA" para el proveedor "PRV-001", tipo "01", serie "F001" y número "00000100"
    Cuando registro una obligación con serie "F001" y número "00000100" para el proveedor "PRV-002" o bajo el tipo de comprobante "03"
    Entonces el sistema acepta el registro porque la tupla documental es distinta
```

---

## CA-03 — Idempotencia de alta

```gherkin
Característica: Idempotencia en el registro de obligaciones (CA-03)
  Como usuario u operador de Cuentas por Pagar
  Quiero que el reenvío de una misma solicitud de alta no genere registros duplicados
  Para garantizar seguridad ante reintentos de red o dobles envíos del formulario

  Escenario: Reenvío idéntico con el mismo token de solicitud
    Dado que se registró una obligación con el token de alta "tok-alta-001" y un conjunto determinado de datos
    Cuando se reenvía la solicitud de registro con el mismo token "tok-alta-001" y los mismos datos normalizados
    Entonces el sistema devuelve la obligación existente sin crear una segunda fila (RE_OblAltaIdem)
    Y mantiene inalterado el código de obligación asignado inicialmente

  Escenario: Rechazo por conflicto cuando el mismo token se reutiliza con datos distintos
    Dado que existe una obligación registrada con el token de alta "tok-alta-001" por importe "500.00"
    Cuando se envía otra solicitud de registro con el mismo token "tok-alta-001" pero modificando el importe, el proveedor o el número de comprobante
    Entonces el sistema rechaza la solicitud con error de conflicto por idempotencia (409)
    Y conserva intacta la obligación originalmente creada

  Escenario: Rechazo cuando falta el token de alta
    Cuando intento registrar una obligación sin proporcionar un token de solicitud válido
    Entonces el sistema rechaza la operación indicando que el identificador de solicitud es obligatorio

  Escenario: El token de alta no sustituye la unicidad documental
    Dado que existe una obligación vigente para un comprobante
    Cuando se envía un token de alta distinto para el mismo comprobante vigente
    Entonces prevalece la regla de unicidad documental (RE_OblKDoc) y el alta se rechaza por duplicidad
```

---

## CA-04 — Consulta y filtrado del listado

```gherkin
Característica: Consulta, búsqueda y filtrado de obligaciones (CA-04)
  Como usuario de Cuentas por Pagar
  Quiero buscar y filtrar las obligaciones por sus datos comerciales y estados
  Para localizar comprobantes pendientes, vencidos o anulados con rapidez

  Escenario: Búsqueda textual por proveedor, documento de identidad y comprobante
    Dado que existen obligaciones registradas de distintos proveedores
    Cuando busco por nombre del proveedor, número de RUC o DNI, número de comprobante, serie y número o referencia de compra
    Entonces el listado muestra únicamente las obligaciones que coinciden con el criterio buscado

  Escenario: Filtrado por estado de obligación y condición de vencimiento
    Dado que existen obligaciones registradas vigentes, registradas con fecha de vencimiento vencida y obligaciones anuladas
    Cuando filtro por estado "REGISTRADA" y condición de vencimiento "VENCIDA"
    Entonces el listado muestra solo las obligaciones "REGISTRADA" cuya fecha de vencimiento es anterior a la fecha actual
    Y cuando filtro por estado "ANULADA" se muestran únicamente las obligaciones anuladas con condición "NO_APLICA"

  Escenario: Filtrado por moneda, tipo de comprobante, estado de pago y rango de fechas
    Cuando aplico filtros combinados por moneda ("PEN" o "USD"), tipo de comprobante, estado de pago ("PENDIENTE", "PARCIAL", "PAGADA", "NO_APLICA") y rango de fechas de emisión o vencimiento
    Entonces el listado devuelve los registros que cumplen todas las condiciones seleccionadas
    Y mantiene la paginación consistente sobre el total de coincidencias
```

---

## CA-05 — Detalle de obligación

```gherkin
Característica: Consulta del detalle completo de una obligación (CA-05)
  Como usuario de Cuentas por Pagar
  Quiero visualizar toda la información comercial, financiera y de auditoría de una obligación
  Para verificar su respaldo documental y su historial completo

  Escenario: Detalle de una obligación en estado REGISTRADA
    Dado que existe una obligación en estado "REGISTRADA" con importe "12450.00" y una referencia de compra "OC-2026-0142"
    Cuando consulto el detalle de la obligación
    Entonces visualizo los datos del comprobante, el proveedor con su tipo y número de documento, las fechas, la moneda y el concepto
    Y visualizo el importe, el total pagado y el saldo pendiente en formato decimal exacto con dos decimales (RE_OblEstDer)
    Y visualizo la condición de vencimiento ("VIGENTE" o "VENCIDA") y el estado de pago derivado ("PENDIENTE", "PARCIAL" o "PAGADA")
    Y visualizo las referencias de compra asociadas (F1T_REF_COMPRA) y los datos de auditoría de registro (actor, instante y token)

  Escenario: Detalle de una obligación en estado ANULADA
    Dado que existe una obligación en estado "ANULADA"
    Cuando consulto el detalle de la obligación
    Entonces visualizo el estado "ANULADA", condición de vencimiento "NO_APLICA", estado de pago "NO_APLICA" y saldo "0.00" (RE_OblEstDer)
    Y visualizo el bloque de auditoría de anulación con el motivo, el actor e instante en que fue anulada (RE_OblAnuCoh)
```

---

## CA-06 — Modificación controlada

```gherkin
Característica: Modificación controlada de obligaciones (CA-06)
  Como usuario de Cuentas por Pagar
  Quiero corregir datos operativos de una obligación registrada sin comprometer su integridad económica
  Para subsanar errores menores de fechas, concepto o referencia sin romper la trazabilidad

  Escenario: Edición permitida de fechas, concepto y referencia de compra en estado REGISTRADA
    Dado que existe una obligación en estado "REGISTRADA"
    Cuando actualizo la fecha de vencimiento (siempre igual o posterior a la emisión), el concepto y la referencia de compra
    Entonces el sistema guarda los cambios y mantiene sin alteraciones el proveedor, la moneda y el importe

  Escenario: Rechazo por intento de modificar datos económicos inmutables
    Dado que existe una obligación en estado "REGISTRADA"
    Cuando intento cambiar el proveedor, la moneda o el importe
    Entonces el sistema rechaza la modificación aplicando la regla de inmutabilidad RE_OblInmut
    Y exige anular lógicamente y volver a registrar la obligación si existiera un error económico

  Escenario: Bloqueo de cambios documentales cuando existen pagos vigentes
    Dado que existe una obligación en estado "REGISTRADA" con al menos un pago efectivo sin reverso
    Cuando intento modificar el tipo de comprobante, la serie o el número
    Entonces el sistema rechaza el cambio documental por existir pagos vigentes vinculados

  Escenario: Rechazo total de modificación sobre una obligación ANULADA
    Dado que existe una obligación en estado "ANULADA"
    Cuando intento editar cualquier campo de la obligación
    Entonces el sistema rechaza la operación por conflicto de estado (409)
```

---

## CA-07 — Anulación lógica

```gherkin
Característica: Anulación lógica irreversible de obligaciones (CA-07)
  Como usuario de Cuentas por Pagar
  Quiero anular lógicamente una obligación errónea conservando su historial
  Para garantizar auditoría completa y liberar la clave documental sin borrar filas

  Escenario: Anulación lógica exitosa con motivo válido
    Dado que existe una obligación en estado "REGISTRADA" sin pagos vigentes
    Cuando solicito su anulación indicando un motivo de al menos 10 caracteres (hasta 500 caracteres)
    Entonces el registro cambia su estado persistido a "ANULADA" (RE_OblEstVal)
    Y registra el motivo, el actor e instante de anulación en auditoría (RE_OblAnuCoh)
    Y su saldo pendiente pasa a ser "0.00" con condición de vencimiento y estado de pago en "NO_APLICA" (RE_OblEstDer)
    Y el registro continúa visible para consulta en el historial

  Escenario: Prohibición de eliminación física
    Cuando se solicita eliminar físicamente una obligación mediante operación de borrado (DELETE)
    Entonces el sistema rechaza la petición (405) y preserva la fila en la base de datos

  Escenario: Rechazo por motivo vacío o insuficiente
    Dado que existe una obligación en estado "REGISTRADA" sin pagos vigentes
    Cuando intento anularla sin motivo, solo con espacios o con menos de 10 caracteres
    Entonces el sistema rechaza la anulación exigiendo un motivo no trivial

  Escenario: Rechazo cuando existen pagos vigentes sin reverso
    Dado que existe una obligación en estado "REGISTRADA" con pagos efectivos no revertidos
    Cuando intento anularla
    Entonces el sistema rechaza la anulación por conflicto de estado hasta que se reviertan sus pagos vigentes

  Escenario: Rechazo al intentar volver a anular o reactivar una obligación ANULADA
    Dado que existe una obligación en estado "ANULADA"
    Cuando intento anularla nuevamente o reactivarla
    Entonces el sistema rechaza la operación manteniendo la irreversibilidad de la anulación lógica
```

---

## CA-08 — Datos referenciales

```gherkin
Característica: Administración de datos referenciales y maestro local de proveedores (CA-08)
  Como usuario de Cuentas por Pagar
  Quiero administrar el maestro local de proveedores y consultar los catálogos habilitados
  Para registrar obligaciones sobre datos referenciales consistentes sin perder historial

  Escenario: Alta de proveedor con RUC o DNI válido conservando ceros iniciales
    Cuando registro un proveedor con tipo "6" (RUC) de 11 dígitos o tipo "1" (DNI) de 8 dígitos incluyendo ceros iniciales
    Entonces el sistema crea el proveedor con estado "A" (Activo) y conserva exactamente los ceros iniciales del número de documento (RE_PrvIdUni)

  Escenario: Rechazo de proveedor con identidad duplicada o formato inválido
    Dado que existe un proveedor con tipo "6" y número "20900123451"
    Cuando intento registrar o editar otro proveedor con el mismo par (tipo, número) o con longitud de RUC/DNI incorrecta
    Entonces el sistema rechaza la operación protegiendo la unicidad de identidad documental (RE_PrvIdUni, RE_PrvIdent)

  Escenario: Inactivación de un proveedor con obligaciones históricas
    Dado que un proveedor "PRV-006" tiene obligaciones previamente registradas
    Cuando el proveedor pasa a estado "I" (Inactivo)
    Entonces sus obligaciones previas permanecen intactas y consultables (RE_PrvEst)
    Y el sistema impide registrar nuevas obligaciones para ese proveedor mientras siga inactivo

  Escenario: Consulta de catálogos SUNAT habilitados
    Cuando consulto los catálogos locales F1Z_TIPO_COMPROBANTE y F1Z_MONEDA
    Entonces el sistema expone las entradas habilitadas ("A") incluyendo si el tipo de comprobante requiere serie (DocReqSer) y las monedas habilitadas ("PEN" y "USD")
```
