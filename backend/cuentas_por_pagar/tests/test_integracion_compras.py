import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, replace
from decimal import Decimal
from io import BytesIO
from threading import Barrier
from urllib.error import HTTPError, URLError

import pytest
from django.db import connection, connections, transaction
from django.db.models import Sum
from rest_framework.test import APIClient

from cuentas_por_pagar.exceptions import ConflictoNegocio, ErrorIntegracionExterna
from cuentas_por_pagar.integraciones import servicios_integracion
from cuentas_por_pagar.integraciones.adaptadores.compras_http import ComprasHttpAdapter
from cuentas_por_pagar.integraciones.adaptadores.compras_simulado import ComprasSimuladoAdapter
from cuentas_por_pagar.integraciones.configuracion import obtener_puerto_compras
from cuentas_por_pagar.integraciones.contratos import (
    ProyeccionActivoFijoDTO,
    ProyeccionContableDTO,
)
from cuentas_por_pagar.integraciones.traductores import (
    proyectar_para_control_activos,
    proyectar_para_motor_contable,
    traducir_evento_compra,
)
from cuentas_por_pagar.models import Obligacion, Proveedor, RefCompra, RegistroEventoIntegracion

OBLIGACIONES = "/api/obligaciones/"
EVENTOS = "/api/integracion/compras/eventos/"
OC_REUNION = "OC-2026-1000"
EMPRESA = "FSI-CXP-PRUEBAS"


@pytest.fixture(autouse=True)
def configuracion_compras(settings):
    settings.INTEGRACION_COMPRAS_MODO = "SIMULADO"
    settings.ERP_CODIGO_EMPRESA = EMPRESA


@pytest.fixture
def factura(datos_obligacion):
    proveedor = datos_obligacion["proveedor"]
    proveedor.prv_doc_num = "20900123451"
    proveedor.save(update_fields=["prv_doc_num"])
    return {
        **datos_obligacion,
        "proveedor": proveedor.pk,
        "tipo_comprobante": datos_obligacion["tipo_comprobante"].pk,
        "moneda": "PEN",
        "obl_fec_emi": datos_obligacion["obl_fec_emi"].isoformat(),
        "obl_fec_ven": datos_obligacion["obl_fec_ven"].isoformat(),
        "obl_imp": "500.00",
        "referencia_compra_oc": OC_REUNION,
    }


@pytest.fixture
def evento():
    return {
        "evento_id": "evento-registrada-1",
        "tipo_evento": "compra.registrada",
        "empresa": EMPRESA,
        "usuario": "comprador.pruebas",
        "oc_cod": "OC-EVENTOS-1",
        "proveedor_doc_tip": "6",
        "proveedor_doc_num": "20900123451",
        "moneda": "PEN",
        "importe_autorizado": "500.25",
    }


def enviar_factura(cliente, factura, numero, **cambios):
    return cliente.post(OBLIGACIONES, {
        **factura, "obl_sol_cod": f"token-{numero}", "obl_doc_num": numero, **cambios,
    }, format="json")


def acumulado_oc(oc_cod):
    return RefCompra.objects.filter(
        ref_tip="OC", ref_ext=oc_cod, obligacion__obl_est="REGISTRADA",
    ).aggregate(total=Sum("obligacion__obl_imp", default=Decimal("0.00")))["total"]


@pytest.mark.django_db
def test_dos_facturas_de_500_agotan_oc_y_anulacion_libera_saldo(factura):
    cliente = APIClient()
    primera = enviar_factura(cliente, factura, "01")
    assert primera.status_code == 201, primera.data
    duplicada = enviar_factura(cliente, factura, "01", obl_sol_cod="token-duplicado")
    assert (duplicada.status_code, duplicada.data["codigo"]) == (409, "COMPROBANTE_DUPLICADO")
    segunda = enviar_factura(cliente, factura, "02")
    assert segunda.status_code == 201, segunda.data
    assert acumulado_oc(OC_REUNION) == Decimal("1000.00")
    tercera = enviar_factura(cliente, factura, "03", obl_imp="0.01")
    assert (tercera.status_code, tercera.data["codigo"]) == (409, "SALDO_OC_EXCEDIDO")
    assert tercera.data["errores"]["saldo_disponible"] == "0.00"

    anulada = cliente.post(
        f"{OBLIGACIONES}{primera.data['obl_cod']}/anular/",
        {"motivo": "Anulación por corrección documental."}, format="json",
    )
    assert anulada.status_code == 200, anulada.data
    assert anulada.data["obl_est"] == "ANULADA"
    assert acumulado_oc(OC_REUNION) == Decimal("500.00")
    reemplazo = enviar_factura(cliente, factura, "03")
    assert reemplazo.status_code == 201, reemplazo.data
    assert acumulado_oc(OC_REUNION) == Decimal("1000.00")


