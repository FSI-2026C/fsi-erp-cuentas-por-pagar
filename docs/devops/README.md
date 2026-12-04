# Documentación DevOps — Cuentas por Pagar

**Módulo:** Cuentas por Pagar — Tribu de Egresos  
**Responsable:** Romina Giuliana Camargo Hilachoque (`romich1307`)  
**Tareas asociadas:** [T-07 (#8)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/8), [T-15 (#16)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/16), [T-19 (#20)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/20)

Guías operativas para configurar el entorno de desarrollo, diagnosticar fallos locales, respaldar la base de datos y comprender la automatización continua del módulo.

---

## Guías disponibles

| Documento | Contenido |
|---|---|
| [versiones-entorno.md](versiones-entorno.md) | Matriz de versiones fijadas para Python, dependencias de backend y PostgreSQL local. |
| [solucion-problemas.md](solucion-problemas.md) | Diagnóstico y resolución de incidencias frecuentes en el entorno local (backend y frontend). |
| [respaldo-restauracion.md](respaldo-restauracion.md) | Procedimiento de respaldo (`pg_dump -Fc`) y restauración (`pg_restore`) de `cxp_erp_fsi`. |
| [ci-pipeline.md](ci-pipeline.md) | Etapas del workflow de GitHub Actions y su equivalencia con `scripts/verificar_entorno.ps1`. |

---

## Referencias relacionadas del repositorio

- [Seguimiento DevOps consolidado](../desarrollo/devops.md)
- [Guía de implementación — Configuración y ejecución](../arquitectura/GUIA_IMPLEMENTACION.md#9-configuración-y-ejecución)
- [Workflow de integración continua](../../.github/workflows/ci.yml) y [configuración de Dependabot](../../.github/dependabot.yml)
- [Script de verificación integral](../../scripts/verificar_entorno.ps1)
- Plantillas de variables de entorno: [backend/.env.example](../../backend/.env.example) y [frontend/.env.example](../../frontend/.env.example)
