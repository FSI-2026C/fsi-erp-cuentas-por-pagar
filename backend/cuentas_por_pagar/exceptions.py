import logging

from django.db import IntegrityError
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler, set_rollback

logger = logging.getLogger(__name__)


class ErrorNegocio(APIException):
    status_code = 400
    codigo = "ERROR_NEGOCIO"
    mensaje = "La operación incumple una regla de negocio."

    def __init__(self, mensaje=None, *, codigo=None, errores=None):
        self.codigo = codigo or self.codigo
        self.mensaje = mensaje or self.mensaje
        self.errores = errores if errores is not None else {}
        super().__init__(detail=self.mensaje, code=self.codigo)


class ConflictoNegocio(ErrorNegocio):
    status_code = 409
    codigo = "CONFLICTO_NEGOCIO"


class ConflictoIdempotencia(ConflictoNegocio):
    codigo = "CONFLICTO_IDEMPOTENCIA"
    mensaje = "La clave de idempotencia ya está asociada a datos distintos."


class ComprobanteDuplicadoError(ConflictoNegocio):
    codigo = "COMPROBANTE_DUPLICADO"
    mensaje = "Ya existe una obligación registrada para el mismo comprobante."


class EstadoInvalidoError(ConflictoNegocio):
    codigo = "ESTADO_INVALIDO"
    mensaje = "El estado actual impide realizar la operación."


class ErrorIntegracionExterna(ErrorNegocio):
    status_code = 502
    codigo = "INTEGRACION_NO_DISPONIBLE"
    mensaje = "La integración externa no está disponible."


class ProveedorDuplicadoError(ConflictoNegocio):
    codigo = "PROVEEDOR_DUPLICADO"
    mensaje = "Ya existe un proveedor con el mismo tipo y número de documento."


def nombre_restriccion(exc):
    return getattr(getattr(exc.__cause__, "diag", None), "constraint_name", None)


def traducir_integridad(exc):
    restriccion = nombre_restriccion(exc)
    conflictos = {
        "uq_obligacion_comprobante_vigente": ComprobanteDuplicadoError,
        "uq_proveedor_identidad": ProveedorDuplicadoError,
        "f1t_obligacion_obl_sol_cod_key": ConflictoIdempotencia,
    }
    if restriccion in conflictos:
        return conflictos[restriccion]()

    validaciones = {
        "ck_obligacion_importe_positivo": ("obl_imp", "El importe debe ser mayor que cero."),
        "ck_obligacion_vencimiento_valido": (
            "obl_fec_ven", "El vencimiento debe ser igual o posterior a la emisión.",
        ),
        "ck_obligacion_estado_valido": ("obl_est", "El estado de la obligación es inválido."),
        "ck_obligacion_anulacion_coherente": (
            "obl_est", "El estado y los datos de anulación deben ser coherentes.",
        ),
    }
    if restriccion in validaciones:
        campo, mensaje = validaciones[restriccion]
        return ValidationError({campo: [mensaje]})

    codigos_primarios = {
        "f1t_obligacion_pkey": "obl_cod",
        "f1m_proveedor_pkey": "prv_cod",
    }
    if restriccion in codigos_primarios:
        return ConflictoNegocio(
            "El código indicado ya está en uso.",
            errores={codigos_primarios[restriccion]: ["El código debe ser único."]},
        )

    sqlstate = getattr(exc.__cause__, "sqlstate", None)
    if sqlstate in {"23503", "23505", "23P01"}:
        return ConflictoNegocio("Los datos entran en conflicto con un registro existente.")
    return ErrorNegocio("Los datos incumplen una restricción de integridad.")


def manejador_excepciones(exc, context):
    if isinstance(exc, IntegrityError):
        exc = traducir_integridad(exc)
    respuesta = exception_handler(exc, context)
    if respuesta is None:
        logger.error("Error inesperado al procesar una solicitud de la API", exc_info=exc)
        set_rollback()
        return Response({
            "codigo": "ERROR_INTERNO",
            "mensaje": "Ocurrió un error interno al procesar la solicitud.",
            "errores": {},
        }, status=500)

    if isinstance(exc, ErrorNegocio):
        codigo, mensaje, errores = exc.codigo, exc.mensaje, exc.errores
    elif isinstance(exc, ValidationError):
        codigo, mensaje = "ERROR_VALIDACION", "Revise los datos de la solicitud."
        errores = respuesta.data
        if not isinstance(errores, dict):
            errores = {"datos": errores}
    else:
        codigos = {
            400: "SOLICITUD_INVALIDA",
            401: "NO_AUTENTICADO",
            403: "ACCESO_DENEGADO",
            404: "NO_ENCONTRADO",
            405: "METODO_NO_PERMITIDO",
            406: "FORMATO_NO_ACEPTADO",
            415: "TIPO_CONTENIDO_NO_SOPORTADO",
            429: "LIMITE_SOLICITUDES",
        }
        codigo = codigos.get(respuesta.status_code, f"HTTP_{respuesta.status_code}")
        mensaje = str(respuesta.data.get("detail", "No se pudo procesar la solicitud."))
        errores = {}
    respuesta.data = {"codigo": codigo, "mensaje": mensaje, "errores": errores}
    return respuesta
