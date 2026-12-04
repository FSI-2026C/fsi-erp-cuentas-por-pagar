import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from threading import Barrier
from urllib.error import URLError
from urllib.request import Request, urlopen

import pytest
from django.db import IntegrityError, connection, connections, transaction
from django.db.migrations.recorder import MigrationRecorder
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from cuentas_por_pagar.exceptions import ErrorIntegracionExterna, nombre_restriccion
from cuentas_por_pagar.integraciones.adaptadores.compras_http import ComprasHttpAdapter
from cuentas_por_pagar.integraciones.configuracion import obtener_puerto_compras
from cuentas_por_pagar.models import (
    Banco, MedioPago, Moneda, Obligacion, Proveedor, RefCompra, RegistroEventoIntegracion,
    TipoComprobante,
)
from cuentas_por_pagar.services import registrar_obligacion

pytestmark = pytest.mark.django_db
OBLIGACIONES = "/api/obligaciones/"
PROVEEDORES = "/api/proveedores/"
EVENTOS = "/api/integracion/compras/eventos/"
OC = "OC-2026-1000"
EMPRESA = "FSI-CXP-QA"
ACTOR = "qa.cxp"
MOTIVO = "Corrección de comprobante en la prueba de aceptación."
FECHA_CORTE = date(2026, 12, 4)
SQL_SEMILLAS = Path(__file__).resolve().parents[3] / "database" / "02_datos_prueba.sql"


@pytest.fixture
def cliente():
    return APIClient()


@pytest.fixture(autouse=True)
def entorno_compras(settings):
    settings.ERP_CODIGO_EMPRESA = EMPRESA
    settings.INTEGRACION_COMPRAS_MODO = "SIMULADO"


@pytest.fixture
def payload(datos_obligacion):
    return {
        **datos_obligacion,
        "proveedor": datos_obligacion["proveedor"].pk,
        "tipo_comprobante": datos_obligacion["tipo_comprobante"].pk,
        "moneda": datos_obligacion["moneda"].pk,
        "obl_fec_emi": datos_obligacion["obl_fec_emi"].isoformat(),
        "obl_fec_ven": datos_obligacion["obl_fec_ven"].isoformat(),
        "obl_imp": str(datos_obligacion["obl_imp"]),
    }


@pytest.fixture
def cargar_semillas():
    def ejecutar():
        assert connection.vendor == "postgresql"
        assert not connection.in_atomic_block
        with connection.cursor() as cursor:
            cursor.execute(SQL_SEMILLAS.read_text(encoding="utf-8"))

    return ejecutar


@pytest.fixture
def semillas(cargar_semillas, monkeypatch):
    assert MigrationRecorder(connection).migration_qs.filter(
        app="cuentas_por_pagar", name="0004_integracion_compras",
    ).exists()
    cargar_semillas()
    monkeypatch.setattr("django.utils.timezone.localdate", lambda: FECHA_CORTE)


def alta(cliente, payload, **cambios):
    respuesta = cliente.post(OBLIGACIONES, {**payload, **cambios}, format="json")
    assert respuesta.status_code == 201, respuesta.data
    return respuesta.data


def error_api(respuesta, estado, codigo, campo=None):
    assert respuesta.status_code == estado, respuesta.data
    assert respuesta.data["codigo"] == codigo, respuesta.data
    if campo:
        assert campo in respuesta.data["errores"], respuesta.data


def rechazo_bd(restriccion, operacion, **datos):
    with pytest.raises(IntegrityError) as error, transaction.atomic():
        operacion(**datos)
    assert nombre_restriccion(error.value) == restriccion


def detalle(codigo):
    return f"{OBLIGACIONES}{codigo}/"


def anular(cliente, codigo, **datos):
    return cliente.post(f"{detalle(codigo)}anular/", datos, format="json")