@pytest.mark.django_db
def test_oc_anulada_y_diferencias_de_proveedor_o_moneda(factura):
    cliente = APIClient()
    otro = Proveedor.objects.create(
        prv_cod="PRV-0002", prv_doc_tip="6", prv_doc_num="20900567895",
        prv_nom="Proveedor de prueba", prv_est_reg="A",
    )
    for cambios, codigo in (
        ({"referencia_compra_oc": "OC-2026-0999"}, "ORDEN_COMPRA_ANULADA"),
        ({"moneda": "USD"}, "MONEDA_OC_NO_COINCIDE"),
        ({"proveedor": otro.pk}, "PROVEEDOR_OC_NO_COINCIDE"),
    ):
        respuesta = enviar_factura(cliente, factura, "01", **cambios)
        assert (respuesta.status_code, respuesta.data["codigo"]) == (409, codigo)
    assert Obligacion.objects.count() == 0


@pytest.mark.django_db
def test_edicion_valida_todas_las_oc_y_excluye_la_propia_obligacion(factura):
    cliente = APIClient()
    primera = enviar_factura(cliente, factura, "01", obl_imp="1000.00")
    assert primera.status_code == 201, primera.data
    detalle = f"{OBLIGACIONES}{primera.data['obl_cod']}/"
    assert cliente.patch(detalle, {"obl_con": "Edición documental"}, format="json").status_code == 200

    libre = enviar_factura(cliente, factura, "02", referencia_compra_oc="OC-XYZ")
    assert libre.status_code == 201, libre.data
    respuesta = cliente.patch(
        detalle, {"referencias_compra": [
            {"ref_tip": "OC", "ref_ext": OC_REUNION},
            {"ref_tip": "OC", "ref_ext": "OC-2026-0999"},
        ]}, format="json",
    )
    assert (respuesta.status_code, respuesta.data["codigo"]) == (409, "ORDEN_COMPRA_ANULADA")
    assert cliente.get(detalle).data["referencias_compra"] == [{"ref_tip": "OC", "ref_ext": OC_REUNION}]

    detalle_libre = f"{OBLIGACIONES}{libre.data['obl_cod']}/"
    respuesta = cliente.patch(detalle_libre, {"referencia_compra_oc": OC_REUNION}, format="json")
    assert (respuesta.status_code, respuesta.data["codigo"]) == (409, "SALDO_OC_EXCEDIDO")
    assert cliente.get(detalle_libre).data["referencia_compra_oc"] == "OC-XYZ"


@pytest.mark.django_db(transaction=True)
def test_dos_facturas_concurrentes_de_600_solo_registran_una(factura):
    assert connection.vendor == "postgresql"
    inicio = Barrier(2)

    def facturar(numero):
        try:
            inicio.wait(timeout=10)
            respuesta = enviar_factura(APIClient(), factura, numero, obl_imp="600.00")
            return respuesta.status_code, respuesta.data
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as ejecutor:
        tareas = [ejecutor.submit(facturar, numero) for numero in ("01", "02")]
        resultados = sorted((tarea.result(timeout=20) for tarea in tareas), key=lambda item: item[0])
    (estado_creada, _), (estado_rechazada, rechazada) = resultados
    assert (estado_creada, estado_rechazada) == (201, 409)
    assert rechazada["codigo"] == "SALDO_OC_EXCEDIDO"
    assert rechazada["errores"]["saldo_disponible"] == "400.00"
    assert Obligacion.objects.count() == 1
    assert acumulado_oc(OC_REUNION) == Decimal("600.00")


@pytest.mark.django_db(transaction=True)
def test_bloqueo_por_orden_permanece_hasta_el_fin_de_la_transaccion(datos_obligacion):
    assert connection.vendor == "postgresql"

    def probar_bloqueo(oc_cod):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_try_advisory_xact_lock(hashtext(%s))", [f"cxp:oc:{oc_cod}"])
                return cursor.fetchone()[0]
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=1) as ejecutor:
        with transaction.atomic():
            servicios_integracion.validar_facturacion_contra_oc(
                oc_cod="OC-XYZ", proveedor=datos_obligacion["proveedor"],
                moneda=datos_obligacion["moneda"], importe_nuevo=Decimal("1.00"),
            )
            assert ejecutor.submit(probar_bloqueo, "OC-XYZ").result(timeout=10) is False
            assert ejecutor.submit(probar_bloqueo, "OC-OTRA").result(timeout=10) is True
        assert ejecutor.submit(probar_bloqueo, "OC-XYZ").result(timeout=10) is True


