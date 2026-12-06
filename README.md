# Cuentas por Pagar · ERP FSI 2026

**Universidad Nacional de San Agustín de Arequipa (UNSA)**

Escuela Profesional de Ingeniería de Sistemas

| Datos académicos | |
|---|---|
| **Curso** | FUNDAMENTOS DE SISTEMAS DE INFORMACION |
| **Periodo** | 2026-B |
| **Semestre** | VI |
| **Docente** | Juan Carlos Juarez Bueno |
| **Módulo** | Cuentas por Pagar · Tribu de Egresos |
| **Incremento** | HU-01 · API v0.2.0 |

[Funciones](#alcance-de-hu-01) · [Capturas](#vistas-del-sistema) · [Arquitectura](#arquitectura-y-tecnologías) · [Ejecución local](#ejecución-local) · [API](#api-rest) · [Integración](#integración-con-el-erp) · [Equipo](#equipo)

## Alcance de HU-01

Cuentas por Pagar centraliza las obligaciones con proveedores. En este incremento registra el comprobante que origina cada deuda, conserva su historial y permite consultar el vencimiento y el saldo. El pago, su reversión y la contabilización corresponden a incrementos posteriores.

- **Registrar** obligaciones con proveedor, comprobante, fechas, moneda e importe. El formulario admite concepto y referencia de compra.
- **Consultar** el listado operativo y el detalle. El listado permite buscar, combinar filtros y paginar. El detalle distingue el estado de la obligación, la condición de vencimiento y el estado de pago calculado.
- **Supervisar** saldos por moneda, obligaciones pendientes, vencimientos y anulaciones mediante tarjetas KPI, un gráfico interactivo por estado o proveedor y un panel de alertas.
- **Editar** datos permitidos de obligaciones registradas. El proveedor, la moneda y el importe son inmutables. Los pagos vigentes también impiden cambiar el tipo, la serie o el número del comprobante.
- **Anular** con un motivo de 10 a 500 caracteres. La obligación queda consultable y conserva actor e instante. La anulación requiere que no existan pagos vigentes.
- **Evitar duplicados** mediante la combinación proveedor, tipo, serie y número para obligaciones registradas. Una solicitud repetida con la misma clave de idempotencia y la misma carga devuelve la obligación original.
- **Administrar proveedores referenciales** mediante búsqueda, alta, edición y cambio de estado. Los catálogos de comprobantes, monedas, medios de pago y bancos se exponen para consulta.
- **Validar referencias a órdenes conocidas** de Compras. El Backend comprueba proveedor, moneda y saldo por facturar y excluye las obligaciones anuladas del acumulado.

[Historia de usuario HU-01](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/1) · [Criterios y escenarios de aceptación](docs/producto/escenarios-aceptacion.md) · [Manual de usuario](docs/producto/manual-usuario.md)

## Vistas del sistema

Capturas de la aplicación local con datos ficticios de [`database/02_datos_prueba.sql`](database/02_datos_prueba.sql).

### Dashboard y listado de obligaciones

La pantalla inicial reúne las tarjetas KPI, el gráfico de distribución, las alertas de vencimiento y la tabla paginada. Las tarjetas y categorías del gráfico permiten aplicar filtros a la tabla. Los saldos en PEN y USD se muestran por separado.

![Dashboard de Cuentas por Pagar con indicadores, gráfico, alertas y tabla de obligaciones](docs/capturas/listado-obligaciones.png)

### Formulario de obligación

El mismo formulario sirve para registrar y editar. En modo edición, el proveedor, la moneda y el importe se muestran protegidos.

![Formulario de edición de una obligación registrada](docs/capturas/formulario-obligacion.png)

### Detalle y anulación lógica

El detalle muestra el comprobante, las referencias de compra, el vencimiento, el saldo y los datos de auditoría. Antes de anular, un cuadro de confirmación solicita el motivo.

![Detalle de una obligación con datos del comprobante, saldo y referencia de compra](docs/capturas/detalle-obligacion.png)

![Cuadro de confirmación con motivo de anulación](docs/capturas/confirmar-anulacion.png)

### Proveedores

El maestro referencial permite buscar por nombre, RUC o DNI y administrar los registros locales.

![Listado de proveedores referenciales](docs/capturas/proveedores.png)

## Arquitectura y tecnologías

| Capa | Tecnología | Responsabilidad |
|---|---|---|
| Presentación | React 18, TypeScript, Tailwind CSS 4 y Vite 6 | Pantallas, filtros, formularios y consumo tipado de la API. |
| Aplicación | Python 3.12, Django 6.1, Django REST Framework 3.18 y drf-spectacular | Serialización, reglas transaccionales, consultas, adaptadores y contrato OpenAPI. |
| Datos | PostgreSQL y Django ORM | Persistencia con migraciones, importes `NUMERIC(14,2)` y restricciones de integridad. |
| Verificación | Pytest, pytest-django, Vitest y GitHub Actions | Pruebas del Backend, la integración de Compras y la interfaz. |

### Capas y recorrido de los datos

```mermaid
flowchart LR
    subgraph presentation ["Presentación"]
        screens["React + TypeScript + Tailwind CSS"]
        client["Cliente HTTP tipado"]
        screens --> client
    end
    subgraph application ["Aplicación"]
        rest["API REST · Django REST Framework"]
        services["Servicios transaccionales"]
        queries["QuerySets del ORM"]
        rest -->|"Escritura validada"| services
        rest -->|"Consulta y filtros"| queries
        services -->|"Reglas y persistencia"| queries
    end
    subgraph data ["Datos"]
        db[("PostgreSQL")]
    end
    client -->|"HTTP y JSON"| rest
    queries -->|"ORM de Django"| db
    classDef ui fill:#e0f2fe,stroke:#0369a1,color:#0f172a
    classDef app fill:#ede9fe,stroke:#6d28d9,color:#0f172a
    classDef store fill:#dcfce7,stroke:#15803d,color:#0f172a
    class screens,client ui
    class rest,services,queries app
    class db store
```

### Ciclo de vida de una obligación

El estado del registro es `REGISTRADA` o `ANULADA`. El vencimiento y el estado de pago se calculan aparte.

```mermaid
flowchart TD
    entry["Registro desde el formulario o la API"]
    validation{"¿Datos y comprobante válidos?"}
    rejection["Devuelve el error de validación o conflicto"]
    registered["Obligación REGISTRADA"]
    review["Consultar listado, detalle o saldo"]
    change["Validar campos editables"]
    cancel{"¿Motivo válido y sin pagos vigentes?"}
    rejectedCancel["Rechaza la anulación"]
    cancelled["Obligación ANULADA"]
    audit["Consultar historial y motivo"]
    entry --> validation
    validation -->|"Datos inválidos o duplicado vigente"| rejection
    validation -->|"Alta aceptada"| registered
    registered -->|"Consultar"| review
    registered -->|"Editar"| change
    change -->|"Cambios válidos"| registered
    change -->|"Cambios rechazados"| rejection
    registered -->|"Solicitar anulación"| cancel
    cancel -->|"Sí"| cancelled
    cancel -->|"No"| rejectedCancel
    cancelled --> audit
    classDef current fill:#dcfce7,stroke:#15803d,color:#0f172a
    classDef invalid fill:#fee2e2,stroke:#b91c1c,color:#0f172a
    classDef closed fill:#f1f5f9,stroke:#475569,color:#0f172a
    class registered current
    class rejection,rejectedCancel invalid
    class cancelled,audit closed
```

### Estructura del repositorio

| Ruta | Contenido |
|---|---|
| [`backend/config/`](backend/config/) | Configuración Django, conexión PostgreSQL, CORS y rutas de Swagger. |
| [`backend/cuentas_por_pagar/`](backend/cuentas_por_pagar/) | Modelos, QuerySets, migraciones, serializers, servicios, vistas e integraciones. |
| [`backend/openapi.yaml`](backend/openapi.yaml) | Contrato OpenAPI versionado. |
| [`frontend/src/`](frontend/src/) | Páginas, componentes, hooks, tipos y cliente REST. |
| [`database/`](database/) | Referencia SQL de la estructura y datos reproducibles de prueba. |
| [`docs/`](docs/) · [`pruebas/`](pruebas/) · [`scripts/`](scripts/) | Decisiones, entregables por especialidad, casos de prueba y utilidades de entorno. |

## Ejecución local

**Requisitos.** Python 3.12, Node.js 22 o superior con npm y PostgreSQL local. El entorno de integración continua usa PostgreSQL 16. Crear una base vacía, por ejemplo `cxp_erp_fsi`, con un usuario que pueda aplicar migraciones. Para ejecutar la suite de Backend, el usuario de PostgreSQL también necesita permiso para crear la base de pruebas.

### 1. Backend

Desde la raíz del repositorio en PowerShell:

```powershell
Set-Location backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

En [`backend/.env.example`](backend/.env.example) están las variables de referencia. En `backend/.env`, definir `SECRET_KEY`, configurar `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST=localhost` y `DB_PORT=5432`, y conservar `INTEGRACION_COMPRAS_MODO=SIMULADO` para una demo independiente. `CORS_ALLOWED_ORIGINS` debe incluir el origen de Vite.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py cargar_catalogos --con-proveedores-demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Para reproducir el listado de las capturas, cargar [`database/02_datos_prueba.sql`](database/02_datos_prueba.sql) **en una base de prueba con las migraciones aplicadas**, en lugar de usar la carga de catálogos anterior. Desde la raíz, con `psql` disponible:

```powershell
psql -h localhost -p 5432 -U postgres -d cxp_erp_fsi -v ON_ERROR_STOP=1 -f .\database\02_datos_prueba.sql
```

El nombre de la base debe coincidir con `DB_NAME`. Las migraciones crean y actualizan las tablas. [`database/01_estructura.sql`](database/01_estructura.sql) se conserva como referencia del esquema.

### 2. Frontend

En otra terminal, desde la raíz:

```powershell
Set-Location frontend
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm ci
npm run dev
```

La [configuración de ejemplo](frontend/.env.example) usa `VITE_API_URL=http://localhost:8000/api`. Abrir [Obligaciones](http://localhost:5173/#/obligaciones) y comprobar también el [estado del Backend](http://localhost:8000/api/salud/).

### 3. Pruebas y compilación

```powershell
# Desde la raíz del repositorio
Push-Location backend
.\.venv\Scripts\python.exe -m pytest
Pop-Location

Push-Location frontend
npm run test   # vitest run
npm run build  # comprobación de TypeScript y compilación con Vite
Pop-Location
```

[Guía de implementación](docs/arquitectura/GUIA_IMPLEMENTACION.md) · [Versiones del entorno](docs/devops/versiones-entorno.md) · [Plan de pruebas](pruebas/plan-de-pruebas.md)

## API REST

**Base local** `http://localhost:8000/api` · [Swagger UI](http://localhost:8000/api/docs/) · [Esquema servido](http://localhost:8000/api/schema/) · [OpenAPI versionado](backend/openapi.yaml)

| Método | Ruta completa | Operación |
|---|---|---|
| `GET` | `/api/salud/` | Verifica la conexión a PostgreSQL e informa la versión y el modo de Compras. |
| `GET` | `/api/obligaciones/` | Búsqueda, filtros combinables y paginación. |
| `GET` | `/api/obligaciones/resumen/` | Devuelve conteos, saldos por moneda, distribución y alertas de vencimiento para el dashboard. |
| `POST` | `/api/obligaciones/` | Registra una obligación o devuelve el alta anterior ante un reenvío idempotente. |
| `GET` | `/api/obligaciones/{obl_cod}/` | Devuelve el detalle de una obligación. |
| `PUT`, `PATCH` | `/api/obligaciones/{obl_cod}/` | Modifica los campos que permiten las reglas de negocio. |
| `POST` | `/api/obligaciones/{obl_cod}/anular/` | Anula lógicamente. Recibe `motivo` y, de forma opcional, `actor`. |
| `GET`, `POST` | `/api/proveedores/` | Busca o registra proveedores locales. |
| `GET`, `PUT`, `PATCH` | `/api/proveedores/{prv_cod}/` | Consulta o actualiza un proveedor. |
| `GET` | `/api/catalogos/tipos-comprobante/` | Lista tipos de comprobante. |
| `GET` | `/api/catalogos/monedas/` | Lista monedas. |
| `GET` | `/api/catalogos/medios-pago/` | Lista medios de pago referenciales. |
| `GET` | `/api/catalogos/bancos/` | Lista entidades bancarias referenciales. |
| `POST` | `/api/integracion/compras/eventos/` | Recibe el contrato preliminar de eventos de Compras. |

- **Resumen operativo.** Los KPI, el gráfico y las alertas se calculan en el Backend sobre todas las obligaciones. La paginación y los filtros del listado no modifican este resumen.
- **Listados.** En obligaciones, usar `q`, `estado`, `vencimiento`, `estado_pago`, `proveedor`, `moneda`, `tipo_comprobante`, rangos de fechas, `orden`, `page` y `page_size`. En proveedores se admiten `q` y `estado`. Los catálogos devuelven activos por defecto.
- **Altas e idempotencia.** Enviar `Idempotency-Key` o `obl_sol_cod` (de 1 a 64 caracteres). Si se envían ambos, deben coincidir. Se obtiene `201` en la primera alta, `200` al repetir la misma carga y `409` si la misma clave se reutiliza con una carga distinta.
- **Datos.** Enviar montos como cadenas decimales, por ejemplo `"500.00"`, y fechas como `AAAA-MM-DD`. Para vincular una orden se puede usar `referencia_compra_oc` o `referencias_compra` con objetos `ref_tip` y `ref_ext`. Cuando se envían ambos formatos, la lista tiene prioridad.
- **Errores.** La API usa `codigo`, `mensaje` y `errores`. Entre las respuestas de negocio se incluyen `400` para errores de validación, `404` para un recurso inexistente, `409` para duplicados o conflictos y `502` para un fallo del adaptador externo al validar una orden.

## Integración con el ERP

Los módulos intercambian datos mediante contratos JSON. Compras conserva la autoridad sobre las órdenes. Cuentas por Pagar administra sus obligaciones y mantiene referencias externas sin claves foráneas entre módulos. Las flechas discontinuas muestran pasos pendientes de conectar.

```mermaid
flowchart LR
    compras["Compras · órdenes y proveedores"]
    receiver["Receptor REST de eventos"]
    service["Servicio de integración"]
    sync["Eventos de orden persistidos"]
    validator["Validación de obligaciones"]
    lookup["Adaptador HTTP de Compras"]
    demo["Adaptador de órdenes simuladas"]
    obligations["Gestión de obligaciones"]
    contableDto["Proyección contable interna"]
    contabilidad["Motor Contable"]
    finanzas["Finanzas"]
    compras -->|"compra.registrada o compra.anulada"| receiver
    receiver --> service
    service -->|"Registra por evento_id"| sync
    sync -->|"Proveedor, moneda e importe autorizado"| validator
    demo -->|"Consulta local de OC"| validator
    lookup -->|"GET pendientes y POST ack"| compras
    lookup -.->|"Consumo programado pendiente"| service
    validator -->|"Comprueba referencia y saldo"| obligations
    obligations -->|"Datos para la proyección"| contableDto
    contableDto -.->|"Publicación por acordar"| contabilidad
    contabilidad -.->|"Información consolidada por acordar"| finanzas
    classDef active fill:#dcfce7,stroke:#15803d,color:#0f172a
    classDef local fill:#e0f2fe,stroke:#0369a1,color:#0f172a
    classDef future fill:#fef3c7,stroke:#b45309,color:#0f172a
    class receiver,service,sync,validator,obligations active
    class lookup,demo local
    class contabilidad,finanzas future
```

### Compras · intercambio disponible

**Recepción.** Compras puede enviar un objeto JSON al `POST /api/integracion/compras/eventos/`. Los dos tipos requieren `evento_id`, `tipo_evento`, `empresa`, `usuario` y `oc_cod`. La empresa debe coincidir con `ERP_CODIGO_EMPRESA`.

| Evento | Campos específicos | Efecto |
|---|---|---|
| `compra.registrada` | `proveedor_doc_tip`, `proveedor_doc_num`, `moneda` (PEN o USD) e `importe_autorizado` como texto decimal. | Persiste una orden en estado `APROBADA` para validar referencias y facturación. |
| `compra.anulada` | Los campos económicos son opcionales. | Persiste la orden como `ANULADA`. Desde ese momento se rechazan altas o cambios que la referencien. Las obligaciones existentes se gestionan mediante su propio flujo. |

```json
{
  "evento_id": "EVT-COMPRAS-0001",
  "tipo_evento": "compra.registrada",
  "empresa": "FSI-UNSA-01",
  "usuario": "integracion.compras",
  "oc_cod": "OC-2026-1000",
  "proveedor_doc_tip": "6",
  "proveedor_doc_num": "20900123451",
  "moneda": "PEN",
  "importe_autorizado": "1000.00"
}
```

El receptor responde `201` para un evento nuevo y `200` con `procesado_previamente: true` si ya existe su `evento_id`. El evento actualiza la referencia de la orden y no crea una obligación. Si la orden autoriza `1000.00` y dos facturas vigentes acumulan `500.00` cada una, se rechaza otro importe positivo con `409 SALDO_OC_EXCEDIDO`. El cálculo se protege con un bloqueo transaccional de PostgreSQL por orden.

**Adaptadores.** `SIMULADO` carga órdenes en memoria y funciona con el maestro referencial local. `HTTP` implementa `GET /api/v1/integracion/eventos?destino=cuentas-por-pagar&estado=P` y `POST /api/v1/integracion/eventos/{id}/ack` hacia Compras, con `X-Empresa` y `X-Usuario`. En ambos modos se consultan primero los eventos persistidos. En modo HTTP, la consulta individual del adaptador aún devuelve `None`. Configurar HTTP no ejecuta el ciclo de consulta y confirmación por sí solo. Cuando una referencia es desconocida, la implementación actual la conserva y omite el control de saldo de esa orden.

### Puntos de conexión para el contrato definitivo

| Cambio | Archivos y puntos concretos |
|---|---|
| Pasar de datos simulados a Compras | En `backend/.env`, configurar `INTEGRACION_COMPRAS_MODO=HTTP`, `COMPRAS_BASE_URL` con la base del servicio de Compras sin la ruta de eventos, `COMPRAS_TIMEOUT_SEG` en segundos y `ERP_CODIGO_EMPRESA`. [`backend/config/settings.py`](backend/config/settings.py) carga los valores y [`backend/cuentas_por_pagar/integraciones/configuracion.py`](backend/cuentas_por_pagar/integraciones/configuracion.py) selecciona el adaptador en `obtener_puerto_compras()`. |
| Ajustar transporte y fuente de órdenes | Adaptar `ComprasHttpAdapter` en [`backend/cuentas_por_pagar/integraciones/adaptadores/compras_http.py`](backend/cuentas_por_pagar/integraciones/adaptadores/compras_http.py) y su interfaz `PuertoCompras` en [`backend/cuentas_por_pagar/integraciones/puertos.py`](backend/cuentas_por_pagar/integraciones/puertos.py). Si se acuerda consulta por código, implementar `consultar_orden()`. Para conservar una demo equivalente, actualizar las órdenes de [`backend/cuentas_por_pagar/integraciones/adaptadores/compras_simulado.py`](backend/cuentas_por_pagar/integraciones/adaptadores/compras_simulado.py). |
| Alinear payload, rutas y reintentos | Ajustar `EventoCompraDTO` y `OrdenCompraExternaDTO` en [`backend/cuentas_por_pagar/integraciones/contratos.py`](backend/cuentas_por_pagar/integraciones/contratos.py), `traducir_evento_compra()` en [`backend/cuentas_por_pagar/integraciones/traductores.py`](backend/cuentas_por_pagar/integraciones/traductores.py) y los serializers de eventos en [`backend/cuentas_por_pagar/serializers.py`](backend/cuentas_por_pagar/serializers.py). Si cambian la ruta o la respuesta, actualizar `EventoCompraAPIView` en [`backend/cuentas_por_pagar/views.py`](backend/cuentas_por_pagar/views.py), [`backend/cuentas_por_pagar/urls.py`](backend/cuentas_por_pagar/urls.py) y [`backend/openapi.yaml`](backend/openapi.yaml). |
| Conectar un consumo automático de Compras | Si se acuerda modalidad pull, un ejecutor debe invocar `obtener_eventos_pendientes()`, persistir cada evento con `procesar_evento_compra()` en [`backend/cuentas_por_pagar/integraciones/servicios_integracion.py`](backend/cuentas_por_pagar/integraciones/servicios_integracion.py) y confirmar con `confirmar_evento()` tras la escritura. Si se acuerda modalidad push, apuntar al endpoint receptor y confirmar autenticación, identidad de empresa y política de reintentos. |
| Resolver el maestro de proveedores | Acordar si se sincroniza el maestro o se consulta un servicio central. El maestro actual se administra con `ProveedorViewSet` en [`backend/cuentas_por_pagar/views.py`](backend/cuentas_por_pagar/views.py) y `registrar_proveedor()` / `actualizar_proveedor()` en [`backend/cuentas_por_pagar/services.py`](backend/cuentas_por_pagar/services.py). Mantener la correspondencia entre tipo y número de documento usados por `validar_facturacion_contra_oc()`. |
| Adaptar la interfaz solo si cambia su contrato | Configurar `VITE_API_URL` en `frontend/.env`. [`frontend/src/api/http.ts`](frontend/src/api/http.ts) usa esa base. Los cambios de rutas o cargas van en [`frontend/src/api/obligaciones.ts`](frontend/src/api/obligaciones.ts) y [`frontend/src/api/proveedores.ts`](frontend/src/api/proveedores.ts), con sus tipos en [`frontend/src/types/obligacion.ts`](frontend/src/types/obligacion.ts) y [`frontend/src/types/proveedor.ts`](frontend/src/types/proveedor.ts). Un cambio de adaptador detrás del mismo contrato REST se resuelve en Backend. |

Si el ERP cambia el origen del navegador, actualizar `CORS_ALLOWED_ORIGINS` en `backend/.env`. Las cabeceras del adaptador identifican el contexto del evento. La autenticación e identidad transversal siguen pendientes de acuerdo bilateral. [Límites del módulo](docs/arquitectura/limites-modulo.md) · [Pruebas de integración con Compras](backend/cuentas_por_pagar/tests/test_integracion_compras.py)

### Contabilidad, Finanzas y Control de Activos

| Módulo | Disponible en esta versión | Qué conectar cuando se defina el contrato |
|---|---|---|
| **Motor Contable** | `ProyeccionContableDTO`, `PuertoContabilidad` y `proyectar_para_motor_contable()` en `contratos.py`, `puertos.py` y `traductores.py` bajo `backend/cuentas_por_pagar/integraciones/`. La proyección incluye obligación, proveedor, comprobante, fechas, moneda, importe, concepto y estado. | Alinear el DTO y el puerto e incorporar el adaptador propuesto `backend/cuentas_por_pagar/integraciones/adaptadores/contabilidad_http.py`. Conectarlo en `backend/cuentas_por_pagar/integraciones/configuracion.py`. Las variables propuestas `CONTABILIDAD_BASE_URL` y `CONTABILIDAD_TIMEOUT_SEG` deberán añadirse a `backend/config/settings.py` y `backend/.env.example` al implementar el transporte. Para publicar cambios, conectar los puntos de alta, edición y anulación de `backend/cuentas_por_pagar/services.py` después de confirmar la transacción. |
| **Finanzas** | Puede evaluar la consulta de obligaciones y saldos mediante la API REST del módulo. HU-01 carece de puerto, adaptador, endpoint y variables específicas para Finanzas. | Acordar si Finanzas consumirá un contrato propio o información consolidada desde Contabilidad. Si requiere integración directa, definir el DTO y el puerto en `backend/cuentas_por_pagar/integraciones/contratos.py` y `backend/cuentas_por_pagar/integraciones/puertos.py` y decidir allí el transporte y sus variables. |
| **Control de Activos** | `ProyeccionActivoFijoDTO`, `PuertoControlActivos` y `proyectar_para_control_activos()` entregan datos de la obligación y referencias de compra. | Confirmar DTO y transporte con el otro módulo. La [guía de integración técnica](docs/desarrollo/arquitectura.md) describe el adaptador propuesto `backend/cuentas_por_pagar/integraciones/adaptadores/control_activos_http.py` y la configuración prevista. |

En Contabilidad y Control de Activos las proyecciones son estructuras internas. La publicación a servicios externos, así como los pagos, reversos y asientos, quedan fuera de la operación de HU-01.

## Equipo

| Integrante | Rol | GitHub |
|---|---|---|
| Camargo Hilachoque, Romina Giuliana | DevOps, análisis de Odoo e investigación tecnológica | `@romich1307` |
| Guillen Valcarcel, Daniel Josue | Arquitectura de software e integración técnica | `@DanielJosueGuillenValcarcel` |
| Hatches Curo, José León Enrique | Scrum Master, coordinación y seguimiento | `@LeonHatches` |
| Luque Guevara, Fernando Gerson | Backend, diccionario de datos y API | `@luqueGG` |
| Mengoa Valeriano, Brigitte Noelia | Patrones de diseño e investigación | `@NoeliaMengoa` |
| Morocco Saico, José Manuel | Frontend, bocetos e integración de la interfaz | `@JoseMorocco` |
| Solsol Choque, Fernando Rafael | Product Owner y criterios de aceptación | `@Fernando-Solsol` |
| Velazque Quispe, Flor de Liz | QA, pruebas y verificación de correcciones | `@Deliz23` |

[Documentación por especialidad](docs/desarrollo/README.md) · [Plan del primer CRUD](docs/planificacion/primer-crud.md) · [Guía de colaboración](CONTRIBUTING.md)
