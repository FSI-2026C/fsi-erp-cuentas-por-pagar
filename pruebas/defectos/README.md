# Gestión y registro de defectos — Cuentas por Pagar (`HU-01`)

Este directorio centraliza los reportes de defectos reales detectados durante la ejecución de pruebas (`T-20`) del módulo Cuentas por Pagar. Únicamente se registran defectos observados y reproducibles; los hallazgos cerrados incluyen la referencia de corrección y la evidencia de verificación posterior.

## 1. Clasificación de severidad y prioridad

| Nivel | Severidad (impacto técnico/funcional) | Prioridad (orden de atención) |
|---|---|---|
| **Crítica / P1** | Pérdida o corrupción de datos, fallo de integridad transaccional, sobrefacturación o bloqueo total del flujo principal sin alternativa. | Corrección inmediata; bloquea el cierre de `HU-01`. |
| **Alta / P2** | Incumplimiento directo de un criterio de aceptación (`CA-01`..`CA-08`), fallo de regla de negocio o error funcional grave en un caso principal. | Corrección prioritaria antes de la aprobación de QA. |
| **Media / P3** | Comportamiento anómalo en filtros secundarios, mensajes de validación mejorables o falla con alternativa operativa disponible. | Planificar dentro del incremento si no compromete criterios críticos. |
| **Baja / P4** | Ajustes menores de presentación, textos o alineación visual sin impacto funcional. | Atender según capacidad o diferir al siguiente incremento. |

## 2. Flujo de estados

```mermaid
flowchart LR
    A["Abierto"] --> B["En corrección"]
    B --> C["Verificado"]
    C --> D["Cerrado"]
    A --> E["Rechazado"]
```

- **Abierto:** defecto documentado con pasos reproducibles y evidencia previa a la corrección.
- **En corrección:** asignado al responsable técnico correspondiente (Backend, Frontend o Base de datos).
- **Verificado:** corrección comprobada por QA mediante la prueba que fallaba y pruebas de regresión asociadas.
- **Cerrado:** defecto confirmado sin regresiones en el entorno completo de pruebas.
- **Rechazado:** comportamiento comprobado como conforme a especificación o duplicado de otro reporte existente.

## 3. Plantilla de reporte (`DEF-XX.md`)

```markdown
# DEF-XX: Título breve del defecto

- **Estado:** Abierto | En corrección | Verificado | Cerrado | Rechazado
- **Severidad:** Crítica | Alta | Media | Baja
- **Prioridad:** P1 | P2 | P3 | P4
- **Caso / Criterio afectado:** CP-xx / CA-xx
- **Componente:** archivo o módulo afectado
- **Reportado por:** Flor de Liz Velazque Quispe (`Deliz23`)

## Descripción
Qué ocurrió frente al comportamiento esperado.

## Pasos para reproducir
1. Precondición o datos de entrada.
2. Acción ejecutada.
3. Resultado observado vs. resultado esperado.

## Evidencia previa a la corrección
Salida de comando, respuesta observada o captura.

## Causa raíz
Explicación técnica confirmada.

## Corrección y verificación
Commit o cambio aplicado y resultado de la reejecución.
```

## 4. Registro de defectos

| ID | Título | Severidad | Prioridad | Caso / Criterio | Estado | Archivo |
|---|---|---|---|---|---|---|
| `DEF-01` | Búsqueda `q` por comprobante concatenado `serie-número` devuelve cero filas | Alta | P2 | `CP-10` / `CA-04` | Cerrado | [DEF-01.md](DEF-01.md) |
| `DEF-02` | El servicio `registrar_obligacion` acepta importes con precisión incompatible con `NUMERIC(14,2)` | Alta | P2 | `CP-03` / `CA-01` | Cerrado | [DEF-02.md](DEF-02.md) |
