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


@pytest.mark.django_db(transaction=True)
def test_cp10_busqueda_combinada_y_estados_independientes(cliente, semillas, crear_pago):
    obligacion = Obligacion.objects.get(pk="OBL-2026-0001")
    crear_pago(obligacion, Decimal("10.25"))
    crear_pago(obligacion, Decimal("20.00"), codigo="PAG-02", revertido=True)
    RefCompra.objects.create(obligacion=obligacion, ref_tip="RECEPCION", ref_ext="OC-2026-0142-R")
    combinados = {
        "estado": "REGISTRADA", "moneda": "PEN", "tipo_comprobante": "01", "estado_pago": "PARCIAL",
        "vencimiento": "VIGENTE", "fecha_emision_desde": "2026-11-15", "fecha_emision_hasta": "2026-11-15",
        "fecha_vencimiento_desde": "2026-12-20", "fecha_vencimiento_hasta": "2026-12-20",
    }
    escenarios = [
        ({**combinados, "q": q}, ["OBL-2026-0001"])
        for q in ("F001-00001248", " f001-00001248 ", "Distribuidora del Sur", "20900123451", "00001248", "OC-2026-0142")
    ] + [
        ({**combinados, "q": "F001-00001248", "moneda": "USD"}, []),
        ({"q": "00099120"}, ["OBL-2026-0005"]),
        ({"estado": "REGISTRADA", "vencimiento": "VENCIDA", "estado_pago": "PENDIENTE"}, ["OBL-2026-0003"]),
        ({"estado": "ANULADA", "vencimiento": "NO_APLICA", "estado_pago": "NO_APLICA"}, ["OBL-2026-0006"]),
        ({"estado": "ANULADA", "vencimiento": "VENCIDA"}, []),
    ]
    for filtros, esperados in escenarios:
        respuesta = cliente.get(OBLIGACIONES, filtros)
        assert respuesta.status_code == 200, respuesta.data
        assert respuesta.data["count"] == len(esperados), filtros
        assert [fila["obl_cod"] for fila in respuesta.data["results"]] == esperados, filtros
        if esperados == [obligacion.pk]:
            fila = respuesta.data["results"][0]
            assert (fila["condicion_vencimiento"], fila["estado_pago"], fila["total_pagado"], fila["saldo"]) == (
                "VIGENTE", "PARCIAL", "10.25", "12439.75",
            )
    error_api(cliente.get(OBLIGACIONES, {"fecha_emision_desde": "2026-12-05", "fecha_emision_hasta": "2026-12-04"}),
              400, "ERROR_VALIDACION", "fecha_emision_hasta")


@pytest.mark.django_db(transaction=True)
def test_cp11_detalle_vigente_y_anulado(cliente, semillas):
    vigente = cliente.get(detalle("OBL-2026-0001"))
    assert vigente.status_code == 200, vigente.data
    assert (vigente.data["obl_imp"], vigente.data["total_pagado"], vigente.data["saldo"]) == ("12450.00", "0.00", "12450.00")
    assert vigente.data["referencias_compra"] == [{"ref_tip": "OC", "ref_ext": "OC-2026-0142"}]
    anulada = cliente.get(detalle("OBL-2026-0006"))
    assert anulada.status_code == 200, anulada.data
    assert (anulada.data["obl_imp"], anulada.data["saldo"], anulada.data["obl_anu_act"]) == ("6400.00", "0.00", "supervisor.cxp")
    assert anulada.data["obl_anu_mot"].startswith("Comprobante ingresado")
    assert anulada.data["obl_anu_ins"].startswith("2026-11-06T16:00:00")


def test_cp12_edicion_controlada(cliente, payload):
    creada = alta(cliente, payload, referencia_compra_oc="OC-QA-ANTERIOR")
    vencimiento = date.fromisoformat(payload["obl_fec_ven"]) + timedelta(days=5)
    cambios = {"obl_fec_ven": vencimiento.isoformat(), "obl_con": "Concepto corregido", "referencia_compra_oc": "OC-QA-NUEVA"}
    respuesta = cliente.patch(detalle(creada["obl_cod"]), cambios, format="json")
    assert respuesta.status_code == 200, respuesta.data
    assert respuesta.data == cliente.get(detalle(creada["obl_cod"])).data
    for campo in ("proveedor", "moneda", "obl_imp", "obl_doc_ser", "obl_doc_num", "obl_sol_cod"):
        assert respuesta.data[campo] == creada[campo]
    for campo, valor in cambios.items():
        assert respuesta.data[campo] == valor
    assert respuesta.data["referencias_compra"] == [{"ref_tip": "OC", "ref_ext": "OC-QA-NUEVA"}]


