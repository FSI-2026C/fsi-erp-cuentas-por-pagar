# Frontend

Interfaz web operativa del módulo de Cuentas por Pagar implementada con React, Vite, TypeScript estricto y Tailwind CSS, conectada a la API REST del backend.

- **Responsable:** José Manuel Morocco Saico (`JoseMorocco`, Frontend). *(Nota: los commits históricos `c8d12fa` y `b1db9a3` registraron otra asignación sin evidencia de reasignación en los issues #15 y #18; se conserva la asignación oficial registrada en el tablero y planificación).*
- **Tareas:** [T-14 (#15)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/15) y [T-17 (#18)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/18).

Ver el detalle en [docs/desarrollo/frontend.md](../docs/desarrollo/frontend.md) y los bocetos originales en [docs/bocetos/README.md](../docs/bocetos/README.md).

## Estructura implementada

```text
frontend/
  package.json
  package-lock.json
  tsconfig.json
  vite.config.ts
  index.html
  .env.example
  src/
    api/                  cliente HTTP tipado y consumo de endpoints /api/
    types/                interfaces TypeScript con montos decimales como string
    utils/                formateo exacto, rutas y validaciones
    hooks/                hooks personalizados de consulta y mutación
    components/           layout ERP, filtros, tabla, badges y modal de anulación
    pages/                listado, formulario, detalle y maestro de proveedores
    __tests__/            pruebas unitarias y de componentes con Vitest
    App.tsx
    main.tsx
    index.css
```
