# ADR-012: Frontend SPA con enrutamiento por fragmento

- **Estado:** Aceptada — implementada en el módulo *(sobre el stack React 18 / Vite 6 / TypeScript / Tailwind 4 Confirmada por el equipo)*
- **Fecha:** 2026-12-04

## Contexto

La interfaz web (`frontend/`) se ejecuta como aplicación de una sola página (*SPA*) desacoplada del backend Django REST Framework, cubriendo cinco vistas principales: listado de obligaciones, registro, edición controlada, detalle y maestro referencial de proveedores (`T-14` y `T-17`).

Al desplegar o previsualizar compilaciones estáticas (`vite build` / `dist/`) sin configuración especial de reescritura de rutas en el servidor web, las rutas basadas en `History API` fallan al recargar una URL profunda como `/obligaciones/OBL-2026-0001`. Asimismo, el proyecto busca mantener mínimas dependencias de ejecución (`frontend/package.json` declara únicamente `react` y `react-dom`).

## Decisión

Implementar **enrutamiento por fragmento (`location.hash`)** sin dependencias externas de ruteo:

1. `frontend/src/utils/rutas.ts` define la unión discriminada `Ruta` y la función pura `resolverRuta(hash, busqueda)`, reconociendo `#/obligaciones`, `#/obligaciones/registrar`, `#/obligaciones/{codigo}`, `#/obligaciones/{codigo}/editar` y `#/proveedores` (y preservando el parámetro `estado` para vistas diagnósticas `vacio`, `carga` y `error`), además de `urlObligacion` con `encodeURIComponent`.
2. `frontend/src/App.tsx` se suscribe a `hashchange` mediante el hook nativo `useSyncExternalStore` y delega el renderizado en `LayoutErp` y las páginas de `src/pages/`.
3. El acceso al backend queda encapsulado en `src/api/http.ts` (`http`, `ApiError`, `conConsulta`, `extraerErroresCampo`) y los hooks `src/hooks/` (`useConsulta`, `useObligaciones`, `useCatalogos`, `useProveedores`), manteniendo los montos como `string`.

## Consecuencias

### Positivas

- Permite navegación atrás/adelante del navegador y enlaces profundos compartibles sobre cualquier servidor estático sin reglas de *fallback* hacia `index.html`.
- Elimina dependencias de terceros para ruteo y reduce el tamaño del paquete compilado.
- Facilita probar `resolverRuta` y las pantallas de manera aislada con `Vitest`.

### Negativas

- Las URL muestran el prefijo `#/`.
- Si el portal integrador del ERP exige enrutamiento basado en rutas limpias (`History API`) al unificar módulos en producción, deberá reemplazarse `resolverRuta` y los enlaces `href="#/..."` de `LayoutErp` y las páginas por el adaptador del *shell* común.

## Alternativas consideradas

- **Incorporar `react-router-dom` con `BrowserRouter`:** descartada por agregar una dependencia externa para cinco rutas fijas y exigir configuración de *rewrite* en servidores estáticos o proxy.
- **Estado interno de vista en `App.tsx` sin sincronización en URL:** descartada porque rompería el botón de retroceso del navegador y los enlaces directos a detalle o edición.

## Ubicación en el código

- `frontend/src/App.tsx`
- `frontend/src/utils/rutas.ts` (`resolverRuta`, `urlObligacion`, `Ruta`)
- `frontend/src/components/LayoutErp.tsx`
- `frontend/src/api/http.ts`
- `frontend/src/hooks/useObligaciones.ts`
- `frontend/package.json`

## Referencias

- [Guía de implementación](../GUIA_IMPLEMENTACION.md)
- [Documentación del frontend](../../desarrollo/frontend.md)
- [Patrones de diseño](../../patrones/PATRONES_DISENO.md)