def test_cp13_inmutabilidad_economica_y_anulada(cliente, payload):
    creada = alta(cliente, payload)
    otro = Proveedor.objects.create(
        prv_cod="PRV-QA", prv_doc_tip="1", prv_doc_num="01234567", prv_nom="Proveedor QA", prv_est_reg="A",
    )
    ruta = detalle(creada["obl_cod"])
    for campo, valor in (("proveedor", otro.pk), ("moneda", "USD"), ("obl_imp", "99.99")):
        rechazada = cliente.patch(ruta, {campo: valor}, format="json")
        error_api(rechazada, 400, "ERROR_VALIDACION", campo)
        assert "RE_OblInmut" in rechazada.data["errores"][campo][0]
    assert cliente.get(ruta).data == creada
    anulada = anular(cliente, creada["obl_cod"], motivo=MOTIVO)
    assert anulada.status_code == 200, anulada.data
    error_api(cliente.patch(ruta, {"obl_con": "Cambio posterior"}, format="json"), 409, "ESTADO_INVALIDO")
    assert cliente.get(ruta).data == anulada.data


def test_cp14_anulacion_logica_y_coherencia_en_bd(cliente, payload):
    creada = alta(cliente, payload)
    codigo = creada["obl_cod"]
    ruta = detalle(codigo)
    consulta = Obligacion.objects.filter(pk=codigo)
    with connection.cursor() as cursor:
        restricciones = connection.introspection.get_constraints(cursor, Obligacion._meta.db_table)
    assert restricciones["ck_obligacion_estado_valido"]["check"]
    rechazo_bd("ck_obligacion_anulacion_coherente", consulta.update, obl_est="PAGADA")
    rechazo_bd("ck_obligacion_anulacion_coherente", consulta.update, obl_est="ANULADA")
    rechazo_bd("ck_obligacion_anulacion_coherente", consulta.update, obl_anu_mot=MOTIVO)
    error_api(cliente.delete(ruta), 405, "METODO_NO_PERMITIDO")
    assert cliente.get(ruta).data == creada
    respuesta = anular(cliente, codigo, motivo=MOTIVO, actor=ACTOR)
    assert respuesta.status_code == 200, respuesta.data
    assert (respuesta.data["obl_est"], respuesta.data["saldo"], respuesta.data["obl_anu_mot"]) == ("ANULADA", "0.00", MOTIVO)
    assert respuesta.data["obl_anu_act"] == ACTOR
    assert consulta.get().obl_anu_ins <= timezone.now()
    assert cliente.get(ruta).data == respuesta.data


def test_cp15_rechazos_de_anulacion(cliente, payload, crear_pago):
    creada = alta(cliente, payload)
    codigo = creada["obl_cod"]
    for datos in ({}, {"motivo": "   "}, {"motivo": "breve"}):
        error_api(anular(cliente, codigo, **datos), 400, "ERROR_VALIDACION", "motivo")
    assert anular(cliente, codigo, motivo=MOTIVO).status_code == 200
    error_api(anular(cliente, codigo, motivo=MOTIVO), 409, "ESTADO_INVALIDO")
    pagada = alta(cliente, payload, obl_sol_cod="cp15-con-pago", obl_doc_num="000-002")
    crear_pago(Obligacion.objects.get(pk=pagada["obl_cod"]), Decimal("1.50"))
    error_api(anular(cliente, pagada["obl_cod"], motivo=MOTIVO), 409, "ESTADO_INVALIDO")
    error_api(cliente.patch(detalle(pagada["obl_cod"]), {"obl_doc_num": "3"}, format="json"), 409, "ESTADO_INVALIDO")
    datos = cliente.get(detalle(pagada["obl_cod"])).data
    assert (datos["obl_est"], datos["saldo"], datos["obl_anu_ins"]) == ("REGISTRADA", "124.00", None)


