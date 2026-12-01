# Glosario Funcional — Cuentas por Pagar

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Fernando Rafael Solsol Choque (`Fernando-Solsol`) — Product Owner  
**Referencias:** [Criterios oficiales HU-01](../desarrollo/producto.md) y [Diccionario de datos](../diccionario/README.md)

Este glosario unifica el vocabulario funcional del módulo para evitar ambigüedades entre producto, diccionario de datos, desarrollo y pruebas. Se indica explícitamente qué conceptos forman parte de **HU-01** y cuáles quedan reservados para incrementos posteriores.

---

## Términos del módulo

| Término | Definición funcional | Ámbito |
|---|---|---|
| **Obligación (`F1T_OBLIGACION`)** | Deuda u obligación de pago que la empresa contrae frente a un proveedor, sustentada por un comprobante con importe exacto y fecha de vencimiento. | Implementado en HU-01 |
| **Proveedor (`F1M_PROVEEDOR`)** | Persona natural o jurídica registrada en el maestro local a favor de quien se reconoce la obligación. Se identifica de forma única por `(PrvDocTip, PrvDocNum)`. | Implementado en HU-01 |
| **Comprobante sustentatorio** | Documento comercial que respalda la obligación (Factura, Recibo por Honorarios, Boleta de Venta, Nota de Débito, Recibo por Servicios Públicos, entre otros de `F1Z_TIPO_COMPROBANTE`). | Implementado en HU-01 |
| **Serie canónica (`OblDocSer`)** | Prefijo del comprobante normalizado a mayúsculas y espacios simples. Es obligatoria cuando `DocReqSer = TRUE` y puede quedar vacía cuando `DocReqSer = FALSE`. | Implementado en HU-01 |
| **Número canónico (`OblDocNum`)** | Correlativo textual del comprobante que conserva ceros a la izquierda y guiones significativos (`RE_DocNumCan`). | Implementado en HU-01 |
| **Clave documental** | Tupla `(PrvCod, DocTipCod, OblDocSer, OblDocNum)` que identifica de manera única un comprobante entre obligaciones en estado `REGISTRADA` (`RE_OblKDoc`). | Implementado en HU-01 |
| **Token de alta / Clave de idempotencia (`OblSolCod`)** | Identificador único de solicitud de registro que evita crear obligaciones duplicadas ante reintentos de red o doble envío (`RE_OblAltaIdem`). | Implementado en HU-01 |
| **Estado de la obligación (`OblEst`)** | Estado persistido en base de datos. Admite únicamente `REGISTRADA` y `ANULADA` (`RE_OblEstVal`). | Implementado en HU-01 |
| **Condición de vencimiento** | Atributo calculado dinámicamente en la consulta según la fecha actual: `VIGENTE` (vencimiento mayor o igual a hoy), `VENCIDA` (vencimiento anterior a hoy) si está `REGISTRADA`, o `NO_APLICA` si está `ANULADA`. | Implementado en HU-01 |
| **Estado de pago** | Atributo derivado de los pagos efectivos sin reverso: `PENDIENTE` (pagado igual a `0.00`), `PARCIAL` (pagado mayor a `0.00` y menor al importe), `PAGADA` (pagado igual al importe) cuando está `REGISTRADA`, y `NO_APLICA` cuando está `ANULADA`. | Implementado en HU-01 (derivado; registro de pagos fuera de HU-01) |
| **Saldo pendiente** | Diferencia exacta entre el importe de la obligación (`OblImp`) y la suma de pagos efectivos no revertidos. No se almacena en columna física (`RE_OblEstDer`). Para obligaciones `ANULADA` vale `"0.00"`. | Implementado en HU-01 |
| **Datos económicos inmutables (`RE_OblInmut`)** | Conjunto de atributos que no pueden modificarse tras el registro: proveedor, moneda e importe (`OblImp`). Su corrección exige anular lógicamente y registrar una nueva obligación. | Implementado en HU-01 |
| **Anulación lógica** | Cambio irreversible del estado de la obligación de `REGISTRADA` a `ANULADA` sin eliminar la fila física, exigiendo motivo no trivial, actor e instante (`RE_OblAnuCoh`) y liberando la clave documental para un nuevo registro. | Implementado en HU-01 |
| **Referencia a Compras (`F1T_REF_COMPRA`)** | Identificador externo de un documento del módulo de Compras (`OC`, `OC_LINEA`, `RECEPCION`, `RECEPCION_LINEA`, `CONFORMIDAD`) asociado a una obligación sin almacenar cantidades. | Implementado como referencia en HU-01 (validación completa pendiente de contrato bilateral) |
| **Catálogos SUNAT (`F1Z_*`)** | Tablas referenciales locales para tipos de comprobante, monedas (`PEN`, `USD`), medios de pago y bancos, con control de vigencia mediante `EstReg` (`A`, `I`, `*`). | Tipos y monedas activos en HU-01; medios y bancos preparados para pagos |
| **Pago efectivo (`F1T_PAGO`)** | Desembolso registrado contra una única obligación que no ha sido objeto de reverso. | Reservado para incremento de pagos (fuera de HU-01) |
| **Reverso de pago (`F1T_REVERSO_PAGO`)** | Operación correctiva que neutraliza íntegramente un pago previo conservando su registro y excluyéndolo del cálculo de saldo (`RE_RevUnico`, `RE_RevEfect`). | Reservado para incremento de pagos/reversos (fuera de HU-01) |
