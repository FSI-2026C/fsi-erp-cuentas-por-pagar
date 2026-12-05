# Diagrama de componentes del backend — Cuentas por Pagar

Nivel 3 del modelo C4 dentro de `backend/cuentas_por_pagar/` y su integración con la configuración global `backend/config/`.

## Diagrama de componentes

```mermaid
flowchart TB
    config["config/ (settings.py, urls.py, drf-spectacular)"]
    urls["urls.py (SimpleRouter + rutas API)"]
    views["views.py (ObligacionViewSet, ProveedorViewSet, CatalogoAPIView, SaludAPIView, EventoCompraAPIView)"]
    pag["pagination.py (ObligacionPagination)"]
    ser["serializers.py (Read, Create, Update, Anular, Filtros, EventoCompra)"]
    exc["exceptions.py (manejador_excepciones, traducir_integridad, ErrorNegocio)"]
    srv["services.py (registrar_obligacion, modificar_obligacion, anular_obligacion, proveedores)"]
    norm["normalizadores.py (normalizar_serie, normalizar_numero, construir_huella_alta)"]
    int_srv["integraciones/servicios_integracion.py (validar_facturacion_contra_oc, procesar_evento_compra)"]
    int_prt["integraciones/puertos.py + contratos.py + configuracion.py"]
    int_trad["integraciones/traductores.py (traducir_evento_compra, proyecciones)"]
    int_adp["integraciones/adaptadores/ (ComprasSimuladoAdapter, ComprasHttpAdapter)"]
    mdl["models.py (Obligacion, ObligacionQuerySet, Proveedor, RefCompra, HuellaAltaObligacion, RegistroEventoIntegracion, Catalogos)"]
    pg[("PostgreSQL (f1z_*, f1m_*, f1t_*)")]

    config --> urls
    config --> exc
    urls --> views
    views --> pag
    views --> ser
    views --> srv
    views --> int_srv
    views --> mdl
    ser --> srv
    ser --> norm
    srv --> norm
    srv --> exc
    srv --> int_srv
    srv --> mdl
    int_srv --> int_prt
    int_srv --> int_trad
    int_srv --> exc
    int_srv --> mdl
    int_prt --> int_adp
    int_adp --> int_trad
    mdl --> pg
```

## Responsabilidad de cada componente

| Componente | Archivo(s) | Qué encapsula |
|---|---|---|
| **Configuración raíz** | `backend/config/settings.py`, `backend/config/urls.py` | CORS (incluye cabecera `idempotency-key`), registro del manejador global de excepciones, `SPECTACULAR_SETTINGS` y parámetros de integración externa. |
| **Enrutamiento y vistas** | `urls.py`, `views.py`, `pagination.py` | Endpoints `/api/salud/`, `/api/catalogos/...`, `/api/proveedores/`, `/api/obligaciones/` (sin `DELETE`, con acción `POST anular/`), `/api/integracion/compras/eventos/` y fallback `RutaApiNoEncontrada`. |
| **Serialización y entrada** | `serializers.py` | Contratos DTO de entrada/salida, coerción de decimales a texto (`coerce_to_string=True`), coincidencia `obl_sol_cod` / `Idempotency-Key` y esquemas polimórficos de eventos de Compras. |
| **Normalización y errores** | `normalizadores.py`, `exceptions.py` | Limpieza canónica documental, construcción de huella JSON y traducción uniforme de errores de negocio e `IntegrityError` al esquema `{codigo, mensaje, errores}`. |
| **Servicios de dominio** | `services.py` | Transacciones atómicas, generación correlativa segura con `_bloquear_altas`, `select_for_update()`, validación de inmutabilidad (`RE_OblInmut`), idempotencia y anulación lógica. |
| **Integraciones** | `integraciones/*.py` | Aislamiento Puerto–Adaptador–Traductor para Compras, proyecciones inmutables para Control de Activos y Motor Contable, y bloqueo consultivo por `cxp:oc:{oc_cod}`. |
| **Persistencia y consultas** | `models.py` | Modelos ORM, `ObligacionQuerySet` (`filtrar`, `con_saldo`, `vigentes`, `vencidas`, `anuladas`, `por_token`) y restricciones PostgreSQL. |

## Referencias

- [Modelo entidad-relación](modelo-datos.md)
- [Diagrama de contenedores](c4-contenedores.md)
- [ADR-008: Capa de servicios transaccional](../decisiones/ADR-008-capa-servicios-transaccional.md)
- [ADR-009: Puertos y adaptadores](../decisiones/ADR-009-puertos-adaptadores-integracion.md)
