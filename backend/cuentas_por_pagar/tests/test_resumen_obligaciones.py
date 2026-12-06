from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from cuentas_por_pagar.models import Moneda, Obligacion, Proveedor, TipoComprobante
from cuentas_por_pagar.services import anular_obligacion, registrar_obligacion


@pytest.mark.django_db
def test_resumen_vacio_expone_monedas_y_ceros(catalogos):
    cliente = APIClient()
    respuesta = cliente.get("/api/obligaciones/resumen/")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["conteos"] == {
        "total_registradas": 0,
        "pendientes_pago": 0,
        "vencidas": 0,
        "por_vencer_7d": 0,
        "pagadas": 0,
        "anuladas": 0,
    }
    assert [item["moneda"] for item in datos["saldos_por_moneda"]] == ["PEN", "USD"]
    for item in datos["saldos_por_moneda"]:
        assert item["saldo_por_pagar"] == "0.00"
        assert item["saldo_vencido"] == "0.00"
        assert item["cantidad_pendientes"] == 0
    assert datos["por_proveedor"] == []
    assert datos["alertas_vencimiento"] == []


@pytest.mark.django_db
def test_resumen_separa_monedas_descuenta_pagos_y_ordena_alertas(catalogos, proveedor, crear_pago):
    hoy = timezone.localdate()
    factura = TipoComprobante.objects.get(pk="01")
    recibo = TipoComprobante.objects.get(pk="14")
    pen = Moneda.objects.get(pk="PEN")
    usd = Moneda.objects.get(pk="USD")
    segundo = Proveedor.objects.create(
        prv_cod="PRV-0002", prv_doc_tip="6", prv_doc_num="20555666777",
        prv_nom="Servicios Logísticos Sur", prv_est_reg="A",
    )

    # 1. Vencida en PEN con dos pagos parciales + uno revertido (1000.00 - 100.00 - 150.00 = 750.00)
    vencida, _ = registrar_obligacion(
        datos={
            "obl_sol_cod": "res-1", "proveedor": proveedor, "tipo_comprobante": factura,
            "obl_doc_ser": "F001", "obl_doc_num": "0001",
            "obl_fec_emi": hoy - timedelta(days=20), "obl_fec_ven": hoy - timedelta(days=5),
            "moneda": pen, "obl_imp": Decimal("1000.00"), "obl_con": "Mercadería",
        },
        actor="tester",
    )
    crear_pago(vencida, Decimal("100.00"), codigo="PAG-RES-1A")
    crear_pago(vencida, Decimal("150.00"), codigo="PAG-RES-1B")
    crear_pago(vencida, Decimal("500.00"), codigo="PAG-RES-1REV", revertido=True)

    # 2. Próxima (<= 7d) en USD sin pagos (400.50 pendiente)
    registrar_obligacion(
        datos={
            "obl_sol_cod": "res-2", "proveedor": segundo, "tipo_comprobante": recibo,
            "obl_doc_ser": "", "obl_doc_num": "99001",
            "obl_fec_emi": hoy - timedelta(days=5), "obl_fec_ven": hoy + timedelta(days=3),
            "moneda": usd, "obl_imp": Decimal("400.50"), "obl_con": "Flete internacional",
        },
        actor="tester",
    )

    # 3. Vigente > 7d en PEN (200.00 pendiente)
    registrar_obligacion(
        datos={
            "obl_sol_cod": "res-3", "proveedor": proveedor, "tipo_comprobante": factura,
            "obl_doc_ser": "F001", "obl_doc_num": "0002",
            "obl_fec_emi": hoy, "obl_fec_ven": hoy + timedelta(days=20),
            "moneda": pen, "obl_imp": Decimal("200.00"),
        },
        actor="tester",
    )

    # 4. Pagada totalmente en PEN (no suma saldo pendiente)
    pagada, _ = registrar_obligacion(
        datos={
            "obl_sol_cod": "res-4", "proveedor": proveedor, "tipo_comprobante": factura,
            "obl_doc_ser": "F001", "obl_doc_num": "0003",
            "obl_fec_emi": hoy - timedelta(days=10), "obl_fec_ven": hoy - timedelta(days=2),
            "moneda": pen, "obl_imp": Decimal("300.00"),
        },
        actor="tester",
    )
    crear_pago(pagada, Decimal("300.00"), codigo="PAG-RES-2")

    # 5. Anulada en USD (no integra saldos ni alertas)
    anulada, _ = registrar_obligacion(
        datos={
            "obl_sol_cod": "res-5", "proveedor": segundo, "tipo_comprobante": factura,
            "obl_doc_ser": "F002", "obl_doc_num": "0009",
            "obl_fec_emi": hoy, "obl_fec_ven": hoy + timedelta(days=5),
            "moneda": usd, "obl_imp": Decimal("9000.00"),
        },
        actor="tester",
    )
    anular_obligacion(
        obl_cod=anulada.obl_cod,
        motivo="Comprobante registrado en moneda incorrecta.",
        actor="tester",
    )

    cliente = APIClient()
    respuesta = cliente.get("/api/obligaciones/resumen/")
    assert respuesta.status_code == 200
    datos = respuesta.json()

    assert datos["conteos"] == {
        "total_registradas": 4,
        "pendientes_pago": 3,
        "vencidas": 2,
        "por_vencer_7d": 1,
        "pagadas": 1,
        "anuladas": 1,
    }

    saldos = {item["moneda"]: item for item in datos["saldos_por_moneda"]}
    assert saldos["PEN"]["total_registrado"] == "1500.00"
    assert saldos["PEN"]["saldo_por_pagar"] == "950.00"
    assert saldos["PEN"]["saldo_vencido"] == "750.00"
    assert saldos["PEN"]["cantidad_pendientes"] == 2

    assert saldos["USD"]["total_registrado"] == "400.50"
    assert saldos["USD"]["saldo_por_pagar"] == "400.50"
    assert saldos["USD"]["saldo_vencido"] == "0.00"
    assert saldos["USD"]["cantidad_pendientes"] == 1

    estados = {item["clave"]: item for item in datos["por_estado"]}
    assert estados["VENCIDA"]["cantidad"] == 1
    assert estados["VENCIDA"]["saldo_pen"] == "750.00"
    assert estados["PROXIMA"]["cantidad"] == 1
    assert estados["PROXIMA"]["saldo_usd"] == "400.50"
    assert estados["VIGENTE"]["cantidad"] == 1
    assert estados["VIGENTE"]["saldo_pen"] == "200.00"
    assert estados["PAGADA"]["cantidad"] == 1
    assert estados["ANULADA"]["cantidad"] == 1
    assert estados["ANULADA"]["saldo_usd"] == "0.00"

    assert [item["prv_cod"] for item in datos["por_proveedor"]] == ["PRV-0001", "PRV-0002"]
    assert datos["por_proveedor"][0]["saldo_pen"] == "950.00"
    assert datos["por_proveedor"][1]["saldo_usd"] == "400.50"

    alertas = datos["alertas_vencimiento"]
    assert [a["obl_cod"] for a in alertas] == [
        vencida.obl_cod,
        Obligacion.objects.get(obl_sol_cod="res-2").obl_cod,
        Obligacion.objects.get(obl_sol_cod="res-3").obl_cod,
    ]
    assert alertas[0]["comprobante"] == "F001-0001"
    assert alertas[0]["condicion_vencimiento"] == "VENCIDA"
    assert alertas[0]["dias_restantes"] == -5
    assert alertas[1]["comprobante"] == "99001"
    assert alertas[1]["dias_restantes"] == 3
