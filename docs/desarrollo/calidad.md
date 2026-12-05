# Calidad — Casos de Prueba, Ejecución y Defectos (T-08 / T-20)

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Flor de Liz Velazque Quispe (`Deliz23`) — QA / Tester  
**Tareas asociadas:** [T-08 (#9)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/9), [T-20 (#21)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/21)

## 1. Responsabilidad y alcance

Diseñar los casos y datos reproducibles de prueba trazados a los criterios de aceptación de [T-02](producto.md), verificar reglas de negocio, restricciones en PostgreSQL, idempotencia, anulación lógica, interfaz Frontend integrada y escenarios simulados de facturación parcial contra Compras, registrando únicamente defectos reales observados y resultados efectivamente ejecutados.

## 2. Implementación actual

### 2.1 Matriz de aceptación ejecutada (T-20)

| Caso | Criterio | Escenario y entrada | Resultado observado |
|---|---|---|---|
| `CP-01` | `CA-01` | Alta en `PEN` con factura, serie `F001`, vencimiento igual a emisión e importe positivo. | `201`, estado `REGISTRADA`, importe y saldo `"125.50"`. |
| `CP-02` | `CA-01` | Alta en `USD` de recibo de servicios con serie vacía. | `201`, moneda `USD` y serie vacía también en PostgreSQL. |
| `CP-03` | `CA-01` | Importes `0.00` y `-50.00`. Alta directa con `1.234`, `1000000000000.00`, `NaN` e `Infinity`. | `400` para los importes no positivos y rechazo de `ck_obligacion_importe_positivo` al escribir por ORM. El servicio rechazó los cuatro importes incompatibles antes de persistir. |
| `CP-04` | `CA-01` | Vencimiento anterior a emisión. | `400` y rechazo por `ck_obligacion_vencimiento_valido` al escribir por ORM. |
| `CP-05` | `CA-01` | Proveedor, tipo o moneda inactivos, y factura con serie vacía. | `400` en los cuatro escenarios, con error en el campo correspondiente. |
| `CP-06` | `CA-02` | Mismo comprobante registrado, con `" f001 "` frente a `"F001"`. | `409 COMPROBANTE_DUPLICADO`. La escritura directa con la clave normalizada violó `uq_obligacion_comprobante_vigente`. |
| `CP-07` | `CA-02` | Reingreso del comprobante con un token nuevo tras anular. | `201` con un código distinto. El detalle de la obligación anulada conservó sus datos de anulación. |
| `CP-08` | `CA-03` | Reenvío con el mismo `obl_sol_cod` y datos idénticos. | `200`, misma respuesta de alta y una sola obligación en PostgreSQL. |
| `CP-09` | `CA-03` | Mismo `obl_sol_cod` con cambio de importe, proveedor o número. | `409 CONFLICTO_IDEMPOTENCIA` en los tres intentos. Se conservó el registro original. |
| `CP-10` | `CA-04` | Nombre, RUC, número, referencia y `F001-00001248`, con filtros de estado, vencimiento, pago, moneda, tipo y fechas. | El comprobante completo devolvió únicamente `OBL-2026-0001`. Dos referencias coincidentes y un pago revertido conservaron el total pagado `"10.25"` y el saldo `"12439.75"`. La obligación vencida y la anulada aparecieron en sus filtros respectivos. |
| `CP-11` | `CA-05` | Detalle de una obligación vigente y una anulada del SQL de prueba. | `200` en ambos casos. La vigente devolvió saldo `"12450.00"` y referencia `OC-2026-0142`. La anulada devolvió saldo `"0.00"`, motivo, actor e instante. |
| `CP-12` | `CA-06` | `PATCH` de vencimiento, concepto y referencia de compra. | `200`. Se recuperaron los cambios desde el detalle y se conservaron los datos económicos y documentales. |
| `CP-13` | `CA-06` | Cambio de proveedor, moneda o importe de una registrada y edición posterior a la anulación. | `400` con `RE_OblInmut` para cada campo económico y `409 ESTADO_INVALIDO` para la edición de la anulada. |
| `CP-14` | `CA-07` | `DELETE`, anulación válida y coherencia de estado y auditoría en PostgreSQL. | `DELETE` devolvió `405`. La anulación devolvió `200`, auditoría y saldo `"0.00"`. PostgreSQL rechazó estados y datos de auditoría incoherentes. |
| `CP-15` | `CA-07` | Motivo omitido, en blanco o corto, reanulación y anulación con pago vigente. | `400` por motivo y `409 ESTADO_INVALIDO` por reanulación o pago vigente. El pago también bloqueó la edición del comprobante. |
| `CP-16` | `CA-08` | Alta y edición con RUC/DNI inválido o duplicado, e inactivación de un proveedor con obligaciones. | `400` por formato y `409 PROVEEDOR_DUPLICADO` por identidad repetida. PostgreSQL aplicó `uq_proveedor_identidad`. La obligación histórica siguió disponible. |
| `CP-17` | `CA-01`..`CA-07` | Listado, alta, edición, detalle, anulación y estados de carga, vacío y error. | `pytest` verificó el contrato mediante HTTP. Chrome automatizado contra Django y PostgreSQL de pruebas confirmó búsqueda, alta `201`, edición y anulación `200`, auditoría, saldo `"0.00"` y recuperación de la interfaz tras un `503` inducido. |
| `CP-18` | Integración | Dos facturas de `S/ 500.00` y una de `S/ 100.00` sobre `OC-2026-1000`. | Dos altas `201`, acumulado `S/ 1 000.00`. La tercera devolvió `409 SALDO_OC_EXCEDIDO` con saldo `"0.00"`. |
| `CP-19` | Integración | Dos facturas concurrentes de `S/ 600.00` sobre `OC-2026-1000` desde dos sesiones PostgreSQL. | Una alta `201` y un `409 SALDO_OC_EXCEDIDO` con saldo `"400.00"`. Acumulado final `S/ 600.00`. |
| `CP-20` | Integración | `compra.registrada` y `compra.anulada`, reenvío de ambos y fallo de transporte HTTP simulado. | Primera entrega `201` y reenvío `200` para ambos eventos. La OC anulada bloqueó el alta con `409 ORDEN_COMPRA_ANULADA`. El adaptador tradujo el fallo a `502 INTEGRACION_NO_DISPONIBLE`. |

La ejecución íntegra de `database/02_datos_prueba.sql` sobre PostgreSQL `19.0` con la migración `0004_integracion_compras` cargó 6 tipos de comprobante, 3 monedas, 6 proveedores (5 activos y 1 inactivo), 6 obligaciones (4 vigentes al corte del `2026-12-04`, 1 vencida y 1 anulada, con registros en USD y sin serie) y 2 referencias de compra. La segunda ejecución conservó todas las filas y sus valores en las tablas cargadas, incluidos los medios de pago y los bancos.

### 2.2 Defectos reales detectados y corregidos

| Defecto | Evidencia previa a la corrección | Corrección verificada |
|---|---|---|
| `DEF-01` | `GET /api/obligaciones/?q=F001-00001248` devolvió cero filas pese a que el comprobante existía en el SQL de prueba y coincidía con el texto presentado por la tabla. | La consulta incorporó la representación `serie-número`, o solo el número cuando la serie está vacía. `CP-10` obtuvo la fila esperada y verificó su combinación con los demás filtros. |
| `DEF-02` | El servicio `registrar_obligacion` aceptó `Decimal("1.234")` en el alta directa pese a que `obl_imp` admite dos decimales. La prueba previa falló porque no se produjo el error de validación. | El servicio valida precisión, escala y valor antes de calcular la huella y persistir. `CP-03` comprobó el rechazo de `1.234`, un desborde de la parte entera y valores no finitos. |

## 3. Componentes y archivos relevantes

| Archivo | Propósito |
|---|---|
| `database/02_datos_prueba.sql` | Conjunto reproducible de catálogos, proveedores, obligaciones y referencias de prueba. |
| `backend/cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py` | Carga del SQL en PostgreSQL y pruebas de aceptación `CP-01` a `CP-20`. |
| `pruebas/README.md` | Índice del espacio de QA del módulo. |
| `docs/desarrollo/calidad.md` | Matriz de casos, registro de defectos reales y evidencia de ejecución. |

## 4. Consideraciones para la integración

- `CP-18` y `CP-19` usan `ComprasSimuladoAdapter`. `CP-20` envía eventos al endpoint de Django y simula un fallo de transporte del adaptador HTTP. La verificación de los servicios definitivos de Compras y Control de Activos corresponde al entorno integrado.

## 5. Verificaciones realizadas

| Comando | Código de salida | Resultado de la ejecución |
|---|---:|---|
| `.\.venv\Scripts\python.exe -m pytest -v` desde `backend/` | 0 | `collecting ... collected 134 items`. Resumen `134 passed in 39.77s`. El archivo de aceptación aportó 26 pruebas, contando las parametrizaciones y la carga SQL idempotente. |
| `backend\.venv\Scripts\python.exe backend\manage.py spectacular --file backend\openapi.yaml --validate --fail-on-warn` desde la raíz | 0 | Sin salida ni advertencias. El YAML generado tenía el mismo texto con finales LF. Se conservaron los finales CRLF originales y el SHA-256 inicial `6586560ab07b3f77798fe1d817a3bbe96656272cfdd91fa551ee78777f21aa72`. |
| `npx tsc --noEmit` desde `frontend/` | 0 | Sin salida estándar ni de error. |
| `npm test` (`vitest run`) desde `frontend/` | 0 | Vitest `3.2.7`. `Test Files  4 passed (4)`, `Tests  16 passed (16)` y `Duration  5.18s`. |
| `npm run build` desde `frontend/` | 0 | `tsc --noEmit` + Vite `6.4.6`. `✓ 49 modules transformed.` y `✓ built in 898ms`. |

La verificación adicional de `CP-17` en Chrome `158.0.8127.108` en modo headless concluyó con `1 passed in 37.23s`. El navegador operó sobre la compilación de Vite y la API Django de pruebas. Se demoró la primera consulta para observar la carga y se indujo una respuesta HTTP `503` para verificar el error, el reintento y el listado vacío posterior.


<details>
<summary>Salida de pytest -v</summary>

```text
============================= test session starts =============================
platform win32 -- Python 3.12.14, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\ASUS\Desktop\fsi-erp-cuentas-por-pagar\backend\.venv\Scripts\python.exe
cachedir: .pytest_cache
django: version: 6.1.3, settings: config.settings (from ini)
rootdir: C:\Users\ASUS\Desktop\fsi-erp-cuentas-por-pagar\backend
configfile: pytest.ini
plugins: django-4.14.0
collecting ... collected 134 items

cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_y_detalle_exponen_contrato_completo[PEN-01-F001] PASSED [  0%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_y_detalle_exponen_contrato_completo[USD-14-] PASSED [  1%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_idempotente_y_conflicto_incluso_si_el_proveedor_pasa_a_inactivo[cuerpo] PASSED [  2%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_idempotente_y_conflicto_incluso_si_el_proveedor_pasa_a_inactivo[cabecera] PASSED [  2%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_clave_idempotente_requerida_y_consistente_entre_cuerpo_y_cabecera PASSED [  3%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_duplicidad_con_serie_normalizada_y_codigo_explicito PASSED [  4%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_rechaza_datos_incorrectos[importe-cero] PASSED [  5%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_rechaza_datos_incorrectos[importe-negativo] PASSED [  5%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_rechaza_datos_incorrectos[precision] PASSED [  6%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_rechaza_datos_incorrectos[fecha-invalida] PASSED [  7%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_rechaza_datos_incorrectos[orden-fechas] PASSED [  8%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_rechaza_datos_incorrectos[serie-requerida] PASSED [  8%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_rechaza_datos_incorrectos[numero-requerido] PASSED [  9%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_rechaza_datos_incorrectos[tipo-referencia] PASSED [ 10%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_rechaza_referenciales_inactivos[proveedor-Proveedor-PRV-0001-prv_est_reg] PASSED [ 11%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_rechaza_referenciales_inactivos[tipo_comprobante-TipoComprobante-01-doc_tip_est_reg] PASSED [ 11%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_rechaza_referenciales_inactivos[moneda-Moneda-PEN-mon_est_reg] PASSED [ 12%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_alta_acota_monedas_a_pen_y_usd PASSED [ 13%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_listado_combina_filtros_y_mantiene_el_total_pagado_con_dos_referencias PASSED [ 14%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_busqueda_insensible_a_mayusculas_por_cada_campo[obl-busqueda] PASSED [ 14%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_busqueda_insensible_a_mayusculas_por_cada_campo[f001] PASSED [ 15%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_busqueda_insensible_a_mayusculas_por_cada_campo[000-001] PASSED [ 16%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_busqueda_insensible_a_mayusculas_por_cada_campo[insumos] PASSED [ 17%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_busqueda_insensible_a_mayusculas_por_cada_campo[andina] PASSED [ 17%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_busqueda_insensible_a_mayusculas_por_cada_campo[20123456789] PASSED [ 18%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_busqueda_insensible_a_mayusculas_por_cada_campo[oc-xyz] PASSED [ 19%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_orden_seguro_paginacion_de_ocho_y_filtros_invalidos PASSED [ 20%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_modifica_campos_permitidos_y_sincroniza_referencias PASSED [ 20%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_edicion_rechaza_cambio_economico[proveedor-PRV-0002] PASSED [ 21%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_edicion_rechaza_cambio_economico[moneda-USD] PASSED [ 22%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_edicion_rechaza_cambio_economico[obl_imp-126.00] PASSED [ 23%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_pago_vigente_bloquea_cambios_documentales_y_anulacion[tipo_comprobante-03] PASSED [ 23%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_pago_vigente_bloquea_cambios_documentales_y_anulacion[obl_doc_ser-D001] PASSED [ 24%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_pago_vigente_bloquea_cambios_documentales_y_anulacion[obl_doc_num-02] PASSED [ 25%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_detalle_con_importe_legacy_agregado_mayor_a_la_precision_de_un_pago PASSED [ 26%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_anulacion_logica_valida_audita_y_libera_la_clave_documental PASSED [ 26%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_proveedores_validan_dni_ruc_y_estado[cambios0-prv_doc_num] PASSED [ 27%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_proveedores_validan_dni_ruc_y_estado[cambios1-prv_doc_num] PASSED [ 28%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_proveedores_validan_dni_ruc_y_estado[cambios2-prv_doc_num] PASSED [ 29%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_proveedores_validan_dni_ruc_y_estado[cambios3-prv_doc_num] PASSED [ 29%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_proveedores_validan_dni_ruc_y_estado[cambios4-prv_doc_tip] PASSED [ 30%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_proveedores_validan_dni_ruc_y_estado[cambios5-prv_nom] PASSED [ 31%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_proveedores_validan_dni_ruc_y_estado[cambios6-prv_est_reg] PASSED [ 32%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_proveedores_alta_detalle_edicion_duplicidad_y_busqueda PASSED [ 32%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_carga_catalogos_es_idempotente_y_api_filtra_estados PASSED [ 33%]
cuentas_por_pagar/tests/test_api_obligaciones.py::test_salud_schema_swagger_y_ruta_inexistente PASSED [ 34%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_dos_facturas_de_500_agotan_oc_y_anulacion_libera_saldo PASSED [ 35%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_oc_anulada_y_diferencias_de_proveedor_o_moneda PASSED [ 35%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_edicion_valida_todas_las_oc_y_excluye_la_propia_obligacion PASSED [ 36%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_registro_anulacion_y_reintentos_de_eventos_http PASSED [ 37%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_validacion_admite_puerto_inyectado PASSED [ 38%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_proyecciones_inmutables_de_lectura PASSED [ 38%]
cuentas_por_pagar/tests/test_modelos.py::test_tipo_comprobante_persiste_requisito_de_serie[con-serie] PASSED [ 39%]
cuentas_por_pagar/tests/test_modelos.py::test_tipo_comprobante_persiste_requisito_de_serie[sin-serie] PASSED [ 40%]
cuentas_por_pagar/tests/test_modelos.py::test_moneda_se_crea_y_recupera[PEN] PASSED [ 41%]
cuentas_por_pagar/tests/test_modelos.py::test_moneda_se_crea_y_recupera[USD] PASSED [ 41%]
cuentas_por_pagar/tests/test_modelos.py::test_identidad_del_proveedor_es_unica_por_tipo_y_numero PASSED [ 42%]
cuentas_por_pagar/tests/test_modelos.py::test_obligacion_rechaza_importe_no_positivo[cero] PASSED [ 43%]
cuentas_por_pagar/tests/test_modelos.py::test_obligacion_rechaza_importe_no_positivo[negativo] PASSED [ 44%]
cuentas_por_pagar/tests/test_modelos.py::test_vencimiento_de_obligacion_es_igual_o_posterior_a_emision PASSED [ 44%]
cuentas_por_pagar/tests/test_modelos.py::test_obligacion_registrada_rechaza_datos_de_anulacion[obl_anu_mot] PASSED [ 45%]
cuentas_por_pagar/tests/test_modelos.py::test_obligacion_registrada_rechaza_datos_de_anulacion[obl_anu_ins] PASSED [ 46%]
cuentas_por_pagar/tests/test_modelos.py::test_obligacion_registrada_rechaza_datos_de_anulacion[obl_anu_act] PASSED [ 47%]
cuentas_por_pagar/tests/test_modelos.py::test_obligacion_anulada_requiere_todos_los_datos_de_anulacion[sin-motivo] PASSED [ 47%]
cuentas_por_pagar/tests/test_modelos.py::test_obligacion_anulada_requiere_todos_los_datos_de_anulacion[sin-instante] PASSED [ 48%]
cuentas_por_pagar/tests/test_modelos.py::test_obligacion_anulada_requiere_todos_los_datos_de_anulacion[sin-actor] PASSED [ 49%]
cuentas_por_pagar/tests/test_modelos.py::test_obligaciones_vigentes_rechazan_comprobante_duplicado PASSED [ 50%]
cuentas_por_pagar/tests/test_modelos.py::test_comprobante_se_puede_registrar_de_nuevo_tras_anular PASSED [ 50%]
cuentas_por_pagar/tests/test_modelos.py::test_queryset_filtra_obligaciones_por_estado PASSED [ 51%]
cuentas_por_pagar/tests/test_modelos.py::test_queryset_vencidas_incluye_solo_vigentes_anteriores_al_corte PASSED [ 52%]
cuentas_por_pagar/tests/test_modelos.py::test_queryset_por_token_recupera_una_obligacion_o_devuelve_none PASSED [ 52%]
cuentas_por_pagar/tests/test_modelos.py::test_queryset_con_saldo_descuenta_pagos_efectivos_y_excluye_revertidos PASSED [ 53%]
cuentas_por_pagar/tests/test_modelos.py::test_queryset_con_saldo_devuelve_cero_para_obligacion_anulada PASSED [ 54%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp01_alta_factura_pen PASSED [ 55%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp02_alta_recibo_usd_sin_serie PASSED [ 55%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp03_restriccion_importe_positivo[0.00] PASSED [ 56%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp03_restriccion_importe_positivo[-50.00] PASSED [ 57%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp03_servicio_rechaza_importe_incompatible_con_la_precision[1.234] PASSED [ 58%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp03_servicio_rechaza_importe_incompatible_con_la_precision[1000000000000.00] PASSED [ 58%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp03_servicio_rechaza_importe_incompatible_con_la_precision[NaN] PASSED [ 59%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp03_servicio_rechaza_importe_incompatible_con_la_precision[Infinity] PASSED [ 60%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp04_restriccion_de_fechas PASSED [ 61%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp05_referenciales_inactivos_y_serie_obligatoria PASSED [ 61%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp06_duplicidad_documental_api_y_bd PASSED [ 62%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp07_reingreso_con_historial PASSED [ 63%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp08_reenvio_identico PASSED [ 64%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp09_reenvio_con_datos_distintos PASSED [ 64%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp12_edicion_controlada PASSED [ 65%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp13_inmutabilidad_economica_y_anulada PASSED [ 66%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp14_anulacion_logica_y_coherencia_en_bd PASSED [ 67%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp15_rechazos_de_anulacion PASSED [ 67%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp16_gestion_proveedores_e_historial PASSED [ 68%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp18_facturacion_parcial_oc_de_mil PASSED [ 69%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp20_eventos_idempotentes_y_fallo_de_transporte PASSED [ 70%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_registro_normaliza_documento_genera_codigo_y_deduplica_referencias PASSED [ 70%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_huella_representa_decimales_fechas_codigos_y_referencias_como_json PASSED [ 71%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_idempotencia_conserva_huella_original_despues_de_modificar PASSED [ 72%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_idempotencia_de_obligacion_legacy_se_conserva_al_editar PASSED [ 73%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_duplicidad_normalizada_considera_documentos_legacy PASSED [ 73%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_registro_directo_valida_datos_invalidos[cambios0-obl_imp] PASSED [ 74%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_registro_directo_valida_datos_invalidos[cambios1-obl_imp] PASSED [ 75%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_registro_directo_valida_datos_invalidos[cambios2-obl_doc_ser] PASSED [ 76%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_registro_directo_valida_datos_invalidos[cambios3-obl_sol_cod] PASSED [ 76%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_actualizacion_revalida_fechas_y_duplicidad_sin_alterar_referencias PASSED [ 77%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_reglas_de_pago_y_anulacion_se_revalidan_bajo_bloqueo PASSED [ 78%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_proveedor_genera_codigo_y_verifica_identidad_en_altas_y_cambios PASSED [ 79%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_traduccion_de_restricciones_reales_de_postgresql[importe] PASSED [ 79%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_traduccion_de_restricciones_reales_de_postgresql[vencimiento] PASSED [ 80%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_traduccion_de_restricciones_reales_de_postgresql[duplicidad] PASSED [ 81%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_dos_facturas_concurrentes_de_600_solo_registran_una PASSED [ 82%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_bloqueo_por_orden_permanece_hasta_el_fin_de_la_transaccion PASSED [ 82%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_carga_sql_con_esquema_0004_e_idempotencia PASSED [ 83%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp10_busqueda_combinada_y_estados_independientes PASSED [ 84%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp11_detalle_vigente_y_anulado PASSED [ 85%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp17_contrato_http_del_flujo_frontend PASSED [ 85%]
cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py::test_cp19_facturacion_concurrente_postgresql PASSED [ 86%]
cuentas_por_pagar/tests/test_servicios_obligaciones.py::test_altas_concurrentes_idempotentes_y_secuenciales_en_postgresql PASSED [ 87%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_evento_invalido_devuelve_400[importe_autorizado-500.25] PASSED [ 88%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_evento_invalido_devuelve_400[importe_autorizado-1e3] PASSED [ 88%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_evento_invalido_devuelve_400[importe_autorizado-1.234] PASSED [ 89%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_evento_invalido_devuelve_400[importe_autorizado-1000000000000.00] PASSED [ 90%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_evento_invalido_devuelve_400[importe_autorizado-None] PASSED [ 91%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_evento_invalido_devuelve_400[empresa-OTRA-EMPRESA] PASSED [ 91%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_evento_invalido_devuelve_400[tipo_evento-compra.modificada] PASSED [ 92%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_evento_invalido_devuelve_400[proveedor_doc_num-None] PASSED [ 93%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_simulado_acepta_ordenes_y_confirma_eventos_idempotentemente PASSED [ 94%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_http_pull_ack_cabeceras_y_timeout PASSED [ 94%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_http_traduce_fallas_a_502[fallo0] PASSED [ 95%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_http_traduce_fallas_a_502[fallo1] PASSED [ 96%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_http_traduce_fallas_a_502[fallo2] PASSED [ 97%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_http_traduce_fallas_a_502[{] PASSED [ 97%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_http_traduce_fallas_a_502[{}] PASSED [ 98%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_http_traduce_fallas_a_502[[{}]] PASSED [ 99%]
cuentas_por_pagar/tests/test_integracion_compras.py::test_http_traduce_fallas_a_502[[NaN]] PASSED [100%]

============================ 134 passed in 39.77s =============================
```

</details>

<details>
<summary>Salidas de Vitest y Vite</summary>

```text
> fsi-erp-cuentas-por-pagar@0.1.0 test
> vitest run


 RUN  v3.2.7 C:/Users/ASUS/Desktop/fsi-erp-cuentas-por-pagar/frontend

 ✓ src/__tests__/formato.test.ts (4 tests) 5ms
 ✓ src/__tests__/http.test.ts (3 tests) 12ms
 ✓ src/__tests__/validacion.test.ts (4 tests) 8ms
 ✓ src/__tests__/pantallas.test.tsx (5 tests) 700ms

 Test Files  4 passed (4)
      Tests  16 passed (16)
   Start at  00:35:06
   Duration  5.18s (transform 505ms, setup 0ms, collect 1.78s, tests 725ms, environment 2.08s, prepare 991ms)
```

```text
> fsi-erp-cuentas-por-pagar@0.1.0 build
> tsc --noEmit && vite build

vite v6.4.6 building for production...
transforming...
✓ 49 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.44 kB │ gzip:  0.31 kB
dist/assets/index-3t9TN-KD.css   14.08 kB │ gzip:  3.99 kB
dist/assets/index-sznsS-hg.js   180.77 kB │ gzip: 56.77 kB
✓ built in 898ms
```

</details>

## 6. Registro de cambios

| Fecha y hora | Cambio realizado | Archivos o componentes | Issue o commit |
|---|---|---|---|
| 2026-12-01 17:30 | Elaboración de datos de prueba reproducibles en PostgreSQL | `database/02_datos_prueba.sql` | `#9` |
| 2026-12-01 18:30 | Actualización de guía del directorio de pruebas | `pruebas/README.md` | `#9` |
| 2026-12-01 19:30 | Matriz inicial de casos de prueba CP-01..CP-20 trazados a HU-01 | `docs/desarrollo/calidad.md` | `#9` |
| 2026-12-04 18:00 | Auditoría y corrección de la búsqueda documental y la validación de precisión en el alta directa | `models.py`, `services.py` | `#21` |
| 2026-12-04 20:45 | Ejecución de la matriz de aceptación y registro de resultados de PostgreSQL, API y Frontend | `test_qa_matriz_aceptacion.py`, `docs/desarrollo/calidad.md` | `#21` |
