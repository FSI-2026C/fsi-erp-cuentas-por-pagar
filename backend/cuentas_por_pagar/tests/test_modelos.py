from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from cuentas_por_pagar.models import (
    EstadoObligacion,
    MedioPago,
    Moneda,
    Obligacion,
    Proveedor,
    ReversoPago,
    TipoComprobante,
)


pytestmark = pytest.mark.django_db


@pytest.fixture
def crear_obligacion():
    proveedor = Proveedor.objects.create(
        prv_cod="PRV-001",
        prv_doc_tip="RUC",
        prv_doc_num="20123456789",
        prv_nom="Proveedor de prueba",
        prv_est_reg="A",
    )
    tipo = TipoComprobante.objects.create(
        doc_tip_cod="FACTURA", doc_tip_des="Factura", doc_tip_est_reg="A"
    )
    moneda = Moneda.objects.create(mon_cod="PEN", mon_des="Sol peruano", mon_est_reg="A")

    def crear(codigo, **campos):
        datos = {
            "obl_cod": codigo,
            "obl_sol_cod": f"token-{codigo}",
            "proveedor": proveedor,
            "tipo_comprobante": tipo,
            "obl_doc_ser": "F001",
            "obl_doc_num": codigo,
            "obl_fec_emi": date(2026, 1, 1),
            "obl_fec_ven": date(2026, 1, 31),
            "moneda": moneda,
            "obl_imp": Decimal("100.00"),
            "obl_reg_act": "registrador",
        }
        datos.update(campos)
        return Obligacion.objects.create(**datos)

    return crear


@pytest.fixture
def datos_anulacion():
    return {
        "obl_est": EstadoObligacion.ANULADA,
        "obl_anu_mot": "Comprobante anulado",
        "obl_anu_ins": timezone.now(),
        "obl_anu_act": "supervisor",
    }


@pytest.mark.parametrize(
    ("codigo", "descripcion", "requiere_serie"),
    [("FACTURA", "Factura", True), ("RECIBO", "Recibo", False)],
    ids=["con-serie", "sin-serie"],
)
def test_tipo_comprobante_persiste_requisito_de_serie(codigo, descripcion, requiere_serie):
    TipoComprobante.objects.create(
        doc_tip_cod=codigo,
        doc_tip_des=descripcion,
        doc_req_ser=requiere_serie,
        doc_tip_est_reg="A",
    )

    tipo = TipoComprobante.objects.get(pk=codigo)
    assert tipo.doc_tip_des == descripcion
    assert tipo.doc_req_ser is requiere_serie
    assert tipo.doc_tip_est_reg == "A"


@pytest.mark.parametrize(
    ("codigo", "descripcion"),
    [("PEN", "Sol peruano"), ("USD", "Dólar estadounidense")],
    ids=["PEN", "USD"],
)
def test_moneda_se_crea_y_recupera(codigo, descripcion):
    Moneda.objects.create(mon_cod=codigo, mon_des=descripcion, mon_est_reg="A")

    moneda = Moneda.objects.get(pk=codigo)
    assert moneda.mon_des == descripcion
    assert moneda.mon_est_reg == "A"


def test_identidad_del_proveedor_es_unica_por_tipo_y_numero():
    datos = {
        "prv_doc_tip": "RUC",
        "prv_doc_num": "20123456789",
        "prv_nom": "Proveedor de prueba",
        "prv_est_reg": "A",
    }
    Proveedor.objects.create(prv_cod="PRV-001", **datos)

    with pytest.raises(IntegrityError) as error, transaction.atomic():
        Proveedor.objects.create(prv_cod="PRV-002", **datos)

    assert error.value.__cause__.diag.constraint_name == "uq_proveedor_identidad"

    Proveedor.objects.create(
        prv_cod="PRV-002", **{**datos, "prv_doc_tip": "OTRO"}
    )
    Proveedor.objects.create(
        prv_cod="PRV-003", **{**datos, "prv_doc_num": "20987654321"}
    )
    assert Proveedor.objects.count() == 3


@pytest.mark.parametrize(
    "importe", [Decimal("0.00"), Decimal("-0.01")], ids=["cero", "negativo"]
)
def test_obligacion_rechaza_importe_no_positivo(crear_obligacion, importe):
    with pytest.raises(IntegrityError) as error, transaction.atomic():
        crear_obligacion("OBL-001", obl_imp=importe)

    assert error.value.__cause__.diag.constraint_name == "ck_obligacion_importe_positivo"


def test_vencimiento_de_obligacion_es_igual_o_posterior_a_emision(crear_obligacion):
    emision = date(2026, 1, 10)

    with pytest.raises(IntegrityError) as error, transaction.atomic():
        crear_obligacion(
            "OBL-001", obl_fec_emi=emision, obl_fec_ven=emision - timedelta(days=1)
        )

    assert error.value.__cause__.diag.constraint_name == "ck_obligacion_vencimiento_valido"

    obligacion = crear_obligacion("OBL-001", obl_fec_emi=emision, obl_fec_ven=emision)
    assert Obligacion.objects.get(pk=obligacion.pk).obl_fec_ven == emision


@pytest.mark.parametrize("campo", ["obl_anu_mot", "obl_anu_ins", "obl_anu_act"])
def test_obligacion_registrada_rechaza_datos_de_anulacion(
    crear_obligacion, datos_anulacion, campo
):
    with pytest.raises(IntegrityError) as error, transaction.atomic():
        crear_obligacion("OBL-001", **{campo: datos_anulacion[campo]})

    assert error.value.__cause__.diag.constraint_name == "ck_obligacion_anulacion_coherente"