def test_cp16_gestion_proveedores_e_historial(cliente, payload, proveedor):
    obligacion = alta(cliente, payload)
    for tipo, numero, invalido, alterno in (("6", "20900123451", "1234", "20900234562"), ("1", "01234567", "0123456X", "01234568")):
        datos = {"prv_doc_tip": tipo, "prv_doc_num": numero, "prv_nom": "Proveedor QA", "prv_est_reg": "A"}
        error_api(cliente.post(PROVEEDORES, {**datos, "prv_doc_num": invalido}, format="json"),
                  400, "ERROR_VALIDACION", "prv_doc_num")
        primera = cliente.post(PROVEEDORES, datos, format="json")
        assert primera.status_code == 201, primera.data
        assert primera.data["prv_doc_num"] == numero
        error_api(cliente.post(PROVEEDORES, datos, format="json"), 409, "PROVEEDOR_DUPLICADO")
        segunda = cliente.post(PROVEEDORES, {**datos, "prv_doc_num": alterno}, format="json")
        assert segunda.status_code == 201, segunda.data
        ruta = f"{PROVEEDORES}{segunda.data['prv_cod']}/"
        error_api(cliente.patch(ruta, {"prv_doc_num": invalido}, format="json"), 400, "ERROR_VALIDACION", "prv_doc_num")
        error_api(cliente.patch(ruta, {"prv_doc_num": numero}, format="json"), 409, "PROVEEDOR_DUPLICADO")
        rechazo_bd("uq_proveedor_identidad", Proveedor.objects.create, **datos, prv_cod="PRV-QA-DUPLICADO")

    inactivo = cliente.patch(f"{PROVEEDORES}{proveedor.pk}/", {"prv_est_reg": "I"}, format="json")
    assert inactivo.status_code == 200, inactivo.data
    assert cliente.get(PROVEEDORES, {"estado": "A", "q": proveedor.prv_doc_num}).data == []
    assert cliente.get(PROVEEDORES, {"estado": "I", "q": proveedor.prv_doc_num}).data == [inactivo.data]
    historica = cliente.get(detalle(obligacion["obl_cod"]))
    assert historica.status_code == 200, historica.data
    assert historica.data == {**obligacion, "proveedor_detalle": inactivo.data}


def test_cp17_contrato_http_del_flujo_frontend(live_server, payload):
    def http(ruta, metodo="GET", datos=None):
        solicitud = Request(
            live_server.url + ruta, method=metodo,
            data=None if datos is None else json.dumps(datos).encode("utf-8"),
            headers={"Accept": "application/json", "Content-Type": "application/json"},
        )
        with urlopen(solicitud, timeout=10) as respuesta:
            return respuesta.status, json.load(respuesta)

    assert http(OBLIGACIONES)[1]["results"] == []
    assert any(tipo["doc_tip_cod"] == "01" for tipo in http("/api/catalogos/tipos-comprobante/")[1])
    assert any(moneda["mon_cod"] == "PEN" for moneda in http("/api/catalogos/monedas/")[1])
    assert [proveedor["prv_cod"] for proveedor in http(PROVEEDORES + "?estado=A")[1]] == [payload["proveedor"]]
    estado, creada = http(OBLIGACIONES, "POST", payload)
    assert estado == 201
    ruta = detalle(creada["obl_cod"])
    assert http(ruta) == (200, creada)
    estado, editada = http(ruta, "PATCH", {"obl_con": "Cambio desde el flujo CP-17"})
    assert (estado, editada["obl_con"]) == (200, "Cambio desde el flujo CP-17")
    estado, anulada = http(f"{ruta}anular/", "POST", {"motivo": MOTIVO})
    assert (estado, anulada["obl_est"], anulada["saldo"]) == (200, "ANULADA", "0.00")
    assert http(OBLIGACIONES + "?estado=ANULADA")[1]["results"] == [anulada]


@pytest.fixture
def factura_oc(payload, proveedor):
    proveedor.prv_doc_num = "20900123451"
    proveedor.save(update_fields=["prv_doc_num"])
    return {**payload, "referencia_compra_oc": OC, "obl_imp": "500.00"}


def acumulado_oc():
    return RefCompra.objects.filter(ref_tip="OC", ref_ext=OC, obligacion__obl_est="REGISTRADA").aggregate(
        total=Sum("obligacion__obl_imp", default=Decimal("0.00")),
    )["total"]


