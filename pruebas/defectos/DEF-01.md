# DEF-01: La búsqueda `q` por comprobante concatenado `serie-número` devuelve cero resultados

- **Estado:** Cerrado
- **Severidad:** Alta
- **Prioridad:** P2
- **Caso / Criterio afectado:** `CP-10` / `CA-04`
- **Componente:** `backend/cuentas_por_pagar/models.py` (`ObligacionQuerySet.filtrar`)
- **Reportado por:** Flor de Liz Velazque Quispe (`Deliz23`)

## Descripción

Al consultar `GET /api/obligaciones/?q=F001-00001248`, la API devolvía una lista vacía (`count: 0`) a pesar de que la obligación `OBL-2026-0001` estaba registrada en PostgreSQL con serie `F001` y número `00001248` y de que la tabla de la interfaz muestra el comprobante precisamente en formato `F001-00001248`.

## Pasos para reproducir

1. Cargar el conjunto de pruebas [database/02_datos_prueba.sql](../../database/02_datos_prueba.sql) donde existe `OBL-2026-0001` con `obl_doc_ser = 'F001'` y `obl_doc_num = '00001248'`.
2. Ejecutar `GET /api/obligaciones/?q=F001-00001248`.
3. Observar el resultado: previo a la corrección retornaba `count = 0` y `results = []`, cuando el resultado esperado era devolver `OBL-2026-0001`.

## Evidencia previa a la corrección

```text
GET /api/obligaciones/?q=F001-00001248 -> 200 OK
{"count": 0, "next": null, "previous": null, "results": []}
```

## Causa raíz

`ObligacionQuerySet.filtrar` aplicaba `icontains` de manera independiente sobre `obl_doc_ser` y `obl_doc_num`, sin evaluar la representación concatenada `serie-número` que presenta la interfaz operativa (`formatearComprobante`).

## Corrección y verificación

- **Corrección (`43cfb05`):** `ObligacionQuerySet.filtrar` en `backend/cuentas_por_pagar/models.py` incorporó el alias `comprobante_texto` mediante `Case(When(obl_doc_ser="", then=F("obl_doc_num")), default=Concat("obl_doc_ser", Value("-"), "obl_doc_num"))` e incluyó `Q(comprobante_texto__icontains=busqueda)` en el filtro textual.
- **Verificación:** `test_cp10_busqueda_combinada_y_estados_independientes` en `backend/cuentas_por_pagar/tests/test_qa_matriz_aceptacion.py` confirmó que tanto `"F001-00001248"` como `" f001-00001248 "` devuelven `OBL-2026-0001` (y `"00099120"` sin serie devuelve `OBL-2026-0005`), conservando compatibilidad con los demás filtros combinados.