@pytest.mark.parametrize(
    ("campo", "valor"), [("obl_anu_mot", ""), ("obl_anu_ins", None), ("obl_anu_act", "")],
    ids=["sin-motivo", "sin-instante", "sin-actor"],
)
def test_obligacion_anulada_requiere_todos_los_datos_de_anulacion(
    crear_obligacion, datos_anulacion, campo, valor
):
    with pytest.raises(IntegrityError) as error, transaction.atomic():
        crear_obligacion("OBL-001", **{**datos_anulacion, campo: valor})

    assert error.value.__cause__.diag.constraint_name == "ck_obligacion_anulacion_coherente"


def test_obligaciones_vigentes_rechazan_comprobante_duplicado(crear_obligacion):
    crear_obligacion("OBL-001", obl_doc_num="000123")

    with pytest.raises(IntegrityError) as error, transaction.atomic():
        crear_obligacion("OBL-002", obl_doc_num="000123")

    assert error.value.__cause__.diag.constraint_name == "uq_obligacion_comprobante_vigente"


def test_comprobante_se_puede_registrar_de_nuevo_tras_anular(
    crear_obligacion, datos_anulacion
):
    anterior = crear_obligacion("OBL-001", obl_doc_num="000123")
    Obligacion.objects.filter(pk=anterior.pk).update(**datos_anulacion)

    nueva = crear_obligacion("OBL-002", obl_doc_num="000123")

    assert dict(
        Obligacion.objects.filter(obl_doc_num="000123").values_list("pk", "obl_est")
    ) == {anterior.pk: EstadoObligacion.ANULADA, nueva.pk: EstadoObligacion.REGISTRADA}


def test_queryset_filtra_obligaciones_por_estado(crear_obligacion, datos_anulacion):
    vigente = crear_obligacion("OBL-001")
    anulada = crear_obligacion("OBL-002", **datos_anulacion)

    assert list(Obligacion.objects.vigentes()) == [vigente]
    assert list(Obligacion.objects.anuladas()) == [anulada]


def test_queryset_vencidas_incluye_solo_vigentes_anteriores_al_corte(
    crear_obligacion, datos_anulacion, monkeypatch
):
    corte = date(2026, 2, 1)
    monkeypatch.setattr(timezone, "localdate", lambda: corte)
    ayer = corte - timedelta(days=1)
    emision = ayer - timedelta(days=1)
    vencida = crear_obligacion("OBL-001", obl_fec_emi=emision, obl_fec_ven=ayer)
    al_corte = crear_obligacion("OBL-002", obl_fec_emi=emision, obl_fec_ven=corte)
    manana = corte + timedelta(days=1)
    crear_obligacion("OBL-003", obl_fec_emi=emision, obl_fec_ven=manana)
    crear_obligacion(
        "OBL-004", obl_fec_emi=emision, obl_fec_ven=ayer, **datos_anulacion
    )

    assert list(Obligacion.objects.vencidas(corte)) == [vencida]
    assert list(Obligacion.objects.vencidas()) == [vencida]
    assert set(Obligacion.objects.vencidas(manana)) == {vencida, al_corte}


def test_queryset_por_token_recupera_una_obligacion_o_devuelve_none(crear_obligacion):
    crear_obligacion("OBL-001")
    obligacion = crear_obligacion("OBL-002")

    assert Obligacion.objects.por_token(obligacion.obl_sol_cod) == obligacion
    assert Obligacion.objects.por_token("token-inexistente") is None
    assert Obligacion.objects.por_token("") is None
    assert Obligacion.objects.por_token(None) is None


def test_queryset_con_saldo_descuenta_pagos_efectivos_y_excluye_revertidos(
    crear_obligacion,
):
    obligacion = crear_obligacion("OBL-001")
    efectivo = MedioPago.objects.create(
        med_cod="EFECTIVO", med_des="Efectivo", med_est_reg="A"
    )
    datos_pago = {
        "pag_fec": obligacion.obl_fec_emi,
        "medio_pago": efectivo,
        "pag_reg_act": "cajero",
    }
    obligacion.pagos.create(
        pag_cod="PAG-001", pag_sol_cod="token-pago-1", pag_imp=Decimal("30.25"), **datos_pago
    )
    pago_revertido = obligacion.pagos.create(
        pag_cod="PAG-002", pag_sol_cod="token-pago-2", pag_imp=Decimal("20.15"), **datos_pago
    )

    antes_del_reverso = Obligacion.objects.con_saldo().get(pk=obligacion.pk)
    assert antes_del_reverso.total_pagado == Decimal("50.40")
    assert antes_del_reverso.saldo == Decimal("49.60")

    ReversoPago.objects.create(
        pago=pago_revertido,
        rev_sol_cod="token-reverso-1",
        rev_mot="Pago duplicado",
        rev_reg_act="supervisor",
    )

    despues_del_reverso = Obligacion.objects.con_saldo().get(pk=obligacion.pk)
    assert despues_del_reverso.total_pagado == Decimal("30.25")
    assert despues_del_reverso.saldo == Decimal("69.75")


def test_queryset_con_saldo_devuelve_cero_para_obligacion_anulada(
    crear_obligacion, datos_anulacion
):
    anulada = crear_obligacion("OBL-001", **datos_anulacion)

    resultado = Obligacion.objects.con_saldo().get(pk=anulada.pk)
    assert resultado.total_pagado == Decimal("0.00")
    assert resultado.saldo == Decimal("0.00")
