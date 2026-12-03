# Patrones de diseño del módulo de Cuentas por Pagar

**Responsable:** Brigitte Noelia Mengoa Valeriano — Investigación con IA / Patrones de diseño.  
**Tarea:** [T-05](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/6) · **Historia:** [HU-01](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/1).  
**Revisión técnica:** Daniel Josue Guillen Valcarcel — Arquitectura.  
**Insumo:** [T-03](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/4) — [arquitectura](../arquitectura/ARQUITECTURA.md) y [guía de implementación](../arquitectura/GUIA_IMPLEMENTACION.md).

Este documento propone patrones sencillos para el primer CRUD de obligaciones, con ejemplos en las tecnologías acordadas (Django REST Framework, React, Vite y TypeScript). Los ejemplos son orientativos: la implementación corresponde a [T-16](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/17) (servicios del CRUD), [T-14](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/15) y [T-17](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/18) (pantallas y conexión con la API). Los campos, rutas y reglas definitivos dependen de T-02, T-04 y T-13.

## 1. Estado de las propuestas

| Estado | Significado |
|---|---|
| **Propuesta** | Recomendación de esta investigación; aún no es una decisión del equipo. |
| **Aceptada** | Aprobada en la revisión de Arquitectura; se aplica en el código. |
| **Pospuesta** | Válida, pero para un incremento posterior. |
| **Descartada** | Evaluada y no recomendada para el proyecto. |

| Código | Patrón | Capa | Estado |
|---|---|---|---|
| P-01 | Capa de servicios | Backend | Aceptada |
| P-02 | Serializer como DTO y validador | Backend | Aceptada |
| P-03 | QuerySet personalizado | Backend | Aceptada |
| P-04 | Clave de idempotencia | Backend | Aceptada |
| P-05 | ViewSet con acción de anulación | Backend | Aceptada |
| P-06 | Capa de acceso a la API tipada | Frontend | Aceptada |
| P-07 | Hook personalizado y componentes de presentación | Frontend | Aceptada |
| P-08 | Strategy para la validación del medio de pago | Backend | Pospuesta (incremento de pagos) |

