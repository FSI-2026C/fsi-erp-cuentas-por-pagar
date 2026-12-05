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
