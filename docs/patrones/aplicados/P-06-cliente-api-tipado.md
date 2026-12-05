# P-06 — Cliente API tipado del frontend

**Estado:** Implementada en el módulo (`HU-01`).  
**Reglas asociadas:** `RE_OblImpPos`, `RE_DocNumCan`.

## 1. Problema que resuelve

Si cada pantalla o componente construyera peticiones `fetch` por su cuenta, repetiría la URL base (`VITE_API_URL`), cabeceras JSON, análisis de errores estructurados de DRF y codificación de parámetros de consulta. Además, operar montos decimales como `number` en JavaScript introduciría errores de precisión de punto flotante frente al tipo `NUMERIC(14,2)` del backend.

## 2. Solución aplicada

Toda comunicación con el backend se encapsula en dos carpetas del frontend (`frontend/src/types/` y `frontend/src/api/`):

- **Contratos TypeScript (`src/types/`):** reflejan exactamente los DTOs de la API (`obligacion.ts`, `proveedor.ts`, `catalogo.ts`, `api.ts`), declarando todos los importes (`obl_imp`, `total_pagado`, `saldo`) como `string`.
- **Puerta de enlace HTTP (`src/api/http.ts`):** `http<T>()` centraliza `fetch`, cabeceras `Accept` y `Content-Type`, soporte de `AbortSignal`, manejo de `204 No Content`, y conversión uniforme de errores HTTP o de red en `ApiError`. `extraerErroresCampo()` descompone `ErrorApiPayload` (`codigo`, `mensaje`, `errores`) en mensajes generales y errores por campo para los formularios.
- **Módulos por recurso (`src/api/`):** `obligacionesApi`, `proveedoresApi` y `catalogosApi` exponen funciones tipadas usando `http<T>` y `conConsulta()`.

## 3. Ubicación exacta en el código

| Archivo | Símbolos principales | Responsabilidad |
|---|---|---|
| `frontend/src/types/api.ts` | `ErrorApiPayload` | Forma estándar de error del backend (`codigo`, `mensaje`, `errores`). |
| `frontend/src/types/obligacion.ts` | `Obligacion`, `ObligacionPaginada`, `ObligacionNuevaPayload`, `ObligacionEdicionPayload`, `AnularObligacionPayload`, `FiltrosObligacion`, `RefCompra` | Contratos tipados del recurso obligaciones con importes en `string`. |
| `frontend/src/types/proveedor.ts` | `EstadoRegistro`, `ProveedorPayload`, `Proveedor` | Tipos del maestro local de proveedores. |
| `frontend/src/types/catalogo.ts` | `TipoComprobante`, `Moneda`, `MedioPago`, `Banco` | Tipos de los catálogos referenciales. |
| `frontend/src/api/http.ts` | `ApiError`, `http<T>`, `conConsulta`, `extraerErroresCampo` | Cliente HTTP único, constructor de query strings y normalizador de errores. |
| `frontend/src/api/obligaciones.ts` | `obligacionesApi` (`listar`, `obtener`, `crear`, `actualizar`, `anular`) | Operaciones tipadas sobre `/obligaciones/`. |
| `frontend/src/api/proveedores.ts` | `proveedoresApi` (`listar`, `crear`, `actualizar`) | Operaciones tipadas sobre `/proveedores/`. |
| `frontend/src/api/catalogos.ts` | `catalogosApi` (`listarTiposComprobante`, `listarMonedas`) | Consulta tipada de `/catalogos/tipos-comprobante/` y `/catalogos/monedas/`. |

## 4. Extracto de implementación real

```ts
export const obligacionesApi = {
  listar: (filtros: FiltrosObligacion, signal?: AbortSignal) =>
    http<ObligacionPaginada>(conConsulta(ruta, { ...filtros }), { signal }),
  obtener: (cod: string, signal?: AbortSignal) => http<Obligacion>(detalle(cod), { signal }),
  crear: (datos: ObligacionNuevaPayload) =>
    http<Obligacion>(ruta, { method: "POST", body: JSON.stringify(datos) }),
  actualizar: (cod: string, cambios: ObligacionEdicionPayload) =>
    http<Obligacion>(detalle(cod), { method: "PATCH", body: JSON.stringify(cambios) }),
  anular: (cod: string, payload: AnularObligacionPayload) =>
    http<Obligacion>(`${detalle(cod)}anular/`, { method: "POST", body: JSON.stringify(payload) }),
};
```

## 5. Pruebas que lo verifican

- `frontend/src/__tests__/http.test.ts`: verifica codificación de filtros en `obligacionesApi.listar`, preservación de `ApiError` (`status`, `codigo`, `mensaje`, `errores`), funcionamiento de `extraerErroresCampo()` y normalización de errores de red (`ERROR_RED`) y respuestas sin JSON (`HTTP_503`).
- `frontend/src/__tests__/pantallas.test.tsx`: comprueba el consumo integrado de `obligacionesApi`, `catalogosApi` y `proveedoresApi` desde las páginas mediante `fetch` simulado.

## 6. Límites y cuándo no usarlo

- Las páginas (`src/pages/`) y componentes (`src/components/`) no deben invocar `fetch` directamente ni construir rutas manualmente fuera de `src/api/`.
- El tipado en TypeScript valida la compilación estática (`tsc --noEmit`), pero no sustituye las validaciones de negocio del backend ni las restricciones de PostgreSQL.