@pytest.mark.django_db
def test_registro_anulacion_y_reintentos_de_eventos_http(factura, evento, settings):
    settings.INTEGRACION_COMPRAS_MODO = "HTTP"
    cliente = APIClient()
    oc_cod = evento["oc_cod"]
    # La primera obligación usa la OC como referencia libre antes de sincronizarla.
    primera = enviar_factura(cliente, factura, "01", referencia_compra_oc=oc_cod)
    assert primera.status_code == 201, primera.data

    registro = cliente.post(EVENTOS, evento, format="json")
    assert registro.status_code == 201, registro.data
    assert registro.data == {"evento_id": evento["evento_id"], "procesado_previamente": False}
    reintento = cliente.post(EVENTOS, evento, format="json")
    assert reintento.status_code == 200, reintento.data
    assert reintento.data == {"evento_id": evento["evento_id"], "procesado_previamente": True}
    assert RegistroEventoIntegracion.objects.get().importe_autorizado == Decimal("500.25")

    excedida = enviar_factura(cliente, factura, "02", referencia_compra_oc=oc_cod, obl_imp="0.26")
    assert (excedida.status_code, excedida.data["codigo"]) == (409, "SALDO_OC_EXCEDIDO")
    assert excedida.data["errores"]["saldo_disponible"] == "0.25"
    admitida = enviar_factura(cliente, factura, "02", referencia_compra_oc=oc_cod, obl_imp="0.25")
    assert admitida.status_code == 201, admitida.data

    anulacion = {
        campo: evento[campo] for campo in ("empresa", "usuario", "oc_cod")
    } | {"tipo_evento": "compra.anulada", "evento_id": "evento-anulada-1"}
    respuesta = cliente.post(EVENTOS, anulacion, format="json")
    assert respuesta.status_code == 201, respuesta.data
    reintento = cliente.post(EVENTOS, anulacion, format="json")
    assert reintento.status_code == 200, reintento.data
    assert reintento.data["procesado_previamente"] is True
    assert RegistroEventoIntegracion.objects.count() == 2

    tardio = cliente.post(EVENTOS, {**evento, "evento_id": "evento-registro-tardio"}, format="json")
    assert tardio.status_code == 201, tardio.data
    rechazada = enviar_factura(cliente, factura, "03", referencia_compra_oc=oc_cod)
    assert (rechazada.status_code, rechazada.data["codigo"]) == (409, "ORDEN_COMPRA_ANULADA")
    assert acumulado_oc(oc_cod) == Decimal("500.25")


@pytest.mark.parametrize(("campo", "valor"), [
    ("importe_autorizado", 500.25),
    ("importe_autorizado", "1e3"),
    ("importe_autorizado", "1.234"),
    ("importe_autorizado", "1000000000000.00"),
    ("importe_autorizado", None),
    ("empresa", "OTRA-EMPRESA"),
    ("tipo_evento", "compra.modificada"),
    ("proveedor_doc_num", None),
])
def test_evento_invalido_devuelve_400(evento, campo, valor):
    respuesta = APIClient().post(EVENTOS, {**evento, campo: valor}, format="json")
    assert respuesta.status_code == 400, respuesta.data
    assert campo in respuesta.data["errores"]


def test_simulado_acepta_ordenes_y_confirma_eventos_idempotentemente(evento):
    puerto = obtener_puerto_compras()
    assert isinstance(puerto, ComprasSimuladoAdapter)
    orden = puerto.consultar_orden(OC_REUNION)
    assert (orden.estado_orden, orden.condicion_pago_dias, orden.importe_autorizado) == (
        "APROBADA", 30, Decimal("1000.00"),
    )
    usd = puerto.consultar_orden("OC-2026-2000")
    assert (usd.moneda, usd.proveedor_doc_num, usd.importe_autorizado, usd.condicion_pago_dias) == (
        "USD", "20900567895", Decimal("2500.00"), 15,
    )
    assert puerto.consultar_orden("OC-PRUEBA") is None
    orden_nueva = replace(orden, oc_cod="OC-PRUEBA", importe_autorizado=Decimal("0.01"))
    puerto.registrar_orden(orden_nueva)
    assert puerto.consultar_orden("OC-PRUEBA") == orden_nueva
    traducido = traducir_evento_compra(evento)
    puerto.encolar_evento(traducido)
    puerto.encolar_evento(traducido)
    assert puerto.obtener_eventos_pendientes() == [traducido]
    puerto.confirmar_evento(traducido.evento_id)
    puerto.confirmar_evento(traducido.evento_id)
    puerto.encolar_evento(traducido)
    assert puerto.obtener_eventos_pendientes() == []