def test_cp18_facturacion_parcial_oc_de_mil(cliente, factura_oc):
    orden = obtener_puerto_compras().consultar_orden(OC)
    assert (orden.moneda, orden.importe_autorizado) == ("PEN", Decimal("1000.00"))
    for numero in ("01", "02"):
        creada = alta(cliente, factura_oc, obl_sol_cod=f"cp18-{numero}", obl_doc_num=numero)
        assert (creada["referencia_compra_oc"], creada["obl_imp"]) == (OC, "500.00")
    assert acumulado_oc() == Decimal("1000.00")
    exceso = cliente.post(OBLIGACIONES, {
        **factura_oc, "obl_sol_cod": "cp18-03", "obl_doc_num": "03", "obl_imp": "100.00",
    }, format="json")
    error_api(exceso, 409, "SALDO_OC_EXCEDIDO", "saldo_disponible")
    assert exceso.data["errores"]["saldo_disponible"] == "0.00"
    assert Obligacion.objects.count() == 2


@pytest.mark.django_db(transaction=True)
def test_cp19_facturacion_concurrente_postgresql(factura_oc):
    assert connection.vendor == "postgresql"
    inicio = Barrier(2)

    def facturar(numero):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_backend_pid()")
                pid, = cursor.fetchone()
            inicio.wait(timeout=10)
            respuesta = APIClient().post(OBLIGACIONES, {
                **factura_oc, "obl_sol_cod": f"cp19-{numero}", "obl_doc_num": numero, "obl_imp": "600.00",
            }, format="json")
            return pid, respuesta
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as ejecutor:
        tareas = [ejecutor.submit(facturar, numero) for numero in ("01", "02")]
        resultados = [tarea.result(timeout=20) for tarea in tareas]
    assert len({pid for pid, _ in resultados}) == 2
    creada, rechazada = sorted((respuesta for _, respuesta in resultados), key=lambda respuesta: respuesta.status_code)
    assert creada.status_code == 201, creada.data
    error_api(rechazada, 409, "SALDO_OC_EXCEDIDO", "saldo_disponible")
    assert rechazada.data["errores"]["saldo_disponible"] == "400.00"
    assert (Obligacion.objects.count(), acumulado_oc()) == (1, Decimal("600.00"))


def test_cp20_eventos_idempotentes_y_fallo_de_transporte(cliente, factura_oc, monkeypatch):
    base = {"empresa": EMPRESA, "usuario": ACTOR, "oc_cod": "OC-QA-EVENTOS"}
    registro = {
        **base, "evento_id": "cp20-alta", "tipo_evento": "compra.registrada", "proveedor_doc_tip": "6",
        "proveedor_doc_num": "20900123451", "moneda": "PEN", "importe_autorizado": "500.00",
    }
    anulacion = {**base, "evento_id": "cp20-anulacion", "tipo_evento": "compra.anulada"}
    for evento in (registro, anulacion):
        for estado, previo in ((201, False), (200, True)):
            respuesta = cliente.post(EVENTOS, evento, format="json")
            assert respuesta.status_code == estado, respuesta.data
            assert respuesta.data == {"evento_id": evento["evento_id"], "procesado_previamente": previo}
        if evento is registro:
            alta(cliente, factura_oc, referencia_compra_oc=base["oc_cod"])

    assert set(RegistroEventoIntegracion.objects.values_list("evento_id", "estado_orden")) == {
        ("cp20-alta", "APROBADA"), ("cp20-anulacion", "ANULADA"),
    }
    error_api(cliente.post(OBLIGACIONES, {
        **factura_oc, "referencia_compra_oc": base["oc_cod"], "obl_sol_cod": "cp20-otra", "obl_doc_num": "02",
    }, format="json"), 409, "ORDEN_COMPRA_ANULADA")

    def fallar_transporte(*args, **kwargs):
        raise URLError("Sin conexión con Compras")

    monkeypatch.setattr("urllib.request.urlopen", fallar_transporte)
    puerto = ComprasHttpAdapter(base_url="http://127.0.0.1:9999", timeout=1, empresa=EMPRESA)
    with pytest.raises(ErrorIntegracionExterna) as error:
        puerto.obtener_eventos_pendientes()
    assert (error.value.status_code, error.value.codigo) == (502, "INTEGRACION_NO_DISPONIBLE")
    assert RegistroEventoIntegracion.objects.count() == 2
