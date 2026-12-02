# Plan de pruebas — HU-01: Gestionar las obligaciones de Cuentas por Pagar

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable de QA:** Flor de Liz Velazque Quispe (`Deliz23`)  
**Tareas asociadas:** [T-08 (#9)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/9), [T-20 (#21)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/21)

## 1. Objetivo

Verificar que el primer incremento (`HU-01`) del módulo Cuentas por Pagar cumple los criterios de aceptación `CA-01` a `CA-08` definidos en [Producto](../docs/desarrollo/producto.md), garantizando integridad referencial en PostgreSQL, reglas de negocio transaccionales, idempotencia de registro, inmutabilidad económica, anulación lógica auditada, operación de la interfaz de usuario y escenarios simulados de integración con Compras.

## 2. Alcance

### 2.1 Dentro del alcance

- **Gestión de obligaciones:** alta (`REGISTRADA`), listado con búsqueda y filtros combinados, detalle con saldo y auditoría, edición controlada (`PATCH`/`PUT`) y anulación lógica con motivo e inhabilitación de borrado físico.
- **Reglas de integridad y negocio:** obligatoriedad de serie según tipo de comprobante, validación de importes positivos (`NUMERIC(14,2)`), coherencia de fechas (`obl_fec_ven >= obl_fec_emi`), unicidad de comprobante vigente con reingreso tras anulación e idempotencia por token de solicitud (`obl_sol_cod`).
- **Datos referenciales locales:** consulta de catálogos (`F1Z_TIPO_COMPROBANTE`, `F1Z_MONEDA`, `F1Z_MEDIO_PAGO`, `F1Z_BANCO`) y administración de proveedores (`F1M_PROVEEDOR`), validando formato RUC/DNI e historial tras inactivación.
- **Interfaz operativa:** flujos principales y estados especiales (carga, vacío, error y reintento) conforme a los bocetos revisados en [T-09 / T-10](../docs/bocetos/README.md).
- **Integración simulada con Compras:** facturación parcial acumulada contra órdenes de compra, concurrencia en PostgreSQL y consumo idempotente de eventos referenciales mediante adaptador simulado.

### 2.2 Fuera del alcance

- Registro y aplicación de pagos, reversos de pago y conciliación bancaria.
- Emisión de órdenes de compra, alta patrimonial de activos fijos y generación de asientos o libros contables.
- Pruebas de extremo a extremo contra servicios reales desplegados de otros módulos del ERP (pendientes de contrato bilateral e integración entre tribus).

## 3. Estrategia, niveles y tipos de prueba

| Nivel | Enfoque | Qué valida |
|---|---|---|
| Base de datos y modelos | Restricciones `CHECK`, `UNIQUE` parcial, claves foráneas `PROTECT`, cálculos de `QuerySet` e idempotencia del SQL de semillas | Garantía de invariantes directamente en PostgreSQL aun ante escrituras directas por ORM. |
| Servicios y lógica transaccional | Reglas `RE_*`, normalización de serie/número/documento, huella de idempotencia y bloqueos transaccionales | Atomicidad, manejo de conflictos (`409`) y concurrencia sin condiciones de carrera. |
| API REST / Contrato | Códigos HTTP (`200`, `201`, `400`, `404`, `405`, `409`), esquema de error unificado, paginación, filtros y Swagger/OpenAPI | Cumplimiento del contrato para Frontend e integraciones. |
| Interfaz de usuario (Frontend) | Pruebas de componentes/utilidades y casos manuales de extremo a extremo | Validaciones en cliente, protección de campos inmutables, modales y accesibilidad básica. |
| Aceptación integral (`CP-01`..`CP-20`) | Matriz trazada a `CA-01`..`CA-08` e integración simulada contra Compras | Cobertura completa de criterios de negocio antes del cierre de `HU-01`. |

## 4. Trazabilidad criterios de aceptación (`CA`) vs. casos de prueba (`CP`)

La matriz consolidada de escenarios se mantiene en [docs/desarrollo/calidad.md](../docs/desarrollo/calidad.md).

| Criterio (`T-02`) | Casos de matriz (`CP`) | Cobertura principal |
|---|---|---|
| `CA-01` Registro | `CP-01`, `CP-02`, `CP-03`, `CP-04`, `CP-05` | Alta válida `PEN`/`USD` con y sin serie; importes positivos y precisión; orden de fechas; referenciales activos. |
| `CA-02` Control de duplicidad | `CP-06`, `CP-07` | Rechazo de comprobante duplicado normalizado entre vigentes; reingreso permitido tras anulación conservando historial. |
| `CA-03` Idempotencia de alta | `CP-08`, `CP-09` | Reenvío idéntico devuelve obligación existente sin duplicar; reenvío con variación de datos devuelve conflicto. |
| `CA-04` Consulta y filtrado | `CP-10` | Búsqueda por nombre, RUC, número, referencia y `serie-número`; filtros independientes de estado, vencimiento, pago, moneda, tipo y fechas. |
| `CA-05` Detalle | `CP-11` | Exposición de importes y saldo en texto decimal exacto, referencias asociadas y auditoría de registro/anulación. |
| `CA-06` Modificación controlada | `CP-12`, `CP-13` | Edición de fechas, concepto y referencia; inmutabilidad económica (`RE_OblInmut`); bloqueo de cambios documentales con pagos vigentes o estado `ANULADA`. |
| `CA-07` Anulación lógica | `CP-14`, `CP-15` | Prohibición de borrado físico (`405`); motivo obligatorio (`>= 10` caracteres); registro de actor/instante; saldo `"0.00"`; bloqueo con pagos o reanulación. |
| `CA-08` Datos referenciales | `CP-16` | Validación de RUC (11 dígitos) y DNI (8 dígitos), unicidad por `(tipo, número)` y preservación histórica al inactivar proveedor. |
| Flujo UI e integración simulada | `CP-17`, `CP-18`, `CP-19`, `CP-20` | Flujo completo en interfaz web, facturación parcial acumulada sobre OC, concurrencia PostgreSQL y eventos idempotentes/fallo de transporte. |

## 5. Entornos y datos de prueba

- **Base de datos:** PostgreSQL local (`16+`), con migraciones de Django aplicadas y conjunto reproducible cargado desde [database/02_datos_prueba.sql](../database/02_datos_prueba.sql) (descrito en [datos-prueba.md](datos-prueba.md)). No se utiliza SQLite para pruebas de aceptación, ya que las restricciones parciales y bloqueos transaccionales se validan sobre PostgreSQL.
- **Backend:** Python `3.12+` con entorno virtual aislado (`backend/.venv`) ejecutando Django, DRF y `pytest`.
- **Frontend:** Node.js `22+` con React, Vite, TypeScript estricto y navegador moderno (Chrome/Chromium en escritorio y vista estrecha) conectado a la instancia local de pruebas.
- **Variables sensibles:** las credenciales locales se mantienen exclusivamente en `backend/.env` (excluido del control de versiones); ningún caso o documento incluye contraseñas reales.

## 6. Criterios de entrada y salida

### 6.1 Criterios de entrada a ejecución (`T-20`)

1. Esquema de base de datos migrado sin cambios pendientes.
2. Catálogos base y datos reproducibles (`database/02_datos_prueba.sql`) cargados sin errores.
3. Implementación integrada de Backend y Frontend disponible en la rama de integración.
4. Criterios `CA-01` a `CA-08` y matriz `CP-01` a `CP-20` aprobados y trazados.

### 6.2 Criterios de salida de QA

1. Casos `CP-01` a `CP-20` y casos de interfaz `UI-*` ejecutados con resultado documentado.
2. Cero defectos de severidad **Crítica** o **Alta** abiertos al cierre de `HU-01`.
3. Defectos detectados durante las pruebas registrados con evidencia, causa raíz y verificación posterior al arreglo.
4. Lista de verificación de regresión ejecutada sin regresiones tras la última corrección.

## 7. Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación planificada |
|---|---|---|
| Desfase de fechas al evaluar vencimiento por diferencia entre UTC y hora local de Perú | Falsos negativos o positivos en `VENCIDA` / `VIGENTE` | Fijar fecha de corte explícita en zona `America/Lima` durante pruebas de filtro y vigencia. |
| Pérdida de precisión en montos grandes o decimales (`1.234`, coma decimal) | Diferencias entre validación de cliente, servicio y PostgreSQL | Probar valores límite en frontera decimal (`0.00`, `1.234`, `999999999999.99`, `NaN`) tanto en API como en servicio directo. |
| Condiciones de carrera en alta concurrente contra la misma orden de compra o mismo token | Sobrefacturación de OC o duplicación de obligación | Ejecutar pruebas multihilo sobre sesiones reales de PostgreSQL con barreras de sincronización. |
| Contratos bilaterales pendientes con Compras, Control de Activos y Motor Contable | Cobertura solo simulada en integraciones externas | Aislar y documentar claramente qué pruebas usan adaptador simulado frente a las verificaciones del módulo propio. |

## 8. Roles y responsabilidades

| Rol | Integrante | Responsabilidad en calidad |
|---|---|---|
| QA / Tester | Flor de Liz Velazque Quispe (`Deliz23`) | Diseño de casos y datos de prueba, ejecución de aceptación y regresión, registro y verificación de defectos. |
| Backend | Fernando Gerson Luque Guevara (`luqueGG`) | Implementación de reglas en modelos, servicios y API; corrección de defectos de backend. |
| Frontend | José Manuel Morocco Saico (`JoseMorocco`) | Implementación de pantallas, validaciones de formulario y conexión con API; corrección de defectos de interfaz. |
| Product Owner | Fernando Rafael Solsol Choque (`Fernando-Solsol`) | Definición y validación funcional de `CA-01`..`CA-08` y aceptación formal de `HU-01`. |
| Arquitectura | Daniel Josué Guillén Valcárcel (`DanielJosueGuillenValcarcel`) | Revisión técnica de invariantes, concurrencia y puntos de integración. |
| DevOps | Romina Giuliana Camargo Hilachoque (`romich1307`) | Entorno reproducible, automatización de verificaciones en CI y versión compartida de pruebas. |