@pytest.mark.django_db
def test_validacion_admite_puerto_inyectado(datos_obligacion):
    puerto = ComprasSimuladoAdapter()
    puerto.registrar_orden(replace(
        puerto.consultar_orden(OC_REUNION), oc_cod="OC-PRUEBA",
        proveedor_doc_num=datos_obligacion["proveedor"].prv_doc_num,
    ))
    with pytest.raises(ConflictoNegocio) as captura:
        servicios_integracion.validar_facturacion_contra_oc(
            oc_cod="OC-PRUEBA", proveedor=datos_obligacion["proveedor"],
            moneda=datos_obligacion["moneda"], importe_nuevo=Decimal("1000.01"),
            puerto_compras=puerto,
        )
    assert captura.value.codigo == "SALDO_OC_EXCEDIDO"


def test_http_pull_ack_cabeceras_y_timeout(evento, settings, monkeypatch):
    settings.INTEGRACION_COMPRAS_MODO = "HTTP"
    settings.COMPRAS_BASE_URL = "http://127.0.0.1:9999/"
    settings.COMPRAS_TIMEOUT_SEG = 1.5
    solicitudes = []
    evento["evento_id"] = "id/1"

    def abrir(solicitud, *, timeout):
        solicitudes.append((solicitud, timeout))
        if solicitud.method == "GET":
            return BytesIO(json.dumps([evento]).encode())
        return BytesIO()

    monkeypatch.setattr("urllib.request.urlopen", abrir)
    puerto = obtener_puerto_compras()
    assert isinstance(puerto, ComprasHttpAdapter)
    pendientes = puerto.obtener_eventos_pendientes()
    assert len(pendientes) == 1
    assert pendientes[0].importe_autorizado == Decimal("500.25")
    assert pendientes[0].payload_crudo == evento
    puerto.confirmar_evento(pendientes[0].evento_id)
    assert [(req.method, req.full_url) for req, _ in solicitudes] == [
        ("GET", "http://127.0.0.1:9999/api/v1/integracion/eventos?destino=cuentas-por-pagar&estado=P"),
        ("POST", "http://127.0.0.1:9999/api/v1/integracion/eventos/id%2F1/ack"),
    ]
    for solicitud, timeout in solicitudes:
        assert timeout == 1.5
        assert solicitud.get_header("X-empresa") == EMPRESA
        assert solicitud.get_header("X-usuario") == "integracion.cxp"


@pytest.mark.parametrize("fallo", [
    TimeoutError(), URLError("sin conexión"), HTTPError("http://localhost", 503, "error", None, None),
    b"{", b"{}", b"[{}]", b"[NaN]",
])
def test_http_traduce_fallas_a_502(fallo, monkeypatch):
    def abrir(*args, **kwargs):
        if isinstance(fallo, Exception):
            raise fallo
        return BytesIO(fallo)

    monkeypatch.setattr("urllib.request.urlopen", abrir)
    puerto = ComprasHttpAdapter(base_url="http://127.0.0.1:9999", timeout=1, empresa=EMPRESA)
    with pytest.raises(ErrorIntegracionExterna) as capturada:
        puerto.obtener_eventos_pendientes()
    assert (capturada.value.status_code, capturada.value.codigo) == (502, "INTEGRACION_NO_DISPONIBLE")


@pytest.mark.django_db
def test_proyecciones_inmutables_de_lectura(factura):
    respuesta = enviar_factura(APIClient(), factura, "01")
    assert respuesta.status_code == 201, respuesta.data
    obligacion = Obligacion.objects.get(pk=respuesta.data["obl_cod"])
    activo = proyectar_para_control_activos(obligacion)
    contable = proyectar_para_motor_contable(obligacion)
    assert activo == ProyeccionActivoFijoDTO(
        obligacion.pk, factura["proveedor"], "PEN", Decimal("500.00"), "REGISTRADA",
        (("OC", OC_REUNION),),
    )
    assert contable == ProyeccionContableDTO(
        obligacion.pk, factura["proveedor"], factura["tipo_comprobante"], "F001", "01",
        obligacion.obl_fec_emi, obligacion.obl_fec_ven, "PEN", Decimal("500.00"),
        factura["obl_con"], "REGISTRADA",
    )
    for proyeccion in (activo, contable):
        with pytest.raises(FrozenInstanceError):
            proyeccion.importe = Decimal("0.00")
