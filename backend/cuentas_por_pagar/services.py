from decimal import Decimal

from django.db import IntegrityError, connection, transaction
from django.db.models import DecimalField, Func, Max, Value
from django.db.models.functions import Cast, Substr
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from .exceptions import (
    ComprobanteDuplicadoError,
    ConflictoIdempotencia,
    EstadoInvalidoError,
    ProveedorDuplicadoError,
    nombre_restriccion,
    traducir_integridad,
)
from .models import (
    EstadoObligacion, HuellaAltaObligacion, Moneda, Obligacion, Proveedor, RefCompra,
    TipoComprobante,
)
from .normalizadores import (
    construir_huella_alta,
    normalizar_documento_identidad,
    normalizar_numero,
    normalizar_referencias,
    normalizar_serie,
)

DOCUMENTO_OBLIGACION = ("tipo_comprobante", "obl_doc_ser", "obl_doc_num")
HUELLA_OBLIGACION = (
    "proveedor", *DOCUMENTO_OBLIGACION, "obl_fec_emi", "obl_fec_ven",
    "moneda", "obl_imp", "obl_con",
)
CAMPOS_EDITABLES = (*DOCUMENTO_OBLIGACION, "obl_fec_emi", "obl_fec_ven", "obl_con")
CAMPOS_ECONOMICOS = ("proveedor", "moneda", "obl_imp")


def _bloquear_altas(modelo):
    # El bloqueo existe incluso si la tabla está vacía y se libera al cerrar la transacción.
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_advisory_xact_lock(hashtext(%s), hashtext(%s))",
            ["cuentas_por_pagar", modelo._meta.db_table],
        )


def _siguiente_codigo(modelo, prefijo):
    ultimo = modelo.objects.filter(pk__regex=rf"^{prefijo}[0-9]+$").aggregate(
        numero=Max(Cast(Substr("pk", len(prefijo) + 1), DecimalField(64, 0))),
    )["numero"]
    return f"{prefijo}{int(ultimo or 0) + 1:04d}"


def _normalizar_documento(datos):
    for campo, normalizar in (
        ("obl_doc_ser", normalizar_serie),
        ("obl_doc_num", normalizar_numero),
    ):
        if campo in datos:
            datos[campo] = normalizar(datos[campo])


def _validar_fechas(emision, vencimiento):
    if vencimiento < emision:
        raise ValidationError({
            "obl_fec_ven": ["El vencimiento debe ser igual o posterior a la emisión."],
        })


def _validar_comprobante(tipo, serie, *, verificar_activo):
    if verificar_activo and tipo.doc_tip_est_reg != "A":
        raise ValidationError({"tipo_comprobante": ["El tipo de comprobante debe estar activo."]})
    if tipo.doc_req_ser and not serie:
        raise ValidationError({"obl_doc_ser": ["El tipo de comprobante requiere serie."]})


def validar_alta_obligacion(datos):
    _validar_fechas(datos["obl_fec_emi"], datos["obl_fec_ven"])
    _validar_comprobante(
        datos["tipo_comprobante"], datos.get("obl_doc_ser", ""), verificar_activo=True,
    )
    errores = {}
    if datos["proveedor"].prv_est_reg != "A":
        errores["proveedor"] = ["El proveedor debe estar activo."]
    if datos["moneda"].mon_est_reg != "A":
        errores["moneda"] = ["La moneda debe estar activa."]
    elif datos["moneda"].pk not in {"PEN", "USD"}:
        errores["moneda"] = ["El registro de obligaciones admite PEN y USD."]
    if not datos["obl_doc_num"]:
        errores["obl_doc_num"] = ["El número del comprobante es obligatorio."]
    if Decimal(datos["obl_imp"]) <= 0:
        errores["obl_imp"] = ["El importe debe ser mayor que cero."]
    if errores:
        raise ValidationError(errores)


def validar_modificacion_obligacion(obligacion, datos):
    if obligacion.obl_est != EstadoObligacion.REGISTRADA:
        raise EstadoInvalidoError("Solo se pueden modificar obligaciones registradas.")

    inmutables = {
        campo: ["El dato económico es inmutable según RE_OblInmut."]
        for campo in CAMPOS_ECONOMICOS
        if campo in datos and datos[campo] != getattr(obligacion, campo)
    }
    if inmutables:
        raise ValidationError(inmutables)

    documento_actual = {
        campo: getattr(obligacion, campo) for campo in DOCUMENTO_OBLIGACION
    }
    _normalizar_documento(documento_actual)
    cambios_doc = {
        campo for campo, original in documento_actual.items()
        if datos.get(campo, original) != original
    }
    if cambios_doc and obligacion.calcular_total_pagado() > 0:
        raise EstadoInvalidoError(
            "No se puede cambiar el comprobante cuando existen pagos vigentes.",
            errores={campo: ["El comprobante tiene pagos vigentes."] for campo in sorted(cambios_doc)},
        )
    if cambios_doc:
        tipo = datos.get("tipo_comprobante", obligacion.tipo_comprobante)
        _validar_comprobante(
            tipo, datos.get("obl_doc_ser", documento_actual["obl_doc_ser"]),
            verificar_activo="tipo_comprobante" in cambios_doc,
        )
        if not datos.get("obl_doc_num", documento_actual["obl_doc_num"]):
            raise ValidationError({"obl_doc_num": ["El número del comprobante es obligatorio."]})
    _validar_fechas(
        datos.get("obl_fec_emi", obligacion.obl_fec_emi),
        datos.get("obl_fec_ven", obligacion.obl_fec_ven),
    )
    return cambios_doc