@pytest.mark.django_db(transaction=True)
def test_carga_sql_con_esquema_0004_e_idempotencia(semillas, cargar_semillas):
    modelos = (TipoComprobante, Moneda, Proveedor, Obligacion, RefCompra, MedioPago, Banco)
    primera_carga = [list(modelo.objects.order_by("pk").values_list()) for modelo in modelos]
    assert [len(filas) for filas in primera_carga] == [6, 3, 6, 6, 2, 2, 4]
    assert dict(TipoComprobante.objects.values_list("pk", "doc_tip_est_reg")) == {
        "01": "A", "02": "A", "03": "A", "08": "A", "14": "A", "99": "I",
    }
    assert not TipoComprobante.objects.get(pk="14").doc_req_ser
    assert dict(Moneda.objects.values_list("pk", "mon_est_reg")) == {"PEN": "A", "USD": "A", "EUR": "I"}
    assert list(Proveedor.objects.values_list("pk", "prv_est_reg").order_by("pk")) == [
        (f"PRV-{i:03}", "A" if i < 6 else "I") for i in range(1, 7)
    ]
    assert [
        (o.pk, o.condicion_vencimiento, o.moneda_id, o.obl_doc_ser, o.obl_est)
        for o in Obligacion.objects.order_by("pk")
    ] == [
        ("OBL-2026-0001", "VIGENTE", "PEN", "F001", "REGISTRADA"),
        ("OBL-2026-0002", "VIGENTE", "PEN", "F002", "REGISTRADA"),
        ("OBL-2026-0003", "VENCIDA", "PEN", "E001", "REGISTRADA"),
        ("OBL-2026-0004", "VIGENTE", "USD", "F003", "REGISTRADA"),
        ("OBL-2026-0005", "VIGENTE", "PEN", "", "REGISTRADA"),
        ("OBL-2026-0006", "NO_APLICA", "PEN", "F002", "ANULADA"),
    ]
    assert set(RefCompra.objects.values_list("obligacion_id", "ref_tip", "ref_ext")) == {
        ("OBL-2026-0001", "OC", "OC-2026-0142"), ("OBL-2026-0004", "OC", "OC-2026-0210"),
    }

    cargar_semillas()
    assert [list(modelo.objects.order_by("pk").values_list()) for modelo in modelos] == primera_carga


def test_cp01_alta_factura_pen(cliente, payload):
    creada = alta(cliente, payload, obl_doc_ser="F001")
    assert (creada["moneda"], creada["obl_doc_ser"], creada["obl_est"]) == ("PEN", "F001", "REGISTRADA")
    assert (creada["obl_imp"], creada["saldo"], creada["total_pagado"]) == ("125.50", "125.50", "0.00")


def test_cp02_alta_recibo_usd_sin_serie(cliente, payload):
    creada = alta(cliente, payload, moneda="USD", tipo_comprobante="14", obl_doc_ser="")
    assert (creada["moneda"], creada["obl_doc_ser"], creada["saldo"]) == ("USD", "", "125.50")
    assert Obligacion.objects.get(pk=creada["obl_cod"]).obl_doc_ser == ""


@pytest.mark.parametrize("importe", ["0.00", "-50.00"])
def test_cp03_restriccion_importe_positivo(cliente, payload, importe):
    error_api(cliente.post(OBLIGACIONES, {**payload, "obl_imp": importe}, format="json"),
              400, "ERROR_VALIDACION", "obl_imp")
    creada = alta(cliente, payload)
    consulta = Obligacion.objects.filter(pk=creada["obl_cod"])
    rechazo_bd("ck_obligacion_importe_positivo", consulta.update, obl_imp=Decimal(importe))
    assert consulta.get().obl_imp == Decimal("125.50")


@pytest.mark.parametrize("importe", ["1.234", "1000000000000.00", "NaN", "Infinity"])
def test_cp03_servicio_rechaza_importe_incompatible_con_la_precision(datos_obligacion, importe):
    with pytest.raises(ValidationError) as error:
        registrar_obligacion(datos={**datos_obligacion, "obl_imp": Decimal(importe)}, actor=ACTOR)
    assert "obl_imp" in error.value.detail
    assert not Obligacion.objects.filter(obl_sol_cod=datos_obligacion["obl_sol_cod"]).exists()


