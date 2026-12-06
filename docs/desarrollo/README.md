# Documentación de Desarrollo por Especialidad — Cuentas por Pagar

Índice general de los documentos técnicos y operativos generados para el alcance **HU-01: Gestionar las obligaciones de Cuentas por Pagar**, organizados por especialidad del equipo.

## 1. Documentos consolidados por especialidad

| Especialidad | Responsable | Documento principal | Alcance resumido |
|---|---|---|---|
| Producto | Fernando Rafael Solsol Choque (`Fernando-Solsol`) | [producto.md](producto.md) | Criterios de aceptación (`CA-01`..`CA-08`), reglas funcionales y matriz `T-21`. |
| Arquitectura | Daniel Josué Guillén Valcárcel (`DanielJosueGuillenValcarcel`) | [arquitectura.md](arquitectura.md) | Límites del módulo, integración preliminar con Compras, Activos y Contabilidad (`T-18`). |
| Patrones de diseño | Brigitte Noelia Mengoa Valeriano (`NoeliaMengoa`) | [patrones.md](patrones.md) | Inventario de patrones aplicados (`P-01`..`P-07`, `Puerto–Adaptador`) y su ubicación real (`T-05`). |
| Backend | Fernando Gerson Luque (`luqueGG`) | [backend.md](backend.md) | Contrato API REST (`T-13`), servicios transaccionales, idempotencia y reglas (`T-16`). |
| Frontend | José Manuel Morocco Saico (`JoseMorocco`) | [frontend.md](frontend.md) | Pantallas React + TypeScript + Tailwind CSS, cliente API, hooks y pruebas Vitest (`T-14`, `T-17`). |
| DevOps y Odoo | Romina Giuliana Camargo Hilachoque (`romich1307`) | [devops.md](devops.md) | Variables de entorno (`T-07`), pipeline CI (`T-15`), script de verificación y entorno QA (`T-19`). |
| Calidad / QA | Flor de Liz Velazque Quispe (`Deliz23`) | [calidad.md](calidad.md) | Casos de prueba `CP-01`..`CP-20`, datos reproducibles (`T-08`), defectos y ejecución real (`T-20`). |
| Gestión | José León Enrique Hatches Curo (`LeonHatches`) | [gestion.md](gestion.md) | Trazabilidad `HU-01` / `T-01`..`T-26`, acuerdos, impedimentos y notas de versión `v0.1.0` / `v0.2.0`. |

## 2. Documentación complementaria

| Espacio | Contenido | Enlace |
|---|---|---|
| Producto | Escenarios Gherkin, glosario, priorización, backlog propuesto, manual y guion de demo | [docs/producto/README.md](../producto/README.md) |
| Decisiones de arquitectura | Registros `ADR-001` a `ADR-012` y límites del módulo | [docs/arquitectura/decisiones/README.md](../arquitectura/decisiones/README.md) |
| Diagramas de arquitectura | Diagramas C4 (contexto, contenedores, componentes), modelo ER y secuencias | [docs/arquitectura/diagramas/modelo-datos.md](../arquitectura/diagramas/modelo-datos.md) |
| Patrones aplicados | Guías detalladas (`P-01`..`P-08`), diagrama de clases, antipatrones y matriz de trazabilidad | [docs/patrones/aplicados/README.md](../patrones/aplicados/README.md) |
| Operación DevOps | Versiones del entorno, solución de problemas, respaldos y detalle del CI | [docs/devops/README.md](../devops/README.md) |
| Aseguramiento de calidad | Plan de pruebas, casos UI, registro de defectos (`DEF-01`, `DEF-02`) y checklist de regresión | [pruebas/README.md](../../pruebas/README.md) |
