# ADR-009: Puertos y adaptadores para integración externa

- **Estado:** Aceptada — implementada en el módulo *(los DTO, rutas HTTP y cabeceras externas tienen estado Propuesta — pendiente de contrato bilateral)*
- **Fecha:** 2026-12-04

## Contexto

En el cierre técnico (`T-18`, `#19`) el módulo requiere preparar su integración con **Compras**, **Control de Activos** y **Motor Contable** sin que existan aún contratos bilaterales firmados con dichos equipos. Acoplar `services.py` o `models.py` directamente a clientes HTTP o payloads externos sin confirmar obligaría a modificar el núcleo del CRUD cuando los contratos definitivos se acuerden.

## Decisión

Aislar toda frontera externa mediante el patrón **Puerto–Adaptador–Traductor** (Arquitectura Hexagonal + *Anti-Corruption Layer*) dentro del paquete `backend/cuentas_por_pagar/integraciones/`:

1. **Contratos internos inmutables (`contratos.py`):** define `OrdenCompraExternaDTO`, `EventoCompraDTO`, `ProyeccionActivoFijoDTO` y `ProyeccionContableDTO` (`@dataclass(frozen=True)`), además de `EstadoOrden`, `TipoEventoCompra` y `PATRON_IMPORTE_AUTORIZADO`.
2. **Puertos (`puertos.py`):** declara las interfaces `typing.Protocol` `PuertoCompras`, `PuertoControlActivos` y `PuertoContabilidad`.
3. **Adaptadores de Compras (`adaptadores/`):** `ComprasSimuladoAdapter` ofrece órdenes deterministas y cola en memoria para desarrollo y pruebas; `ComprasHttpAdapter` implementa transporte HTTP preliminar con `X-Empresa`, `X-Usuario` y `timeout`, traduciendo fallos de red/HTTP/formato a `ErrorIntegracionExterna` (`502 INTEGRACION_NO_DISPONIBLE`).
4. **Traductores y configuración (`traductores.py`, `configuracion.py`):** `traducir_evento_compra` valida y convierte payloads externos en `EventoCompraDTO`; `proyectar_para_control_activos` y `proyectar_para_motor_contable` construyen proyecciones de solo lectura desde `Obligacion`; `obtener_puerto_compras()` selecciona el adaptador según `settings.INTEGRACION_COMPRAS_MODO` (`SIMULADO` o `HTTP`).

## Consecuencias

### Positivas

- Permite probar y demostrar el flujo integrado en modo `SIMULADO` sin depender de servicios externos activos.
- Localiza los cambios futuros tras firmar contratos bilaterales exclusivamente en `integraciones/` y los serializers de entrada de eventos, preservando `Obligacion` y el flujo base de HU-01.

### Negativas

- Añade módulos de indirección y DTO preliminares cuyo mapeo debe mantenerse sincronizado con las definiciones definitivas de cada equipo.

## Alternativas consideradas

- **Llamadas HTTP directas con `urllib` dentro de `services.py`:** descartada porque acopla la lógica transaccional del CRUD a rutas, cabeceras y esquemas aún no confirmados.
- **No modelar interfaces para Control de Activos ni Motor Contable hasta fases posteriores:** descartada porque las proyecciones de lectura permiten validar tempranamente qué datos requiere cada equipo consumidor sin emitir escrituras prematuras.

## Ubicación en el código

- `backend/cuentas_por_pagar/integraciones/contratos.py`
- `backend/cuentas_por_pagar/integraciones/puertos.py`
- `backend/cuentas_por_pagar/integraciones/configuracion.py` (`obtener_puerto_compras`)
- `backend/cuentas_por_pagar/integraciones/traductores.py`
- `backend/cuentas_por_pagar/integraciones/adaptadores/compras_simulado.py`
- `backend/cuentas_por_pagar/integraciones/adaptadores/compras_http.py`
- `backend/config/settings.py` (`INTEGRACION_COMPRAS_MODO`, `COMPRAS_BASE_URL`, `COMPRAS_TIMEOUT_SEG`, `ERP_CODIGO_EMPRESA`)

## Referencias

- [Arquitectura de integración externa](../../desarrollo/arquitectura.md)
- [Límites del módulo](../limites-modulo.md)
- [Arquitectura del módulo](../ARQUITECTURA.md)
