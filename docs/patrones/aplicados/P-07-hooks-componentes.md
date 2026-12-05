# P-07 — Hooks personalizados y componentes de presentación

**Estado:** Implementada en el módulo (`HU-01`).  
**Reglas asociadas:** `RE_OblInmut`, `RE_OblAnuCoh`, `RE_TipDocAct`.

## 1. Problema que resuelve

Mezclar llamadas asíncronas a la API, manejo de `AbortController`, paginación y control de errores dentro de tablas o formularios acopla la presentación visual al ciclo de vida HTTP, dificulta reutilizar componentes y complica las pruebas unitarias de la interfaz.

## 2. Solución aplicada

El frontend separa la obtención y mutación de datos en `frontend/src/hooks/`, los bloques visuales reutilizables en `frontend/src/components/` y la composición de cada ruta en `frontend/src/pages/`:

- **Primitiva común `useConsulta` (`src/hooks/useConsulta.ts`):** gestiona `cargando`, `datos`, `error`, cancelación automática mediante `AbortController` y recarga incremental por versión (`useReducer`).
- **Hooks de recurso (`useObligaciones`, `useObligacion`, `useCatalogos`, `useProveedores`):** envuelven `useConsulta` con las llamadas de `src/api/` y estado local de filtros/paginación (`TAMANO_PAGINA = 8`).
- **Componentes de presentación (`src/components/`):** reciben únicamente `props` y callbacks (`TablaObligaciones`, `FiltrosObligaciones`, `EstadoBadge`, `EstadoListado`, `Campo`, `Dato`, `LayoutErp`), salvo `ModalAnularObligacion` que gestiona localmente la validación y envío de su propio diálogo modal mediante `confirmar`.
- **Páginas (`src/pages/`):** conectan hooks, componentes y navegación por fragmento (`ListadoObligacionesPage`, `FormularioObligacionPage`, `DetalleObligacionPage`, `ProveedoresPage`).

## 3. Ubicación exacta en el código

| Capa | Archivos / Símbolos | Responsabilidad |
|---|---|---|
| Hooks | `frontend/src/hooks/useConsulta.ts` (`useConsulta`) | Ciclo de consulta asíncrona con `AbortController`, recarga y extracción de mensaje de error. |
| Hooks | `frontend/src/hooks/useObligaciones.ts` (`useObligaciones`, `useObligacion`, `TAMANO_PAGINA`) | Estado de filtros/paginación del listado, consulta de detalle y anulación. |
| Hooks | `frontend/src/hooks/useCatalogos.ts` (`useCatalogos`) | Carga paralela de tipos de comprobante y monedas activas. |
| Hooks | `frontend/src/hooks/useProveedores.ts` (`useProveedores`) | Búsqueda, filtro por estado y mutaciones de proveedores. |
| Componentes | `TablaObligaciones`, `FiltrosObligaciones`, `EstadoBadge`, `EstadoListado`, `Campo`, `Dato`, `LayoutErp`, `ModalAnularObligacion` | Presentación accesible (ARIA), badges diferenciados de estado/vencimiento/pago y diálogo de confirmación de anulación. |
| Páginas | `ListadoObligacionesPage`, `FormularioObligacionPage`, `DetalleObligacionPage`, `ProveedoresPage` | Composición de vistas, idempotencia de formulario (`crypto.randomUUID()`) y bloqueo visual de `RE_OblInmut`. |

## 4. Extracto de implementación real

```ts
export function useConsulta<T>(cargar: (signal: AbortSignal) => Promise<T>, habilitada = true) {
  const [version, recargar] = useReducer((actual: number) => actual + 1, 0);
  const [respuesta, setRespuesta] = useState<{
    cargar: typeof cargar;
    version: number;
    datos?: T;
    error?: string;
  }>();

  useEffect(() => {
    if (!habilitada) return;
    const controlador = new AbortController();
    void cargar(controlador.signal).then(
      (datos) => {
        if (!controlador.signal.aborted) setRespuesta({ cargar, version, datos });
      },
      (error: unknown) => {
        if (!controlador.signal.aborted) {
          setRespuesta({ cargar, version, error: extraerErroresCampo(error).mensajeGeneral });
        }
      },
    );
    return () => controlador.abort();
  }, [cargar, version, habilitada]);

  const actual = habilitada && respuesta?.cargar === cargar && respuesta.version === version ? respuesta : undefined;
  return { datos: actual?.datos, error: actual?.error, cargando: habilitada && !actual, recargar };
}
```

## 5. Pruebas que lo verifican

- `frontend/src/__tests__/useConsulta.test.tsx`: verifica estados de carga, éxito, error (`ApiError` y error genérico), recarga, deshabilitación (`habilitada=false`) y aborto al desmontar.
- `frontend/src/__tests__/pantallas.test.tsx`: verifica el comportamiento de `ListadoObligacionesPage`, `FormularioObligacionPage` y `ModalAnularObligacion`.

## 6. Límites y cuándo no usarlo

- No se incorpora un gestor de estado global (Redux, Zustand) mientras las vistas sigan desacopladas por recurso y no compartan estado complejo entre pantallas simultáneas.
- La función `cargar` entregada a `useConsulta` debe mantenerse estable (`useCallback` o función de módulo) para evitar cancelaciones y reintentos innecesarios en cada renderizado.
