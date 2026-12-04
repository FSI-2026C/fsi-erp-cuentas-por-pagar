from decimal import Decimal

import pytest
from django.core.management import call_command
from django.utils import timezone

from cuentas_por_pagar.models import MedioPago, Moneda, Proveedor, ReversoPago, TipoComprobante


@pytest.fixture
def catalogos():
    call_command("cargar_catalogos", verbosity=0)


@pytest.fixture
def proveedor():
    return Proveedor.objects.create(
        prv_cod="PRV-0001", prv_doc_tip="6", prv_doc_num="20123456789",
        prv_nom="Distribuidora Andina", prv_est_reg="A",
    )


@pytest.fixture
def datos_obligacion(catalogos, proveedor):
    hoy = timezone.localdate()
    return {
        "obl_sol_cod": "solicitud-1",
        "proveedor": proveedor,
        "tipo_comprobante": TipoComprobante.objects.get(pk="01"),
        "obl_doc_ser": " f001 ",
        "obl_doc_num": " 000-001 ",
        "obl_fec_emi": hoy,
        "obl_fec_ven": hoy,
        "moneda": Moneda.objects.get(pk="PEN"),
        "obl_imp": Decimal("125.50"),
        "obl_con": "Insumos de oficina",
    }


@pytest.fixture
def crear_pago():
    def crear(obligacion, importe, *, codigo="PAG-01", revertido=False):
        pago = obligacion.pagos.create(
            pag_cod=codigo, pag_sol_cod=f"token-{codigo}", pag_fec=obligacion.obl_fec_emi,
            pag_imp=importe, medio_pago=MedioPago.objects.get(pk="EFECTIVO"), pag_reg_act="cajero",
        )
        if revertido:
            ReversoPago.objects.create(
                pago=pago, rev_sol_cod=f"rev-{codigo}",
                rev_mot="Reversión de prueba", rev_reg_act="supervisor",
            )
        return pago

    return crear
