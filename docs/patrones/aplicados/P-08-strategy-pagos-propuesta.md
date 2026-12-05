# P-08 — Strategy para validación de medios de pago (Propuesta pospuesta)

**Estado:** Pospuesta — **propuesta para el incremento de pagos, NO implementada en `HU-01`**.  
**Reglas asociadas del diccionario:** `RE_PagMed`, `RE_BanCond`, `RE_RefBanc`, `RE_MedAct`, `RE_PagAtom`, `RE_PagConcur`, `RE_PagIdem`.

> **Nota de alcance:** En `HU-01` únicamente existen en `backend/cuentas_por_pagar/models.py` los modelos estructurales `MedioPago`, `Banco`, `Pago` y `ReversoPago` (junto con el catálogo consultable en `GET /api/catalogos/medios-pago/` y `GET /api/catalogos/bancos/`). No existen servicios, serializers ni endpoints de registro de pagos o reversos.

## 1. Problema que resolverá en el incremento de pagos

Cada medio de pago habilitado en `F1Z_MEDIO_PAGO` impone reglas distintas sobre los campos `banco` y `pag_ref_ban` de `Pago`:

- `EFECTIVO`: no admite banco ni referencia bancaria (`banco=None`, `pag_ref_ban=""`).
- `TRANSFERENCIA`: exige ambos campos (`banco` activo y `pag_ref_ban` no vacío).

Implementar estas reglas con cadenas `if / elif` dispersas en serializers y servicios obligaría a modificar la lógica central cada vez que se incorpore un nuevo medio de pago (por ejemplo, cheque, detracciones o billetera).

## 2. Diseño propuesto (Strategy mediante tabla de validadores)

Siguiendo el diseño planteado en [PATRONES_DISENO.md](../PATRONES_DISENO.md#p-08--strategy-para-la-validación-del-medio-de-pago) y la ubicación prevista en [docs/desarrollo/patrones.md](../../desarrollo/patrones.md#4-consideraciones-para-la-integración), cada código de `MedioPago` (`med_cod`) se asociará a una función estrategia dentro de un módulo futuro `services_pagos.py`:

```python
from rest_framework.exceptions import ValidationError


def validar_efectivo(datos):
    if datos.get("banco") or datos.get("pag_ref_ban", "").strip():
        raise ValidationError({
            "banco": ["El pago en efectivo no lleva banco ni referencia."],
        })


def validar_transferencia(datos):
    errores = {}
    if not datos.get("banco"):
        errores["banco"] = ["La transferencia exige un banco referencial."]
    elif datos["banco"].ban_est_reg != "A":
        errores["banco"] = ["El banco seleccionado debe estar activo."]
    if not datos.get("pag_ref_ban", "").strip():
        errores["pag_ref_ban"] = ["La transferencia exige referencia bancaria."]
    if errores:
        raise ValidationError(errores)


VALIDADORES_MEDIO = {
    "EFECTIVO": validar_efectivo,
    "TRANSFERENCIA": validar_transferencia,
}


def validar_medio_pago(datos):
    medio = datos["medio_pago"]
    if medio.med_est_reg != "A":
        raise ValidationError({"medio_pago": ["El medio de pago debe estar activo."]})
    estrategia = VALIDADORES_MEDIO.get(medio.med_cod)
    if estrategia is None:
        raise ValidationError({"medio_pago": ["Medio de pago sin estrategia de validación configurada."]})
    estrategia(datos)
```

## 3. Integración prevista sin alterar HU-01

- `VALIDADORES_MEDIO` opera como un registro explícito por `med_cod` sin herencia ni clases abstractas innecesarias, coherente con la simplicidad de `P-01`.
- Agregar un medio nuevo requerirá registrar la fila en `cargar_catalogos.py` y añadir una función en `VALIDADORES_MEDIO` sin modificar `validar_efectivo` ni `validar_transferencia`.
- Se combinará con `P-01` (`transaction.atomic()` y `select_for_update()` sobre `Obligacion` para aplicar `RE_PagConcur`) y `P-04` (`pag_sol_cod` y `rev_sol_cod` para `RE_PagIdem` y `RE_RevIdem`), sin tocar los endpoints existentes de `/api/obligaciones/`.
