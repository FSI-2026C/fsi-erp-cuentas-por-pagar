# ADR-001: Monolito modular en Django por módulo

- **Estado:** Confirmada por el equipo
- **Fecha:** 2026-12-01

## Contexto

El módulo de **Cuentas por Pagar** (Tribu de Egresos) implementa el primer incremento del ERP FSI 2026 (`HU-01`: registro, consulta, modificación controlada y anulación lógica de obligaciones con proveedores) y debe quedar preparado para integrarse al repositorio común del ERP sin depender en tiempo de desarrollo de los demás equipos.

Se requiere una organización del backend que mantenga cohesión transaccional sobre las tablas propias del módulo y, al mismo tiempo, aísle sus dependencias frente al resto del ERP.

## Decisión

Adoptar una arquitectura de **monolito modular** sobre **Python 3.12**, **Django 6.1** y **Django REST Framework 3.18** con base de datos **PostgreSQL**, organizando el dominio en la aplicación Django `cuentas_por_pagar` bajo el proyecto `config`:

1. El proyecto `config` concentra únicamente configuración transversal (`settings.py`, `urls.py`, `wsgi.py`, manejo de excepciones y esquema OpenAPI con `drf-spectacular`).
2. La aplicación `cuentas_por_pagar` agrupa modelos, migraciones, validadores, administración y futuras capas de aplicación bajo un único límite de módulo.
3. Las relaciones internas entre catálogos, proveedores, obligaciones, pagos, reversos y referencias de compra usan claves foráneas con `on_delete=models.PROTECT` dentro del mismo esquema transaccional, sin exponer acceso directo a tablas externas.

## Consecuencias

### Positivas

- Permite transacciones ACID simples entre tablas del módulo (`f1t_obligacion`, `f1t_ref_compra`, `f1m_proveedor`).
- Mantiene un único punto de definición de esquema a través de `models.py` y `migrations/`.
- Reduce la complejidad operativa de despliegue local y pruebas automatizadas respecto a servicios distribuidos.

### Negativas

- Exige disciplina arquitectónica para evitar que futuros módulos importen modelos internos o realicen consultas directas sobre las tablas `f1t_*` sin pasar por contratos explícitos.
- El escalado independiente de subcomponentes no es granular a nivel de proceso, aunque resulta innecesario para el volumen actual del módulo.

## Alternativas consideradas

- **Microservicios separados por subdominio (proveedores, obligaciones, pagos):** descartada por sobrecarga de red, consistencia eventual innecesaria en HU-01 y mayor complejidad operativa.
- **FastAPI o Flask con SQL manual:** descartada porque obligaría a reconstruir migraciones versionadas, administración (`admin.py`) y generación automática de contrato OpenAPI ya resueltas en Django + DRF.

## Ubicación en el código

- `backend/config/settings.py` (`INSTALLED_APPS`, `DATABASES`, `REST_FRAMEWORK`, `SPECTACULAR_SETTINGS`)
- `backend/config/urls.py`
- `backend/cuentas_por_pagar/apps.py` (`CuentasPorPagarConfig`)
- `backend/cuentas_por_pagar/models.py`
- `backend/cuentas_por_pagar/admin.py`

## Referencias

- [Arquitectura del módulo](../ARQUITECTURA.md)
- [Guía de implementación](../GUIA_IMPLEMENTACION.md)
- [Planificación del primer CRUD](../../planificacion/primer-crud.md)
