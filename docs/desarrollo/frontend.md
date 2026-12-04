# Frontend — Pantallas, Integración API y Experiencia Operativa (T-14 / T-17)

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** José Manuel Morocco Saico (`JoseMorocco`) — Frontend  
**Tareas asociadas:** [T-14 (#15)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/15), [T-17 (#18)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/18)

## 1. Responsabilidad y alcance

Implementar el módulo visual de Cuentas por Pagar en React, Vite, TypeScript estricto y Tailwind CSS fiel a los bocetos de [T-09](../bocetos/README.md) y a los criterios de [HU-01](producto.md), conectando listado, registro, modificación controlada, vista de detalle, anulación lógica y gestión referencial de proveedores con la API REST de Django sin depender de datos ficticios en el flujo principal.

## 2. Implementación actual

El listado consulta `GET /api/obligaciones/` con paginación de ocho registros por página y distingue el estado persistido de la obligación (`REGISTRADA` / `ANULADA`), la condición de vencimiento (`VIGENTE` / `VENCIDA`) y el estado de pago derivado (`PENDIENTE` / `PARCIAL` / `PAGADA`). Los filtros cubren búsqueda textual, estado, vencimiento, moneda, tipo de comprobante, estado de pago e intervalos de fechas, con desplazamiento horizontal en resoluciones estrechas.

El formulario de registro genera `obl_sol_cod` mediante `crypto.randomUUID()` al abrir la vista y conserva el token durante reintentos para preservar idempotencia. La obligatoriedad del campo `Serie` responde dinámicamente a `doc_req_ser` del catálogo. En modo edición se envía `PATCH` únicamente con los campos modificados y se mantienen bloqueados `proveedor`, `moneda` e `obl_imp` (`RE_OblInmut`); cuando existen pagos vigentes también se bloquea la modificación del comprobante. El diálogo de anulación exige motivo de 10 a 500 caracteres y muestra conflictos de negocio directamente en el modal. La pantalla de proveedores permite buscar, registrar y cambiar estado validando RUC (11 dígitos) y DNI (8 dígitos) como cadenas textuales.

## 3. Componentes y archivos relevantes

| Ruta | Función |
|---|---|
| `frontend/src/App.tsx`, `src/utils/rutas.ts` | Enrutamiento por fragmento con soporte de navegación del navegador. |
| `frontend/src/pages/` | `ListadoObligacionesPage`, `FormularioObligacionPage`, `DetalleObligacionPage` y `ProveedoresPage`. |
| `frontend/src/components/`, `src/index.css` | Estructura ERP, filtros, tabla operativa, badges diferenciados, estados y modal de anulación. |
| `frontend/src/types/`, `src/api/` | Contratos TypeScript con importes en `string`, cliente `http.ts` y normalización de errores (`P-06`). |
| `frontend/src/hooks/` | `useConsulta`, `useObligaciones`, `useCatalogos` y `useProveedores` (`P-07`). |
| `frontend/src/utils/formato.ts`, `src/utils/validacion.ts` | Formateo decimal exacto sin aritmética de punto flotante, fechas civiles y validaciones de formulario. |
| `frontend/src/__tests__/` | Pruebas unitarias y de componentes con Vitest y Testing Library. |

## 4. Consideraciones para la integración

- La URL de la API se configura mediante `VITE_API_URL` (`frontend/.env.example`, valor por defecto `http://localhost:8000/api`) o mediante el proxy `/api` configurado en `frontend/vite.config.ts`.
- Los montos `obl_imp`, `total_pagado` y `saldo` se intercambian y formatean exclusivamente como cadenas decimales para evitar imprecisiones de `number`.
- Si el contrato definitivo de Compras incorpora múltiples tipos de referencia obligatorios en el alta o consulta remota de proveedores, deberán ajustarse `frontend/src/types/obligacion.ts`, `frontend/src/pages/FormularioObligacionPage.tsx` y `frontend/src/api/proveedores.ts`.

## 5. Verificaciones realizadas

| Comando | Código de salida | Resultado verificado |
|---|---|---|
| `npx tsc --noEmit` | 0 | Verificación estricta de tipos TypeScript sin errores. |
| `npm test` (`vitest run`) | 0 | 4 archivos de prueba, 16 pruebas aprobadas (`formato`, `http`, `validacion`, `pantallas`). |
| `npm run build` | 0 | Compilación de producción completada (`49` módulos transformados en `dist/`). |

## 6. Registro de cambios

| Fecha y hora | Cambio realizado | Archivos o componentes | Issue o commit |
|---|---|---|---|
| 2026-12-03 13:30 | Inicialización de React, Vite, TypeScript, Tailwind CSS y pantallas base | `frontend/package.json`, `frontend/vite.config.ts`, `frontend/src/components/`, `frontend/src/pages/` | `#15` |
| 2026-12-03 17:30 | Integración con API REST, hooks, pruebas Vitest y documentación consolidada | `frontend/src/api/`, `frontend/src/hooks/`, `frontend/src/__tests__/`, `docs/desarrollo/frontend.md` | `#18` |
