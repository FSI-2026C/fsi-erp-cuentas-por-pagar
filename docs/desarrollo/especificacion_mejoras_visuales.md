# Especificación Funcional y Visual — Modernización de Interfaz ERP (HU-01)

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Fernando Rafael Solsol Choque (`Fernando-Solsol`) — Product Owner  
**Fecha:** 2026-12-06  
**Estado:** **Pendiente de revisión y aprobación final**

---

## 1. Propósito y alcance

Elevar la calidad visual, la legibilidad operativa y la capacidad de análisis inmediato de la interfaz web de **Cuentas por Pagar (`HU-01`)**, alineándola con los estándares de un sistema ERP financiero moderno sin alterar ninguna regla de negocio, restricción de integridad ni flujo funcional sobre Django REST Framework y PostgreSQL.

Esta especificación mantiene íntegramente vigentes:
- Los criterios de aceptación `CA-01` a `CA-08` definidos en [producto.md](producto.md).
- La separación estricta entre estado persistido de obligación (`REGISTRADA` / `ANULADA`), condición de vencimiento (`VIGENTE` / `VENCIDA` / `NO_APLICA`) y estado de pago derivado (`PENDIENTE` / `PARCIAL` / `PAGADA` / `NO_APLICA`).
- La exactitud decimal de importes y saldos como cadenas textuales y la prohibición de sumar o convertir internamente monedas distintas (`PEN` y `USD`, regla `RE_MonCoin` y `ADR-007`).

---

## 2. Lineamientos visuales de ERP moderno

### 2.1 Arquitectura visual y distribución
- **Barra lateral oscura de navegación:** Columna izquierda fija en escritorio (adaptable a barra superior compacta en móvil) sobre tono azul pizarra oscuro (`#0f172a`), con marca institucional (`UNSA · ERP Financiero`), enlaces con icono geométrico sobrio a `Obligaciones`, `Proveedores` y acceso directo al alta de obligaciones.
- **Cabecera superior compacta:** Banda blanca de `56 px` de altura con línea divisoria inferior sutil, ruta contextual (`Gestión Financiera / Cuentas por Pagar`), título operativo de la vista actual e identificador institucional.
- **Lienzo y superficies:** Fondo general neutro claro (`#f6f8fa`) con tarjetas y paneles en blanco puro (`#ffffff`), borde fino (`1 px solid #e2e8f0`), radios consistentes (`8 px` en contenedores principales, `6 px` en controles y chips) y sombras suaves sin estridencias ni tarjetas decorativas innecesarias.

### 2.2 Sistema cromático y tipografía
- **Paleta 90–95 % neutra con un acento operativo único:** Textos principales en azul pizarra profundo (`#0f1f2e`), secundarios en `#526375` y un único acento azul cobalto (`#0d5bd7`) reservado para la acción primaria, estado activo de navegación, anillo de foco e indicadores del gráfico. No se emplean degradados decorativos múltiples ni tonos violetas o lavandas.
- **Semántica clara de estados:**
  - Verde (`#067647` / fondo `#ecfdf3`): `Registrada` y `Pagada`.
  - Ámbar (`#b54708` / fondo `#fffaeb`): `Parcial` y alertas próximas a vencer (`<= 7` días).
  - Rojo / Ámbar de alerta (`#b42318` / fondo `#fef3f2`): `Vencida`, errores de validación y confirmación de anulación lógica.
  - Neutro (`#475467` / fondo `#f2f4f7`): `Anulada`, `Vigente`, `Pendiente` y `No aplica`.
- **Tipografía y numerales tabulares:** Familia sans-serif limpia con `font-variant-numeric: tabular-nums` obligatorio en importes, saldos, indicadores KPI, códigos `OBL-*`/`PRV-*`, documentos RUC/DNI y fechas.
- **Micro-interacciones sobrias:** Transiciones cortas (`150 ms`) en hover de filas, chips y tarjetas accionables, botón con respuesta táctil discreta al presionar y respeto estricto a `@media (prefers-reduced-motion: reduce)`.

---

## 3. Mejoras operativas definidas para Cuentas por Pagar

### 3.1 Cabecera operativa con tarjetas KPI conectadas a datos reales
Ubicada sobre el listado principal, alimentada directamente desde PostgreSQL para reflejar todo el universo registrado del módulo (no solo la página actual de 8 registros):
1. **Saldo Total por Pagar (tarjeta principal destacada):** Superficie oscura de alto contraste (`#0f2540`) con el saldo pendiente real desglosado de forma independiente por moneda (`PEN` como cifra protagonista o alternable a `USD` mediante selector rápido, conservando siempre visible el monto de la otra moneda sin convertir ni mezclar importes). Actúa como filtro rápido hacia obligaciones con pago pendiente.
2. **Obligaciones Pendientes:** Cantidad total de obligaciones `REGISTRADA` con saldo por pagar (`PENDIENTE` o `PARCIAL`) y conteo de registradas totales.
3. **Vencidas y Próximas a Vencer:** Conteo de obligaciones vencidas con alerta visual prioritaria y detalle de cuántas vencen en los próximos `7` días. Al hacer clic aplica el filtro de vencidas en la tabla.
4. **Liquidadas y Anuladas:** Resumen de obligaciones `PAGADA` y `ANULADA` para trazabilidad histórica, con acceso directo al filtro de anuladas.

