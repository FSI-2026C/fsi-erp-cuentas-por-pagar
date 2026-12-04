import re
from copy import deepcopy
from decimal import Decimal

from rest_framework.exceptions import ValidationError

from ..models import Obligacion
from .contratos import (
    PATRON_IMPORTE_AUTORIZADO,
    EventoCompraDTO,
    ProyeccionActivoFijoDTO,
    ProyeccionContableDTO,
)


def traducir_evento_compra(payload: dict) -> EventoCompraDTO:
    if not isinstance(payload, dict):
        raise ValidationError({"evento": ["Se requiere un objeto JSON."]})
    tipo = payload.get("tipo_evento")
    if tipo not in ("compra.registrada", "compra.anulada"):
        raise ValidationError({"tipo_evento": ["Se requiere compra.registrada o compra.anulada."]})

    registro = tipo == "compra.registrada"
    campos = {
        "evento_id": (128, True),
        "empresa": (128, True),
        "usuario": (128, True),
        "oc_cod": (128, True),
        "proveedor_doc_tip": (32, registro),
        "proveedor_doc_num": (64, registro),
        "moneda": (3, registro),
    }
    datos = {}
    errores = {}
    for campo, (maximo, requerido) in campos.items():
        valor = payload.get(campo)
        if valor is None and not requerido:
            datos[campo] = None
        elif isinstance(valor, str) and 0 < len(valor.strip()) <= maximo and "\x00" not in valor:
            datos[campo] = valor.strip()
        else:
            errores[campo] = [f"Se requiere texto de 1 a {maximo} caracteres."]

    if datos.get("moneda") not in (None, "PEN", "USD"):
        errores["moneda"] = ["La moneda debe ser PEN o USD."]

    importe = payload.get("importe_autorizado")
    importe_decimal = None
    if importe is not None or registro:
        if isinstance(importe, str) and re.fullmatch(PATRON_IMPORTE_AUTORIZADO, importe):
            importe_decimal = Decimal(importe)
        else:
            errores["importe_autorizado"] = [
                "Se requiere texto decimal con hasta 12 enteros y dos decimales.",
            ]
    if errores:
        raise ValidationError(errores)

    return EventoCompraDTO(
        tipo_evento=tipo, importe_autorizado=importe_decimal,
        payload_crudo=deepcopy(payload), **datos,
    )


def proyectar_para_control_activos(obligacion: Obligacion) -> ProyeccionActivoFijoDTO:
    return ProyeccionActivoFijoDTO(
        obl_cod=obligacion.pk,
        proveedor_cod=obligacion.proveedor_id,
        moneda=obligacion.moneda_id,
        importe=Decimal(obligacion.obl_imp),
        estado=obligacion.obl_est,
        referencias_compra=tuple(sorted(
            (referencia.ref_tip, referencia.ref_ext)
            for referencia in obligacion.referencias_compra.all()
        )),
    )


def proyectar_para_motor_contable(obligacion: Obligacion) -> ProyeccionContableDTO:
    return ProyeccionContableDTO(
        obl_cod=obligacion.pk,
        proveedor_cod=obligacion.proveedor_id,
        tipo_comprobante=obligacion.tipo_comprobante_id,
        serie=obligacion.obl_doc_ser,
        numero=obligacion.obl_doc_num,
        fecha_emision=obligacion.obl_fec_emi,
        fecha_vencimiento=obligacion.obl_fec_ven,
        moneda=obligacion.moneda_id,
        importe=Decimal(obligacion.obl_imp),
        concepto=obligacion.obl_con,
        estado=obligacion.obl_est,
    )
