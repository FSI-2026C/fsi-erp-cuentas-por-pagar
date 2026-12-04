from decimal import Decimal

from django.conf import settings
from django.db import connection, transaction
from django.db.models import Case, Sum, When
from rest_framework.exceptions import ValidationError

from ..exceptions import ConflictoNegocio, EstadoInvalidoError
from ..models import EstadoObligacion, Moneda, Proveedor, RefCompra, RegistroEventoIntegracion
from .configuracion import obtener_puerto_compras
from .contratos import OrdenCompraExternaDTO
from .puertos import PuertoCompras
from .traductores import traducir_evento_compra


def _bloquear_orden(oc_cod: str) -> None:
    if connection.vendor == "postgresql":
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [f"cxp:oc:{oc_cod}"])


def _consultar_orden_sincronizada(oc_cod: str) -> RegistroEventoIntegracion | None:
    # La anulación prevalece ante entregas desordenadas sin versión de la orden.
    return RegistroEventoIntegracion.objects.filter(
        empresa=settings.ERP_CODIGO_EMPRESA, oc_cod=oc_cod,
    ).order_by(Case(When(estado_orden="ANULADA", then=0), default=1), "-pk").first()


@transaction.atomic
def validar_facturacion_contra_oc(
    *,
    oc_cod: str,
    proveedor: Proveedor,
    moneda: Moneda,
    importe_nuevo: Decimal,
    excluir_obl_cod: str | None = None,
    puerto_compras: PuertoCompras | None = None,
) -> None:
    _bloquear_orden(oc_cod)
    orden: RegistroEventoIntegracion | OrdenCompraExternaDTO | None = _consultar_orden_sincronizada(oc_cod)
    if orden is None:
        puerto = puerto_compras if puerto_compras is not None else obtener_puerto_compras()
        orden = puerto.consultar_orden(oc_cod)
    if orden is None:
        return
    # La proyección de una anulación puede carecer de los datos económicos.
    if orden.estado_orden == "ANULADA":
        raise EstadoInvalidoError(
            f"La orden de compra {oc_cod} está anulada.", codigo="ORDEN_COMPRA_ANULADA",
        )
    if orden.moneda != moneda.mon_cod:
        raise ConflictoNegocio(
            f"La moneda de la obligación debe coincidir con la de la orden {oc_cod}.",
            codigo="MONEDA_OC_NO_COINCIDE",
        )
    if (proveedor.prv_doc_tip, proveedor.prv_doc_num) != (
        orden.proveedor_doc_tip, orden.proveedor_doc_num,
    ):
        raise ConflictoNegocio(
            f"El proveedor de la obligación debe coincidir con el de la orden {oc_cod}.",
            codigo="PROVEEDOR_OC_NO_COINCIDE",
        )

    referencias = RefCompra.objects.filter(
        ref_tip="OC", ref_ext=oc_cod, obligacion__obl_est=EstadoObligacion.REGISTRADA,
    )
    if excluir_obl_cod is not None:
        referencias = referencias.exclude(obligacion_id=excluir_obl_cod)
    acumulado = referencias.aggregate(
        total=Sum("obligacion__obl_imp", default=Decimal("0.00")),
    )["total"]
    saldo = orden.importe_autorizado - acumulado
    if importe_nuevo > saldo:
        saldo_texto = format(saldo, ".2f")
        raise ConflictoNegocio(
            f"El importe excede el saldo disponible de la orden {oc_cod} ({orden.moneda} {saldo_texto}).",
            codigo="SALDO_OC_EXCEDIDO",
            errores={"saldo_disponible": saldo_texto},
        )


def procesar_evento_compra(*, payload: dict, actor: str = "integracion.compras") -> dict:
    evento = traducir_evento_compra(payload)
    if evento.empresa != settings.ERP_CODIGO_EMPRESA:
        raise ValidationError({"empresa": ["La empresa no corresponde a esta instancia de CxP."]})

    estado = "ANULADA" if evento.tipo_evento == "compra.anulada" else "APROBADA"
    with transaction.atomic():
        _bloquear_orden(evento.oc_cod)
        registro, creado = RegistroEventoIntegracion.objects.get_or_create(
            evento_id=evento.evento_id,
            defaults={
                "empresa": evento.empresa,
                "usuario": evento.usuario,
                "oc_cod": evento.oc_cod,
                "estado_orden": estado,
                "proveedor_doc_tip": evento.proveedor_doc_tip,
                "proveedor_doc_num": evento.proveedor_doc_num,
                "moneda": evento.moneda,
                "importe_autorizado": evento.importe_autorizado,
                "procesado_por": actor,
            },
        )
    return {"evento_id": registro.evento_id, "procesado_previamente": not creado}
