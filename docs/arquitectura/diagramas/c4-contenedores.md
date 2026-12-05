# Diagrama de contenedores C4 — Cuentas por Pagar

Nivel 2 del modelo C4. Describe los contenedores de ejecución en desarrollo/pruebas locales y el límite hacia el servicio externo preliminar de Compras.

## Diagrama de contenedores

```mermaid
flowchart LR
    usuario["Operador de Cuentas por Pagar"]
    spa["Frontend SPA · React 18 + Vite 6 + TypeScript + Tailwind 4 (frontend/)"]
    api["Backend API · Django 6.1 + DRF 3.18 + drf-spectacular (backend/)"]
    db[("Base de datos · PostgreSQL (cxp_erp_fsi)")]
    compras_ext["Servicio Compras externo (Propuesta HTTP · pendiente de contrato)"]

    usuario -- "Navegador web · Hash routing (#/obligaciones)" --> spa
    spa -- "HTTPS/HTTP · JSON REST (/api/ + Idempotency-Key)" --> api
    api -- "ORM Django + pg_advisory_xact_lock (SQL)" --> db
    api -. "HTTP GET/POST preliminar (modo HTTP) · o ComprasSimuladoAdapter en memoria" .-> compras_ext
```

## Inventario de contenedores

| Contenedor | Tecnología | Ubicación / Puerto local | Responsabilidad principal |
|---|---|---|---|
| **Frontend SPA** | React 18, Vite 6, TypeScript estricto, Tailwind CSS 4 | `frontend/` (`http://localhost:5173`, proxy `/api` o `VITE_API_URL`) | Renderiza pantallas del CRUD y proveedores, mantiene el token UUID de alta, valida formatos de UI y formatea importes como `string`. |
| **Backend API** | Python 3.12, Django 6.1, DRF 3.18, `drf-spectacular`, `django-cors-headers` | `backend/` (`http://localhost:8000/api/`, Swagger en `/api/docs/`) | Expone endpoints REST, ejecuta validaciones y reglas transaccionales en `services.py`, traduce errores a JSON uniforme y aísla integraciones en `integraciones/`. |
| **Base de datos** | PostgreSQL (`NUMERIC(14,2)`, `jsonb`, índices parciales, `advisory locks`) | `localhost:5432` (`DB_NAME`, usuario/clave por variables de entorno) | Persiste tablas `f1z_*`, `f1m_*` y `f1t_*`, garantiza restricciones `PK`/`FK`/`UNIQUE`/`CHECK` y coordina bloqueos consultivos transaccionales. |
| **Servicio Compras externo** | REST JSON preliminar | Configurable mediante `INTEGRACION_COMPRAS_MODO`, `COMPRAS_BASE_URL` | **Pendiente de contrato bilateral.** En modo `SIMULADO` se resuelve en memoria dentro del contenedor Backend; en modo `HTTP` consulta eventos pendientes (`GET`) y confirma (`POST ack`). |

## Referencias

- [Arquitectura del módulo](../ARQUITECTURA.md)
- [Guía de implementación](../GUIA_IMPLEMENTACION.md)
- [ADR-012: Frontend SPA con enrutamiento por fragmento](../decisiones/ADR-012-frontend-spa-enrutamiento-fragmento.md)