### 3.2 Gráfico interactivo de distribución
Panel analítico limpio que muestra un anillo tipo dona acompañado de barras horizontales proporcionales y cifras tabulares exactas, con doble selector de vista:
- **Por dimensión:** `Por estado` (Vencidas, Próximas `<= 7` días, Vigentes al día, Liquidadas, Anuladas) o `Por proveedor` (principales proveedores con saldo activo).
- **Por métrica:** `Cantidad` de documentos, `Saldo PEN` o `Saldo USD`.
- **Interacción directa:** Pasar el cursor o enfocar un segmento resalta su cifra exacta en el centro del gráfico; hacer clic sobre una categoría o proveedor aplica el filtro correspondiente al listado inferior.

### 3.3 Panel compacto de alertas y próximos vencimientos accionables
Panel lateral contiguo al gráfico que lista hasta `5` obligaciones `REGISTRADA` con saldo pendiente ordenadas por fecha de vencimiento más próxima:
- Muestra comprobante, proveedor, saldo exacto en su moneda e indicador relativo de tiempo (`Venció hace N días`, `Vence hoy` o `En N días`).
- Cada fila enlaza directamente a la ficha de detalle (`#/obligaciones/{obl_cod}`) y dispone de acceso rápido para filtrar todas las obligaciones vencidas.

### 3.4 Tabla operativa y barra de filtros mejoradas
- **Chips rápidos de filtrado:** Accesos en un solo clic para `Todas`, `Vigentes`, `Vencidas`, `Por pagar`, `Soles (PEN)`, `Dólares (USD)` y `Anuladas`, sincronizados con el selector `Estado` y `Filtros adicionales`.
- **Buscador fluido y controles accesibles:** Conserva búsqueda por proveedor, RUC/DNI, comprobante o referencia de compra, panel desplegable de filtros avanzados e indicador de filtros activos.
- **Tabla refinada:** Encabezados claros, hover sutil en filas, badges semánticos diferenciados, indicación de saldo pendiente únicamente cuando exista abono parcial o liquidación, y acciones directas (`Ver`, `Editar`, `Anular`) con bloqueo explícito en obligaciones anuladas.

### 3.5 Formularios, vista de detalle, anulación y proveedores
- **Formulario de registro y edición:** Secciones claramente delimitadas, distintivo discreto de campos económicos protegidos por `RE_OblInmut` durante la edición (`Proveedor`, `Moneda`, `Importe`) y retroalimentación por campo sin recargar la pantalla.
- **Vista de detalle:** Franja superior de resumen con el comprobante, estado persistido, saldo pendiente e importe total, seguida de bloques ordenados de ficha comercial, auditoría de registro y auditoría de anulación cuando corresponda.
- **Modal de anulación lógica:** Tarjeta de resumen estructurada, advertencia clara de conservación histórica, contador en vivo y barra visual de progreso para el motivo obligatorio (`10` a `500` caracteres).
- **Directorio de proveedores:** Tarjetas resumen de conteo (totales, activos, inactivos), búsqueda inmediata, tabla ordenada y formulario inline limpio para alta, edición y activación/inactivación.

---

## 4. Criterios de preservación y estado de aprobación

- **Preservación integral del CRUD:** No se introducen datos ficticios en el flujo principal ni cálculos cambiarios implícitos; ante errores de comunicación o estados vacíos se mantienen mensajes comprensibles y reintento directo.
- **Aprobación del Product Owner:** Este documento queda en estado **Pendiente de revisión y aprobación final** hasta completar la verificación visual y funcional del entorno local levantado.

---

## 5. Registro de cambios implementados

| Fecha y hora | Estado | Resumen | Referencia |
|---|---|---|---|
| 2026-12-06 09:15 | Inicial | Definición de lineamientos visuales, KPIs reales, gráfico interactivo, alertas y refinamiento de vistas del módulo. | `docs/desarrollo/especificacion_mejoras_visuales.md` |
| 2026-12-06 10:10 | Backend | Exposición del endpoint ligero `GET /api/obligaciones/resumen/` con totales por moneda (`PEN`/`USD`), conteos operativos, distribución y próximos vencimientos. | `views.py`, `services.py`, `serializers.py`, `openapi.yaml` |
| 2026-12-06 16:45 | Frontend | Renovación del shell ERP con barra lateral oscura, tarjetas KPI, gráfico interactivo dona/barras, panel de vencimientos, chips de filtro y refinamiento de formularios, detalle, anulación y proveedores. | `frontend/src/` |
| 2026-12-06 18:15 | Pendiente PO | Pruebas automatizadas de resumen y dashboard ejecutadas sin regresiones. Documento en **Pendiente de revisión y aprobación final** tras inspección manual local. | `test_resumen_obligaciones.py`, `dashboard.test.tsx` |