def test_cp04_restriccion_de_fechas(cliente, payload):
    anterior = date.fromisoformat(payload["obl_fec_emi"]) - timedelta(days=1)
    error_api(cliente.post(OBLIGACIONES, {**payload, "obl_fec_ven": anterior.isoformat()}, format="json"),
              400, "ERROR_VALIDACION", "obl_fec_ven")
    creada = alta(cliente, payload)
    consulta = Obligacion.objects.filter(pk=creada["obl_cod"])
    rechazo_bd("ck_obligacion_vencimiento_valido", consulta.update, obl_fec_ven=anterior)


def test_cp05_referenciales_inactivos_y_serie_obligatoria(cliente, payload):
    for campo, modelo, estado in (
        ("proveedor", Proveedor, "prv_est_reg"),
        ("tipo_comprobante", TipoComprobante, "doc_tip_est_reg"),
        ("moneda", Moneda, "mon_est_reg"),
    ):
        consulta = modelo.objects.filter(pk=payload[campo])
        consulta.update(**{estado: "I"})
        error_api(cliente.post(OBLIGACIONES, payload, format="json"), 400, "ERROR_VALIDACION", campo)
        consulta.update(**{estado: "A"})
    error_api(cliente.post(OBLIGACIONES, {**payload, "obl_doc_ser": " "}, format="json"),
              400, "ERROR_VALIDACION", "obl_doc_ser")
    assert not Obligacion.objects.exists()


def test_cp06_duplicidad_documental_api_y_bd(cliente, payload):
    creada = alta(cliente, payload, obl_doc_ser="F001")
    error_api(cliente.post(OBLIGACIONES, {**payload, "obl_sol_cod": "otro-token"}, format="json"),
              409, "COMPROBANTE_DUPLICADO")
    original = Obligacion.objects.get(pk=creada["obl_cod"])
    original.obl_cod = "OBL-QA-DUPLICADA"
    original.obl_sol_cod = "otro-token"
    rechazo_bd("uq_obligacion_comprobante_vigente", original.save, force_insert=True)
    assert Obligacion.objects.count() == 1


def test_cp07_reingreso_con_historial(cliente, payload):
    primera = alta(cliente, payload)
    respuesta = anular(cliente, primera["obl_cod"], motivo=MOTIVO, actor=ACTOR)
    assert respuesta.status_code == 200, respuesta.data
    segunda = alta(cliente, payload, obl_sol_cod="correccion-qa")
    assert (segunda["obl_doc_ser"], segunda["obl_doc_num"]) == (primera["obl_doc_ser"], primera["obl_doc_num"])
    assert segunda["obl_cod"] != primera["obl_cod"]
    assert cliente.get(detalle(primera["obl_cod"])).data == respuesta.data
    assert Obligacion.objects.count() == 2


def test_cp08_reenvio_identico(cliente, payload):
    creada = alta(cliente, payload)
    reenvio = cliente.post(OBLIGACIONES, payload, format="json")
    assert reenvio.status_code == 200, reenvio.data
    assert reenvio.data == creada
    assert Obligacion.objects.count() == 1


def test_cp09_reenvio_con_datos_distintos(cliente, payload):
    creada = alta(cliente, payload)
    otro = Proveedor.objects.create(
        prv_cod="PRV-QA", prv_doc_tip="1", prv_doc_num="01234567", prv_nom="Proveedor QA", prv_est_reg="A",
    )
    for cambios in ({"obl_imp": "125.51"}, {"proveedor": otro.pk}, {"obl_doc_num": "000-002"}):
        error_api(cliente.post(OBLIGACIONES, {**payload, **cambios}, format="json"),
                  409, "CONFLICTO_IDEMPOTENCIA")
    assert Obligacion.objects.count() == 1
    assert cliente.get(detalle(creada["obl_cod"])).data == creada