El estado se actualiza con el resultado de la [sección 10](#10-resultado-de-la-revisión-de-arquitectura).

## 2. Proceso de investigación

| Paso | Descripción |
|---|---|
| Alternativas con IA | Se consultó un asistente de IA para listar patrones usados en proyectos Django/DRF y React, y para obtener una primera versión de los ejemplos. |
| Contraste de fuentes | Cada propuesta se contrastó con la documentación oficial (Django, DRF, React), catálogos de patrones (Fowler, Enterprise Integration Patterns, Refactoring.Guru) y la guía de estilo de HackSoft para Django. Ver [Referencias](#referencias). |
| Comprobación | Los ejemplos del backend se ejecutaron sobre una copia de los modelos de T-11/T-12 con PostgreSQL 16, Django 6.1.3 y DRF 3.18.3: ocho pruebas con pytest (registro, reenvío idempotente, comprobante duplicado, importe negativo, tipo inactivo, inmutabilidad, anulación y saldo con pagos revertidos). Los ejemplos del frontend se verificaron con `tsc` en modo estricto. |
| Criterio de selección | Se priorizan patrones que resuelven reglas concretas del diccionario de datos y que no duplican lo que Django y DRF ya ofrecen. |

El uso de IA no sustituye la comprensión ni la comprobación: los ejemplos se ajustaron a los modelos reales y se verificaron antes de proponerlos.

## 3. Observación previa: estado de la obligación

La arquitectura establece que **anular no elimina el registro, sino que cambia su estado**. Sin embargo, el modelo `Obligacion` de T-12 y el diccionario de T-04 no incluyen un atributo de estado.

Los ejemplos de P-03 y P-05 suponen un campo `obl_est` con los valores `REGISTRADA` y `ANULADA`. Su incorporación requiere:

- **Rafael (T-02):** confirmar las condiciones para anular y modificar.
- **Fernando Gerson (T-04 y T-12):** agregar el atributo al diccionario, al modelo y a una nueva migración.

Este estado es distinto del estado de pago (pendiente, parcial, pagada), que según `RE_OblEstDer` se calcula desde los pagos y no se almacena.

## 4. Patrones propuestos para el backend

### P-01 — Capa de servicios

**Qué resuelve.** Las reglas que involucran varias operaciones (registrar con transacción, anular con verificaciones) no deben quedar dispersas en las vistas. Un módulo `services.py` agrupa estas operaciones en funciones con nombre de negocio.

**Ejemplo** (`cuentas_por_pagar/services.py`):

```python
from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError

from .models import EstadoObligacion, Obligacion


def registrar_obligacion(*, datos, actor):
    try:
        with transaction.atomic():
            obligacion = Obligacion.objects.create(**datos, obl_reg_act=actor)
    except IntegrityError:
        previa = Obligacion.objects.por_token(datos["obl_sol_cod"])
        if previa is None:
            raise
        return previa, False
    return obligacion, True


@transaction.atomic
def anular_obligacion(*, obl_cod):
    obligacion = Obligacion.objects.select_for_update().get(pk=obl_cod)
    if obligacion.obl_est == EstadoObligacion.ANULADA:
        raise ValidationError("La obligación ya está anulada.")
    if obligacion.pagos.filter(reverso__isnull=True).exists():
        raise ValidationError("No se puede anular una obligación con pagos vigentes.")
    obligacion.obl_est = EstadoObligacion.ANULADA
    obligacion.save(update_fields=["obl_est"])
    return obligacion
```

**Dónde aporta valor.**

- Aplica `RE_OblAltaAtom` y, en el incremento de pagos, `RE_PagAtom` y `RE_PagConcur` (`transaction.atomic` y `select_for_update`).
- Las vistas quedan delgadas y las reglas se prueban sin pasar por HTTP.
- La misma función sirve a la API, al panel de administración o a otro módulo del ERP.

**Límite.** Las operaciones simples (consultar, listar) no necesitan servicio; usan directamente el QuerySet (P-03). La condición «sin pagos vigentes» es un ejemplo: la regla real la define T-02.

### P-02 — Serializer como DTO y validador

**Qué resuelve.** DRF ya implementa el patrón *Data Transfer Object*: el serializer define qué datos entran y salen, y valida antes de guardar. Se propone concentrar ahí las validaciones de formato y de campo, y dejar en los servicios las reglas que requieren varias operaciones.

**Ejemplo** (`cuentas_por_pagar/serializers.py`):

```python
from rest_framework import serializers

from .models import EstadoObligacion, Obligacion


class ObligacionSerializer(serializers.ModelSerializer):
    saldo = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    CAMPOS_ECONOMICOS = ("proveedor", "moneda", "obl_imp")

    class Meta:
        model = Obligacion
        fields = [
            "obl_cod", "obl_sol_cod", "proveedor", "tipo_comprobante",
            "obl_doc_ser", "obl_doc_num", "obl_fec_emi", "obl_fec_ven",
            "moneda", "obl_imp", "obl_est", "saldo",
            "obl_reg_ins", "obl_reg_act",
        ]
        read_only_fields = ["obl_est", "obl_reg_ins", "obl_reg_act"]

    def validate_obl_doc_ser(self, valor):
        return valor.strip().upper()

    def validate_tipo_comprobante(self, tipo):
        if tipo.doc_tip_est_reg != "A":
            raise serializers.ValidationError("El tipo de comprobante no está habilitado.")
        return tipo

    def validate(self, attrs):
        if self.instance is None:
            return attrs
        if self.instance.obl_est == EstadoObligacion.ANULADA:
            raise serializers.ValidationError("No se puede modificar una obligación anulada.")
        cambiados = [
            campo for campo in self.CAMPOS_ECONOMICOS
            if campo in attrs and attrs[campo] != getattr(self.instance, campo)
        ]
        if cambiados:
            raise serializers.ValidationError(
                {campo: "Dato económico no modificable." for campo in cambiados}
            )
        return attrs
```

**Dónde aporta valor.**

- `RE_DocSerCan`: la serie se normaliza antes de comprobar la clave documental, por lo que `" f001 "` y `"F001"` se tratan como el mismo comprobante.
- `RE_TipDocAct`: solo tipos activos admiten nuevas obligaciones.
- `RE_OblInmut`: impide modificar datos económicos de una obligación registrada.
- DRF genera automáticamente los validadores de `UniqueConstraint`; un comprobante duplicado o un importe no positivo responden con 400 y un mensaje por campo, antes de llegar a la base de datos. Las restricciones de la base siguen como garantía final.
- drf-spectacular documenta en Swagger los mismos campos que valida el serializer.

**Límite.** Los campos considerados económicos son un ejemplo; T-02 define cuáles pueden corregirse.

### P-03 — QuerySet personalizado

**Qué resuelve.** Las consultas repetidas (obligaciones vigentes, búsqueda por token, saldo) se definen una sola vez en el modelo mediante un `QuerySet` propio. Cumple la función de un repositorio ligero sin crear una capa adicional sobre el ORM.

**Ejemplo** (fragmento de `cuentas_por_pagar/models.py`):

```python
from decimal import Decimal

from django.db import models
from django.db.models import ExpressionWrapper, F, Q, Sum, Value
from django.db.models.functions import Coalesce


class EstadoObligacion(models.TextChoices):
    REGISTRADA = "REGISTRADA", "Registrada"
    ANULADA = "ANULADA", "Anulada"


class ObligacionQuerySet(models.QuerySet):
    def vigentes(self):
        return self.exclude(obl_est=EstadoObligacion.ANULADA)

    def por_token(self, token):
        return self.filter(obl_sol_cod=token).first()

    def con_saldo(self):
        pagado = Coalesce(
            Sum("pagos__pag_imp", filter=Q(pagos__reverso__isnull=True)),
            Value(Decimal("0.00")),
            output_field=models.DecimalField(max_digits=14, decimal_places=2),
        )
        return self.annotate(total_pagado=pagado).annotate(
            saldo=ExpressionWrapper(
                F("obl_imp") - F("total_pagado"),
                output_field=models.DecimalField(max_digits=14, decimal_places=2),
            )
        )


class Obligacion(models.Model):
    ...
    obl_est = models.CharField(
        "Estado", max_length=16,
        choices=EstadoObligacion.choices, default=EstadoObligacion.REGISTRADA,
    )

    objects = ObligacionQuerySet.as_manager()
```

Uso: `Obligacion.objects.vigentes().con_saldo()`.

**Dónde aporta valor.**

- `RE_OblEstDer` y `RE_RevEfect`: el saldo se calcula en PostgreSQL desde los pagos no revertidos, sin columna duplicada. Una obligación de 100 con un pago de 40 revertido y otro de 10 vigente muestra saldo 90.
- El cálculo usa `Decimal`, conforme a `RE_OblImpPos`.
- En el primer incremento el saldo coincide con el importe; la consulta queda lista para el registro de pagos sin cambiar las vistas.

**Límite.** El campo `obl_est` depende de la [observación de la sección 3](#3-observación-previa-estado-de-la-obligación).

### P-04 — Clave de idempotencia

**Qué resuelve.** Si el usuario pulsa dos veces «Guardar» o la red reenvía la petición, no deben crearse dos obligaciones. El modelo ya incluye `obl_sol_cod` (token de alta, único). El patrón *receptor idempotente* consiste en que el frontend genere un token por formulario y el backend, ante un token ya registrado, devuelva la obligación existente en lugar de crear otra.

**Ejemplo.** El backend se muestra en la vista de P-05 (`por_token`) y en el servicio de P-01 (manejo de `IntegrityError` cuando dos peticiones llegan a la vez). En el frontend:

```ts
const [token] = useState(() => crypto.randomUUID());
```

El token se envía como `obl_sol_cod` al registrar y se conserva mientras el formulario esté abierto.

**Dónde aporta valor.** Aplica `RE_OblAltaIdem` y, en el incremento de pagos, `RE_PagIdem` y `RE_RevIdem`, con el mismo mecanismo.

**Límite.** El token no reemplaza la clave documental (`RE_OblKDoc`): un mismo comprobante con otro token sigue rechazándose. Responder 200 en el reenvío y 201 en el alta es una propuesta que debe confirmarse en el contrato de API (T-13).

### P-05 — ViewSet con acción de anulación

**Qué resuelve.** DRF agrupa las operaciones de un recurso en un `ViewSet` y genera las rutas con un `Router`. Como anular no es borrar, se excluye la operación `DELETE` y se agrega una acción explícita `POST /api/obligaciones/{cod}/anular/`.

**Ejemplo** (`cuentas_por_pagar/views.py` y `urls.py`):

```python
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from . import services
from .models import Obligacion
from .serializers import ObligacionSerializer


class ObligacionViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ObligacionSerializer
    queryset = Obligacion.objects.con_saldo().select_related(
        "proveedor", "tipo_comprobante", "moneda"
    )

    def _respuesta(self, obl_cod, codigo=status.HTTP_200_OK):
        obligacion = self.get_queryset().get(pk=obl_cod)
        return Response(self.get_serializer(obligacion).data, status=codigo)

    def create(self, request, *args, **kwargs):
        previa = Obligacion.objects.por_token(request.data.get("obl_sol_cod"))
        if previa is not None:
            return self._respuesta(previa.pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obligacion, creada = services.registrar_obligacion(
            datos=serializer.validated_data, actor=str(request.user)
        )
        codigo = status.HTTP_201_CREATED if creada else status.HTTP_200_OK
        return self._respuesta(obligacion.pk, codigo)

    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        services.anular_obligacion(obl_cod=pk)
        return self._respuesta(pk)
```

```python
from rest_framework.routers import DefaultRouter

from .views import ObligacionViewSet

app_name = "cuentas_por_pagar"

router = DefaultRouter()
router.register("obligaciones", ObligacionViewSet, basename="obligacion")

urlpatterns = router.urls
```

**Dónde aporta valor.**

- Rutas uniformes bajo `/api/`, como establece la guía de implementación, y documentadas automáticamente en Swagger, incluida la acción `anular`.
- `DELETE` responde 405: no existe forma de borrar una obligación desde la API, lo que conserva el historial.
- La vista solo coordina: valida con P-02, delega en P-01 y consulta con P-03.

**Límite.** La ruta y los nombres definitivos se fijan en el contrato de API (T-13). `str(request.user)` es provisional hasta definir la autenticación.

## 5. Patrones propuestos para el frontend

### P-06 — Capa de acceso a la API tipada

**Qué resuelve.** La guía establece que `src/api/` es la única capa que llama a la API. Se propone una función `http` común (puerta de enlace) que centraliza la URL base, las cabeceras y el manejo de errores, y un objeto por recurso con funciones tipadas según el contrato.

**Ejemplo** (`src/types/obligacion.ts`, `src/api/http.ts` y `src/api/obligaciones.ts`):

```ts
export type EstadoObligacion = "REGISTRADA" | "ANULADA";

export interface Obligacion {
  obl_cod: string;
  obl_sol_cod: string;
  proveedor: string;
  tipo_comprobante: string;
  obl_doc_ser: string;
  obl_doc_num: string;
  obl_fec_emi: string;
  obl_fec_ven: string;
  moneda: string;
  obl_imp: string;
  obl_est: EstadoObligacion;
  saldo: string;
  obl_reg_ins: string;
  obl_reg_act: string;
}

export type ObligacionNueva = Omit<Obligacion, "obl_est" | "saldo" | "obl_reg_ins" | "obl_reg_act">;
```

```ts
const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api";

export class ApiError extends Error {
  readonly status: number;
  readonly detalle: unknown;

  constructor(status: number, detalle: unknown) {
    super(`Error ${status}`);
    this.status = status;
    this.detalle = detalle;
  }
}

export async function http<T>(ruta: string, opciones: RequestInit = {}): Promise<T> {
  const respuesta = await fetch(`${BASE_URL}${ruta}`, {
    ...opciones,
    headers: { "Content-Type": "application/json", ...opciones.headers },
  });
  const cuerpo = respuesta.status === 204 ? null : await respuesta.json();
  if (!respuesta.ok) throw new ApiError(respuesta.status, cuerpo);
  return cuerpo as T;
}
```

```ts
import { http } from "./http";
import type { Obligacion, ObligacionNueva } from "../types/obligacion";

const RUTA = "/obligaciones/";

export const obligacionesApi = {
  listar: () => http<Obligacion[]>(RUTA),
  obtener: (cod: string) => http<Obligacion>(`${RUTA}${encodeURIComponent(cod)}/`),
  registrar: (datos: ObligacionNueva) =>
    http<Obligacion>(RUTA, { method: "POST", body: JSON.stringify(datos) }),
  modificar: (cod: string, cambios: Partial<ObligacionNueva>) =>
    http<Obligacion>(`${RUTA}${encodeURIComponent(cod)}/`, { method: "PATCH", body: JSON.stringify(cambios) }),
  anular: (cod: string) =>
    http<Obligacion>(`${RUTA}${encodeURIComponent(cod)}/anular/`, { method: "POST" }),
};
```

**Dónde aporta valor.**

- Un cambio de URL, cabecera o autenticación se hace en un solo archivo.
- Los montos (`obl_imp`, `saldo`) se declaran como `string`, como los envía DRF, y no se operan como números de punto flotante.
- `ApiError.detalle` conserva los mensajes por campo que devuelve el serializer (P-02) para mostrarlos en el formulario.

**Límite.** Las interfaces deben generarse o actualizarse desde el contrato de T-13 cuando esté definido.

### P-07 — Hook personalizado y componentes de presentación

**Qué resuelve.** Separar la lógica de datos (cargar, anular, manejar errores) de la forma de mostrarlos. Un hook `useObligaciones` contiene la lógica; los componentes de `src/components/` solo reciben datos y funciones por propiedades.

**Ejemplo** (`src/hooks/useObligaciones.ts`, `src/components/TablaObligaciones.tsx` y `src/pages/ObligacionesPage.tsx`):

```ts
import { useCallback, useEffect, useState } from "react";
import { ApiError } from "../api/http";
import { obligacionesApi } from "../api/obligaciones";
import type { Obligacion } from "../types/obligacion";

function mensajeDeError(error: unknown): string {
  if (error instanceof ApiError) return `La operación no se completó (código ${error.status}).`;
  return "No se pudo conectar con el servidor.";
}

export function useObligaciones() {
  const [obligaciones, setObligaciones] = useState<Obligacion[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const recargar = useCallback(async () => {
    try {
      setObligaciones(await obligacionesApi.listar());
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setCargando(false);
    }
  }, []);

  useEffect(() => {
    void recargar();
  }, [recargar]);

  const anular = async (cod: string) => {
    try {
      await obligacionesApi.anular(cod);
      await recargar();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  };

  return { obligaciones, cargando, error, recargar, anular };
}
```

```tsx
import type { Obligacion } from "../types/obligacion";

interface Props {
  obligaciones: Obligacion[];
  onAnular: (cod: string) => void;
}

export function TablaObligaciones({ obligaciones, onAnular }: Props) {
  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="text-left border-b">
          <th>Comprobante</th>
          <th>Proveedor</th>
          <th className="text-right">Importe</th>
          <th className="text-right">Saldo</th>
          <th>Estado</th>
          <th />
        </tr>
      </thead>
      <tbody>
        {obligaciones.map((o) => (
          <tr key={o.obl_cod} className="border-b">
            <td>{o.tipo_comprobante} {o.obl_doc_ser}-{o.obl_doc_num}</td>
            <td>{o.proveedor}</td>
            <td className="text-right">{o.moneda} {o.obl_imp}</td>
            <td className="text-right">{o.moneda} {o.saldo}</td>
            <td>{o.obl_est}</td>
            <td>
              {o.obl_est === "REGISTRADA" && (
                <button className="text-red-600" onClick={() => onAnular(o.obl_cod)}>
                  Anular
                </button>
              )}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
```

```tsx
import { TablaObligaciones } from "../components/TablaObligaciones";
import { useObligaciones } from "../hooks/useObligaciones";

export function ObligacionesPage() {
  const { obligaciones, cargando, error, anular } = useObligaciones();

  if (cargando) return <p>Cargando…</p>;

  return (
    <section className="p-6 space-y-4">
      <h1 className="text-xl font-semibold">Obligaciones</h1>
      {error && <p className="text-red-600">{error}</p>}
      <TablaObligaciones obligaciones={obligaciones} onAnular={(cod) => void anular(cod)} />
    </section>
  );
}
```

**Dónde aporta valor.**

- La tabla se reutiliza y se prueba con datos de prueba, sin depender del backend; esto permite avanzar T-14 antes de T-16.
- La página solo compone: obtiene los datos del hook y los entrega a los componentes.
- No requiere bibliotecas adicionales de manejo de estado.

**Límite.** Agrega la carpeta `src/hooks/`, que no figura en el árbol orientativo de la guía; requiere aprobación de Arquitectura.

## 6. Patrón pospuesto

### P-08 — Strategy para la validación del medio de pago

En el incremento de pagos, cada medio tiene reglas distintas (`RE_PagMed`: efectivo sin banco ni referencia; transferencia con ambos). En lugar de condicionales encadenados, cada medio se asocia a una función de validación:

```python
from rest_framework.exceptions import ValidationError


def validar_efectivo(datos):
    if datos.get("banco") or datos.get("pag_ref_ban"):
        raise ValidationError("El pago en efectivo no lleva banco ni referencia.")


def validar_transferencia(datos):
    if not datos.get("banco") or not datos.get("pag_ref_ban"):
        raise ValidationError("La transferencia exige banco y referencia bancaria.")


VALIDADORES_MEDIO = {
    "EFECTIVO": validar_efectivo,
    "TRANSFERENCIA": validar_transferencia,
}


def validar_medio_pago(datos):
    VALIDADORES_MEDIO[datos["medio_pago"].med_cod](datos)
```

Agregar un medio nuevo implica agregar una función, sin modificar las existentes. Se pospone porque el primer incremento no registra pagos.

## 7. Alternativas descartadas

| Alternativa | Motivo |
|---|---|
| Repositorio clásico (clases que envuelven el ORM) | Duplica lo que ya ofrecen los managers y QuerySets de Django (P-03), sin beneficio en un módulo de este tamaño. |
| Patrón State con una clase por estado | Solo hay dos estados y una transición (registrada → anulada); una enumeración y una verificación en el servicio son suficientes. |
| Señales de Django para aplicar reglas | Ocultan efectos secundarios fuera del flujo visible y dificultan seguir y probar las reglas; se prefiere la llamada explícita al servicio. |
| Estado global en el frontend (Redux, Zustand) | El CRUD tiene pocas pantallas y no comparte estado complejo; un hook por recurso basta. |
| CQRS o Event Sourcing | Complejidad desproporcionada para el primer incremento; el historial se conserva con la anulación lógica y los reversos. |

## 8. Relación con las reglas del diccionario

| Regla | Patrón que la aplica |
|---|---|
| `RE_OblKDoc` — clave documental única | P-02 (validador de DRF) y `UniqueConstraint` del modelo |
| `RE_OblImpPos` — importe positivo y exacto | P-02 y `CheckConstraint`; P-06 (montos como texto) |
| `RE_DocSerCan` — serie normalizada | P-02 |
| `RE_TipDocAct` — solo tipos activos | P-02 |
| `RE_OblInmut` — datos económicos inmutables | P-02 |
| `RE_OblAltaIdem` — reenvío sin duplicar | P-04, con P-01 y P-05 |
| `RE_OblAltaAtom` — alta en una transacción | P-01 |
| `RE_OblEstDer` y `RE_RevEfect` — saldo derivado | P-03 |
| Anulación como cambio de estado | P-05, P-01 y observación de la sección 3 |
| `RE_PagAtom`, `RE_PagConcur`, `RE_PagMed` | P-01 y P-08 (incremento de pagos) |

## 9. Ubicación en la estructura del proyecto

```text
backend/cuentas_por_pagar/
  models.py          P-03: EstadoObligacion, ObligacionQuerySet (vigentes, vencidas, con_saldo, filtrar), HuellaAltaObligacion
  normalizadores.py  Normalización documental canónica y huella JSON de alta
  exceptions.py      Jerarquía de errores de negocio y traductor uniforme de IntegrityError
  pagination.py      Paginación estándar del listado
  serializers.py     P-02: ObligacionReadSerializer, ObligacionCreateSerializer, ObligacionUpdateSerializer, AnularObligacionSerializer
  services.py        P-01 / P-04: transacciones atómicas, generación segura de códigos, idempotencia y anulación lógica
  views.py           P-05: ObligacionViewSet (sin DELETE, acción anular), ProveedorViewSet, catálogos y salud
  urls.py            P-05: DefaultRouter y rutas bajo /api/
  integraciones/     Puerto–Adaptador–Traductor para Compras, Control de Activos y Motor Contable
frontend/src/
  types/             P-06: interfaces TypeScript del contrato (importes como string)
  api/               P-06: http.ts, obligaciones.ts, catalogos.ts, proveedores.ts
  hooks/             P-07: useObligaciones, useCatalogos, useProveedores
  components/        P-07: EstadoBadge, FiltrosObligaciones, TablaObligaciones, ModalAnularObligacion
  pages/             P-07: ListadoObligacionesPage, FormularioObligacionPage, DetalleObligacionPage, ProveedoresPage
```

`services.py`, `normalizadores.py`, `exceptions.py`, `integraciones/` y `src/hooks/` respetan la separación estricta de capas definida en la [guía de implementación](../arquitectura/GUIA_IMPLEMENTACION.md).

## 10. Resultado de la revisión de Arquitectura

**Revisor:** Daniel Josue Guillen Valcarcel — Arquitectura.  
**Registro:** Revisión técnica local registrada el 30/11/2026 sobre la entrega de [T-05 (#6)](https://github.com/FSI-2026C/fsi-erp-cuentas-por-pagar/issues/6), contrastada con `ARQUITECTURA.md`, `GUIA_IMPLEMENTACION.md` y criterios `T-02` ([producto.md](../desarrollo/producto.md)).

| Código | Decisión | Observación |
|---|---|---|
| P-01 | Aceptada | `services.py` concentra transacciones atómicas, generación de código e idempotencia sin acoplar vistas HTTP. |
| P-02 | Aceptada | `serializers.py` actúa como DTO y validador de entrada/salida, manteniendo inmutabilidad económica (`RE_OblInmut`). |
| P-03 | Aceptada | `ObligacionQuerySet` resuelve filtros vigentes/vencidos y cálculo de saldo derivado (`RE_OblEstDer`). |
| P-04 | Aceptada | Idempotencia con `obl_sol_cod` y detección de conflicto (`409`) si cambia la carga útil. |
| P-05 | Aceptada | `ObligacionViewSet` sin método `DELETE` y acción explícita `POST /api/obligaciones/{cod}/anular/`. |
| P-06 | Aceptada | Cliente HTTP tipado en `src/api/` con importes declarados como `string`. |
| P-07 | Aceptada | Se autoriza la carpeta `src/hooks/` en Frontend respetando separación de capas. |
| P-08 | Pospuesta | Se mantiene diferida hasta el incremento posterior de pagos y reversos. |
| Sección 3 (estado) | Aceptada | Se incorpora `obl_est` (`REGISTRADA` / `ANULADA`), trazabilidad de anulación e índice único parcial vigente. |
| Integración externa | Aceptada (puerto/adaptador) | Se adopta separación Puerto–Adaptador–Traductor en `integraciones/` para aislar contratos externos no confirmados. |

Al registrar la revisión se actualizan esta tabla y la columna de estado de la [sección 1](#1-estado-de-las-propuestas). Solo los patrones **aceptados** se aplican en T-16, T-14 y T-17.

## Referencias

- Fowler, M. *Patterns of Enterprise Application Architecture*: [Service Layer](https://martinfowler.com/eaaCatalog/serviceLayer.html) · [Repository](https://martinfowler.com/eaaCatalog/repository.html) · [Data Transfer Object](https://martinfowler.com/eaaCatalog/dataTransferObject.html) · [Gateway](https://martinfowler.com/eaaCatalog/gateway.html)
- Hohpe, G. y Woolf, B. *Enterprise Integration Patterns*: [Idempotent Receiver](https://www.enterpriseintegrationpatterns.com/patterns/messaging/IdempotentReceiver.html)
- Refactoring.Guru: [State](https://refactoring.guru/design-patterns/state) · [Strategy](https://refactoring.guru/design-patterns/strategy)
- Django: [Managers y QuerySets personalizados](https://docs.djangoproject.com/en/stable/topics/db/managers/) · [Transacciones](https://docs.djangoproject.com/en/stable/topics/db/transactions/) · [select_for_update](https://docs.djangoproject.com/en/stable/ref/models/querysets/#select-for-update) · [Agregación](https://docs.djangoproject.com/en/stable/topics/db/aggregation/) · [Enumeraciones de opciones](https://docs.djangoproject.com/en/stable/ref/models/fields/#field-choices-enum-types)
- Django REST Framework: [Serializers](https://www.django-rest-framework.org/api-guide/serializers/) · [Validators](https://www.django-rest-framework.org/api-guide/validators/) · [ViewSets y acciones adicionales](https://www.django-rest-framework.org/api-guide/viewsets/) · [Routers](https://www.django-rest-framework.org/api-guide/routers/)
- HackSoft: [Django Styleguide](https://github.com/HackSoftware/Django-Styleguide) (servicios y selectores)
- React: [Reutilizar lógica con hooks personalizados](https://react.dev/learn/reusing-logic-with-custom-hooks)
- MDN: [Crypto.randomUUID()](https://developer.mozilla.org/en-US/docs/Web/API/Crypto/randomUUID)
