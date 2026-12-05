# Patrón Puerto–Adaptador–Traductor para integración externa

**Estado:** Implementada internamente con **contratos preliminares (pendientes de acuerdo bilateral)** (`T-18`, `#19`).

## 1. Problema que resuelve

El módulo de Cuentas por Pagar necesita validar facturación contra órdenes de compra, recibir eventos de Compras y exponer proyecciones para Control de Activos y Motor Contable, sin acoplar `services.py` ni el modelo `Obligacion` a rutas HTTP, formatos JSON ni convenciones externas que todavía no cuentan con contrato bilateral firmado con los demás equipos del ERP.

## 2. Solución aplicada

El paquete `backend/cuentas_por_pagar/integraciones/` implementa arquitectura hexagonal / anti-corrupción:

- **Contratos internos inmutables (`contratos.py`):** dataclasses congeladas (`frozen=True`) para aislar DTOs externos y proyecciones.
- **Puertos (`puertos.py`):** interfaces basadas en `typing.Protocol` (`PuertoCompras`, `PuertoControlActivos`, `PuertoContabilidad`).
- **Traductores anti-corrupción (`traductores.py`):** validan y convierten payloads externos al dominio interno (`traducir_evento_compra`) y generan proyecciones de lectura desacopladas (`proyectar_para_control_activos`, `proyectar_para_motor_contable`).
- **Adaptadores sustituibles (`adaptadores/`):** `ComprasSimuladoAdapter` (órdenes deterministas y cola en memoria) y `ComprasHttpAdapter` (transporte HTTP preliminar).
- **Fábrica por configuración (`configuracion.py`):** `obtener_puerto_compras()` selecciona el adaptador según `settings.INTEGRACION_COMPRAS_MODO` (`SIMULADO` o `HTTP`).
- **Coordinación transaccional (`servicios_integracion.py`):** `validar_facturacion_contra_oc` y `procesar_evento_compra` serializan por orden de compra en PostgreSQL mediante `pg_advisory_xact_lock` (`cxp:oc:{oc_cod}`).

> **Nota sobre contratos preliminares:** Los DTOs (`OrdenCompraExternaDTO`, `EventoCompraDTO`, `ProyeccionActivoFijoDTO`, `ProyeccionContableDTO`), la ruta interna `POST /api/integracion/compras/eventos/`, las rutas y cabeceras de `ComprasHttpAdapter` (`X-Empresa`, `X-Usuario`) y los códigos de conflicto (`ORDEN_COMPRA_ANULADA`, `MONEDA_OC_NO_COINCIDE`, `PROVEEDOR_OC_NO_COINCIDE`, `SALDO_OC_EXCEDIDO`) son **propuestas internas preliminares, sujetas a confirmación bilateral** con Compras, Control de Activos y Motor Contable.

## 3. Ubicación exacta en el código

| Archivo | Elementos reales | Estado contractual |
|---|---|---|
| `backend/cuentas_por_pagar/integraciones/contratos.py` | `OrdenCompraExternaDTO`, `EventoCompraDTO`, `ProyeccionActivoFijoDTO`, `ProyeccionContableDTO`, `EstadoOrden`, `TipoEventoCompra`, `PATRON_IMPORTE_AUTORIZADO` | Preliminar (pendiente de acuerdo bilateral) |
| `backend/cuentas_por_pagar/integraciones/puertos.py` | `PuertoCompras`, `PuertoControlActivos`, `PuertoContabilidad` | Preliminar (pendiente de acuerdo bilateral) |
| `backend/cuentas_por_pagar/integraciones/configuracion.py` | `obtener_puerto_compras()` | Implementado en CxP |
| `backend/cuentas_por_pagar/integraciones/adaptadores/compras_simulado.py` | `ComprasSimuladoAdapter` (`OC-2026-1000`, `OC-2026-0999`, `OC-2026-2000`) | Simulador interno de pruebas |
| `backend/cuentas_por_pagar/integraciones/adaptadores/compras_http.py` | `ComprasHttpAdapter` (`ruta_eventos = "/api/v1/integracion/eventos"`) | Propuesta HTTP sustituible |
| `backend/cuentas_por_pagar/integraciones/traductores.py` | `traducir_evento_compra`, `proyectar_para_control_activos`, `proyectar_para_motor_contable` | Preliminar (pendiente de acuerdo bilateral) |
| `backend/cuentas_por_pagar/integraciones/servicios_integracion.py` | `validar_facturacion_contra_oc`, `procesar_evento_compra`, `_consultar_orden_sincronizada`, `_bloquear_orden` | Implementado en CxP; sujeto a reglas acordadas |

## 4. Extracto de implementación real

```python
class PuertoCompras(Protocol):
    def consultar_orden(self, oc_cod: str) -> OrdenCompraExternaDTO | None: ...

    def obtener_eventos_pendientes(self) -> list[EventoCompraDTO]: ...

    def confirmar_evento(self, evento_id: str) -> None: ...
```

```python
def obtener_puerto_compras() -> PuertoCompras:
    """Construye el adaptador con la configuración vigente del entorno."""
    modo = settings.INTEGRACION_COMPRAS_MODO
    if modo == "SIMULADO":
        return ComprasSimuladoAdapter()
    if modo == "HTTP":
        return ComprasHttpAdapter(
            base_url=settings.COMPRAS_BASE_URL,
            timeout=settings.COMPRAS_TIMEOUT_SEG,
            empresa=settings.ERP_CODIGO_EMPRESA,
        )
    raise ErrorIntegracionExterna("El modo de integración de Compras es inválido.")
```

## 5. Pruebas que lo verifican

- `backend/cuentas_por_pagar/tests/test_integracion_compras.py`: valida facturación contra OC, concurrencia con bloqueos consultivos, recepción idempotente de eventos, transporte HTTP simulado con `urlopen`, traducción a `502 INTEGRACION_NO_DISPONIBLE` y proyecciones inmutables.
- `backend/cuentas_por_pagar/tests/test_patrones.py`: comprueba la sustituibilidad de adaptadores sobre `PuertoCompras`, la selección por configuración y el comportamiento anti-corrupción de `traductores.py`.

## 6. Límites y cuándo no usarlo

- `services.py` no debe importar directamente `ComprasSimuladoAdapter` ni `ComprasHttpAdapter`; invoca únicamente `validar_facturacion_contra_oc` en `servicios_integracion.py`.
- No debe agregarse lógica HTTP dentro de `traductores.py` ni lógica de dominio de Compras dentro de `ComprasHttpAdapter`; al firmarse cada contrato bilateral solo deben ajustarse los adaptadores y traductores correspondientes (ver [docs/desarrollo/arquitectura.md](../../desarrollo/arquitectura.md#4-consideraciones-para-la-integración)).
