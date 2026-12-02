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


def _verificar_comprobante_unico(datos, *, excluir=None):
    consulta = Obligacion.objects.vigentes().filter(
        proveedor=datos["proveedor"], tipo_comprobante=datos["tipo_comprobante"],
    )
    if excluir is not None:
        consulta = consulta.exclude(pk=excluir)
    # Los registros previos al CRUD pueden contener espacios externos en el número.
    consulta = consulta.alias(numero_normalizado=Func(
        "obl_doc_num", Value("^[[:space:]]+|[[:space:]]+$"), Value(""), Value("g"),
        function="REGEXP_REPLACE",
    )).filter(numero_normalizado=datos["obl_doc_num"])
    series = consulta.values_list("obl_doc_ser", flat=True)
    if any(normalizar_serie(serie) == datos["obl_doc_ser"] for serie in series):
        raise ComprobanteDuplicadoError()


def _extraer_referencias(datos):
    referencias = datos.pop("referencias_compra", None)
    orden_compra = datos.pop("referencia_compra_oc", None)
    if referencias is None and orden_compra is not None:
        orden_compra = orden_compra.strip()
        referencias = [{"ref_tip": "OC", "ref_ext": orden_compra}] if orden_compra else []
    return None if referencias is None else normalizar_referencias(referencias)


def _sincronizar_referencias(obligacion, referencias):
    actuales = list(obligacion.referencias_compra.order_by("pk").values("ref_tip", "ref_ext"))
    if actuales != referencias:
        obligacion.referencias_compra.all().delete()
        RefCompra.objects.bulk_create(
            RefCompra(obligacion=obligacion, **referencia) for referencia in referencias
        )


def _huella_persistida(obligacion):
    persistidos = {campo: getattr(obligacion, campo) for campo in HUELLA_OBLIGACION}
    persistidos["referencias_compra"] = obligacion.referencias_compra.values("ref_tip", "ref_ext")
    return construir_huella_alta(persistidos)


def _resolver_reenvio(obligacion, huella):
    try:
        original = obligacion.huella_alta.datos
    except HuellaAltaObligacion.DoesNotExist:
        original = _huella_persistida(obligacion)
    if original != huella:
        raise ConflictoIdempotencia()
    return obligacion, False


def registrar_obligacion(*, datos, actor):
    datos = datos.copy()
    token = datos.get("obl_sol_cod", "").strip()
    if not token or len(token) > 64:
        raise ValidationError({"obl_sol_cod": ["Indique una clave de 1 a 64 caracteres."]})
    datos["obl_sol_cod"] = token
    datos.setdefault("obl_doc_ser", "")
    _normalizar_documento(datos)
    referencias = _extraer_referencias(datos) or []
    huella = construir_huella_alta({**datos, "referencias_compra": referencias})

    try:
        with transaction.atomic():
            _bloquear_altas(Obligacion)
            previa = Obligacion.objects.select_for_update().por_token(token)
            if previa is not None:
                return _resolver_reenvio(previa, huella)

            for campo, modelo in (
                ("proveedor", Proveedor), ("tipo_comprobante", TipoComprobante), ("moneda", Moneda),
            ):
                datos[campo] = modelo.objects.select_for_update(no_key=True).get(pk=datos[campo].pk)
            validar_alta_obligacion(datos)
            _verificar_comprobante_unico(datos)
            if not datos.get("obl_cod"):
                datos["obl_cod"] = _siguiente_codigo(Obligacion, f"OBL-{timezone.localdate().year}-")
            datos["obl_reg_act"] = actor
            obligacion = Obligacion.objects.create(**datos)
            _sincronizar_referencias(obligacion, referencias)
            HuellaAltaObligacion.objects.create(obligacion=obligacion, datos=huella)
            return obligacion, True
    except IntegrityError as exc:
        error = traducir_integridad(exc)
        if (
            isinstance(error, (ComprobanteDuplicadoError, ConflictoIdempotencia))
            or nombre_restriccion(exc) == "f1t_obligacion_pkey"
        ):
            # La consulta ocurre tras revertir la transacción que perdió la carrera.
            with transaction.atomic():
                previa = Obligacion.objects.select_for_update().por_token(token)
                if previa is not None:
                    return _resolver_reenvio(previa, huella)
        raise error from exc


def _bloquear_obligacion(obl_cod):
    try:
        return Obligacion.objects.select_for_update().get(pk=obl_cod)
    except Obligacion.DoesNotExist as exc:
        raise NotFound("No se encontró la obligación indicada.") from exc


def modificar_obligacion(*, obligacion, datos):
    datos = datos.copy()
    _normalizar_documento(datos)
    referencias = _extraer_referencias(datos)
    try:
        with transaction.atomic():
            obligacion = _bloquear_obligacion(obligacion.pk)
            if "tipo_comprobante" in datos and datos["tipo_comprobante"].pk != obligacion.tipo_comprobante_id:
                datos["tipo_comprobante"] = TipoComprobante.objects.select_for_update(
                    no_key=True,
                ).get(pk=datos["tipo_comprobante"].pk)
            cambios_doc = validar_modificacion_obligacion(obligacion, datos)
            cambios = {
                campo: datos[campo] for campo in CAMPOS_EDITABLES
                if campo in datos and campo not in DOCUMENTO_OBLIGACION
            }
            if cambios_doc:
                documento = {
                    campo: datos.get(campo, getattr(obligacion, campo))
                    for campo in DOCUMENTO_OBLIGACION
                }
                _normalizar_documento(documento)
                _verificar_comprobante_unico(
                    {"proveedor": obligacion.proveedor, **documento}, excluir=obligacion.pk,
                )
                cambios.update(documento)
            if (cambios or referencias is not None) and not hasattr(obligacion, "huella_alta"):
                HuellaAltaObligacion.objects.create(
                    obligacion=obligacion, datos=_huella_persistida(obligacion),
                )
            for campo, valor in cambios.items():
                setattr(obligacion, campo, valor)
            if cambios:
                obligacion.save(update_fields=cambios.keys())
            if referencias is not None:
                _sincronizar_referencias(obligacion, referencias)
            return obligacion
    except IntegrityError as exc:
        raise traducir_integridad(exc) from exc


@transaction.atomic
def anular_obligacion(*, obl_cod, motivo, actor):
    obligacion = _bloquear_obligacion(obl_cod)
    if obligacion.obl_est == EstadoObligacion.ANULADA:
        raise EstadoInvalidoError("La obligación ya está anulada.")
    if obligacion.calcular_total_pagado() > 0:
        raise EstadoInvalidoError("No se puede anular una obligación con pagos vigentes.")
    motivo = motivo.strip()
    if not 10 <= len(motivo) <= 500:
        raise ValidationError({"motivo": ["El motivo debe tener entre 10 y 500 caracteres."]})
    obligacion.obl_est = EstadoObligacion.ANULADA
    obligacion.obl_anu_mot = motivo
    obligacion.obl_anu_ins = timezone.now()
    obligacion.obl_anu_act = actor
    obligacion.save(update_fields=["obl_est", "obl_anu_mot", "obl_anu_ins", "obl_anu_act"])
    return obligacion


