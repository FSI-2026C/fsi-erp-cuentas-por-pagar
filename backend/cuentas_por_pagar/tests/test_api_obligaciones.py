from datetime import timedelta
from io import StringIO

import pytest
from django.conf import settings
from django.core.management import call_command
from django.db import connection
from rest_framework.test import APIClient

from cuentas_por_pagar.models import Banco, MedioPago, Moneda, Obligacion, Proveedor, TipoComprobante

pytestmark = pytest.mark.django_db
OBLIGACIONES = "/api/obligaciones/"
PROVEEDORES = "/api/proveedores/"


@pytest.fixture
def cliente():
    return APIClient()


@pytest.fixture
def alta(cliente, datos_obligacion):
    payload = {
        **datos_obligacion,
        "proveedor": datos_obligacion["proveedor"].pk,
        "tipo_comprobante": datos_obligacion["tipo_comprobante"].pk,
        "moneda": datos_obligacion["moneda"].pk,
        "obl_fec_emi": datos_obligacion["obl_fec_emi"].isoformat(),
        "obl_fec_ven": datos_obligacion["obl_fec_ven"].isoformat(),
        "obl_imp": str(datos_obligacion["obl_imp"]),
    }

    def enviar(*, omitir=(), cabecera=None, **cambios):
        datos = {campo: valor for campo, valor in {**payload, **cambios}.items() if campo not in omitir}
        headers = {"Idempotency-Key": cabecera} if cabecera is not None else {}
        return cliente.post(OBLIGACIONES, datos, format="json", headers=headers)

    return enviar


def comprobar_error(respuesta, estado, codigo, campo=None):
    assert respuesta.status_code == estado, getattr(respuesta, "data", respuesta.content)
    assert set(respuesta.data) == {"codigo", "mensaje", "errores"}
    assert respuesta.data["codigo"] == codigo
    assert isinstance(respuesta.data["mensaje"], str) and respuesta.data["mensaje"]
    assert isinstance(respuesta.data["errores"], dict)
    if campo:
        assert campo in respuesta.data["errores"]


@pytest.mark.parametrize(("moneda", "tipo", "serie"), [("PEN", "01", "F001"), ("USD", "14", "")])
def test_alta_y_detalle_exponen_contrato_completo(cliente, alta, moneda, tipo, serie):
    omitidos = ("obl_doc_ser",) if not serie else ()
    respuesta = alta(moneda=moneda, tipo_comprobante=tipo, omitir=omitidos, referencia_compra_oc=" OC-001 ")

    assert respuesta.status_code == 201, respuesta.data
    obligacion = respuesta.data
    assert set(obligacion) == {
        "obl_cod", "obl_sol_cod", "proveedor", "proveedor_detalle", "tipo_comprobante",
        "tipo_comprobante_detalle", "obl_doc_ser", "obl_doc_num", "obl_fec_emi", "obl_fec_ven",
        "moneda", "moneda_detalle", "obl_imp", "obl_con", "obl_est", "condicion_vencimiento",
        "estado_pago", "total_pagado", "saldo", "referencias_compra", "referencia_compra_oc",
        "obl_anu_mot", "obl_anu_ins", "obl_anu_act", "obl_reg_ins", "obl_reg_act",
    }
    assert obligacion["obl_cod"].endswith("-0001")
    assert obligacion["obl_doc_ser"] == serie
    assert obligacion["obl_doc_num"] == "000-001"
    assert obligacion["moneda"] == obligacion["moneda_detalle"]["mon_cod"] == moneda
    assert obligacion["tipo_comprobante_detalle"]["doc_req_ser"] is bool(serie)
    assert obligacion["proveedor_detalle"]["prv_cod"] == obligacion["proveedor"]
    assert obligacion["obl_est"] == "REGISTRADA"
    assert obligacion["condicion_vencimiento"] == "VIGENTE"
    assert obligacion["estado_pago"] == "PENDIENTE"
    assert obligacion["obl_imp"] == obligacion["saldo"] == "125.50"
    assert obligacion["total_pagado"] == "0.00"
    assert obligacion["referencia_compra_oc"] == "OC-001"
    assert obligacion["referencias_compra"] == [{"ref_tip": "OC", "ref_ext": "OC-001"}]
    assert obligacion["obl_anu_ins"] is None
    assert obligacion["obl_reg_act"] == "operador.cxp"
    assert cliente.get(f"{OBLIGACIONES}{obligacion['obl_cod']}/").data == obligacion


@pytest.mark.parametrize("usar_cabecera", [False, True], ids=["cuerpo", "cabecera"])
def test_alta_idempotente_y_conflicto_incluso_si_el_proveedor_pasa_a_inactivo(
    alta, proveedor, usar_cabecera,
):
    opciones = {"omitir": ("obl_sol_cod",), "cabecera": "solicitud-1"} if usar_cabecera else {}
    referencias = [
        {"ref_tip": "OC", "ref_ext": "OC-1"},
        {"ref_tip": "RECEPCION", "ref_ext": "REC-2"},
    ]
    inicial = alta(**opciones, referencias_compra=referencias)
    assert inicial.status_code == 201, inicial.data
    proveedor.prv_est_reg = "I"
    proveedor.save(update_fields=["prv_est_reg"])
    repetida = alta(**opciones, obl_imp="125.5", obl_doc_ser="F001", referencias_compra=referencias[::-1])
    assert repetida.status_code == 200, repetida.data
    assert repetida.data["obl_cod"] == inicial.data["obl_cod"]
    assert repetida.data["referencias_compra"] == referencias
    comprobar_error(alta(**opciones, obl_con="Otro concepto"), 409, "CONFLICTO_IDEMPOTENCIA")
    assert Obligacion.objects.count() == 1


def test_clave_idempotente_requerida_y_consistente_entre_cuerpo_y_cabecera(alta):
    comprobar_error(alta(omitir=("obl_sol_cod",)), 400, "ERROR_VALIDACION", "obl_sol_cod")
    comprobar_error(alta(cabecera="otra"), 400, "ERROR_VALIDACION", "obl_sol_cod")
    comprobar_error(alta(cabecera="x" * 65, omitir=("obl_sol_cod",)), 400, "ERROR_VALIDACION", "obl_sol_cod")
    assert alta(cabecera="solicitud-1").status_code == 201
    assert alta(cabecera="solicitud-1", omitir=("obl_sol_cod",)).status_code == 200


def test_duplicidad_con_serie_normalizada_y_codigo_explicito(alta):
    inicial = alta(obl_cod="OBL-EXT")
    assert inicial.status_code == 201 and inicial.data["obl_cod"] == "OBL-EXT"
    comprobar_error(alta(obl_sol_cod="otro", obl_doc_ser="F001"), 409, "COMPROBANTE_DUPLICADO")
    comprobar_error(
        alta(obl_cod="OBL-EXT", obl_sol_cod="tercero", obl_doc_num="02"),
        409, "CONFLICTO_NEGOCIO", "obl_cod",
    )
    assert Obligacion.objects.count() == 1


@pytest.mark.parametrize(
    ("cambios", "campo"),
    [
        ({"obl_imp": "0.00"}, "obl_imp"),
        ({"obl_imp": "-0.01"}, "obl_imp"),
        ({"obl_imp": "125.501"}, "obl_imp"),
        ({"obl_fec_emi": "2026-02-30"}, "obl_fec_emi"),
        ({"obl_fec_emi": "2026-01-02", "obl_fec_ven": "2026-01-01"}, "obl_fec_ven"),
        ({"obl_doc_ser": "   "}, "obl_doc_ser"),
        ({"obl_doc_num": "   "}, "obl_doc_num"),
        ({"referencias_compra": [{"ref_tip": "INVALIDA", "ref_ext": "OC-1"}]}, "referencias_compra"),
    ],
    ids=["importe-cero", "importe-negativo", "precision", "fecha-invalida", "orden-fechas",
         "serie-requerida", "numero-requerido", "tipo-referencia"],
)
def test_alta_rechaza_datos_incorrectos(alta, cambios, campo):
    comprobar_error(alta(**cambios), 400, "ERROR_VALIDACION", campo)
    assert not Obligacion.objects.exists()


@pytest.mark.parametrize(
    ("campo", "modelo", "codigo", "campo_estado"),
    [
        ("proveedor", Proveedor, "PRV-0001", "prv_est_reg"),
        ("tipo_comprobante", TipoComprobante, "01", "doc_tip_est_reg"),
        ("moneda", Moneda, "PEN", "mon_est_reg"),
    ],
)
def test_alta_rechaza_referenciales_inactivos(alta, campo, modelo, codigo, campo_estado):
    modelo.objects.filter(pk=codigo).update(**{campo_estado: "I"})
    comprobar_error(alta(), 400, "ERROR_VALIDACION", campo)


def test_alta_acota_monedas_a_pen_y_usd(alta):
    Moneda.objects.create(mon_cod="EUR", mon_des="Euro", mon_est_reg="A")
    comprobar_error(alta(moneda="EUR"), 400, "ERROR_VALIDACION", "moneda")


def test_listado_combina_filtros_y_mantiene_el_total_pagado_con_dos_referencias(
    cliente, alta, datos_obligacion, crear_pago,
):
    hoy = datos_obligacion["obl_fec_emi"]
    anterior = (hoy - timedelta(days=1)).isoformat()
    parcial = alta(referencias_compra=[
        {"ref_tip": "OC", "ref_ext": "COMPRA-77"},
        {"ref_tip": "RECEPCION", "ref_ext": "COMPRA-78"},
    ]).data
    vencida = alta(
        moneda="USD", tipo_comprobante="14", obl_doc_ser="", obl_doc_num="02",
        obl_sol_cod="otra", obl_fec_emi=anterior, obl_fec_ven=anterior,
    ).data
    pagada = alta(obl_sol_cod="pagada", obl_doc_num="03", obl_imp="12.50").data
    anulada = alta(obl_sol_cod="anulada", obl_doc_num="04").data
    crear_pago(Obligacion.objects.get(pk=parcial["obl_cod"]), "30.00")
    crear_pago(Obligacion.objects.get(pk=parcial["obl_cod"]), "50.00", codigo="PAG-02", revertido=True)
    crear_pago(Obligacion.objects.get(pk=pagada["obl_cod"]), "12.50", codigo="PAG-03")
    assert cliente.post(
        f"{OBLIGACIONES}{anulada['obl_cod']}/anular/", {"motivo": "Documento duplicado"}, format="json",
    ).status_code == 200

    respuesta = cliente.get(OBLIGACIONES, {
        "q": "compra", "estado": "REGISTRADA", "vencimiento": "VIGENTE", "estado_pago": "PARCIAL",
        "proveedor": "PRV-0001", "moneda": "PEN", "tipo_comprobante": "01",
        "fecha_emision_desde": hoy, "fecha_emision_hasta": hoy,
        "fecha_vencimiento_desde": hoy, "fecha_vencimiento_hasta": hoy, "orden": "obl_fec_ven",
    })
    assert respuesta.status_code == 200, respuesta.data
    assert respuesta.data["count"] == 1
    resultado = respuesta.data["results"][0]
    assert resultado["obl_cod"] == parcial["obl_cod"]
    assert resultado["total_pagado"] == "30.00"
    assert resultado["saldo"] == "95.50"
    for filtros, esperado in [
        ({"vencimiento": "VENCIDA", "estado_pago": "PENDIENTE"}, vencida),
        ({"estado": "ANULADA", "vencimiento": "NO_APLICA", "estado_pago": "NO_APLICA"}, anulada),
        ({"estado_pago": "PAGADA"}, pagada),
        ({"moneda": "USD"}, vencida),
        ({"tipo_comprobante": "14"}, vencida),
        ({"fecha_vencimiento_hasta": anterior}, vencida),
        ({"fecha_emision_hasta": anterior}, vencida),
    ]:
        resultados = cliente.get(OBLIGACIONES, filtros).data["results"]
        assert [item["obl_cod"] for item in resultados] == [esperado["obl_cod"]]


@pytest.mark.parametrize(
    "q", ["obl-busqueda", "f001", "000-001", "insumos", "andina", "20123456789", "oc-xyz"],
)
def test_busqueda_insensible_a_mayusculas_por_cada_campo(cliente, alta, q):
    assert alta(obl_cod="OBL-BUSQUEDA", referencia_compra_oc="OC-XYZ").status_code == 201
    respuesta = cliente.get(OBLIGACIONES, {"q": q})
    assert respuesta.data["count"] == 1
    assert respuesta.data["results"][0]["obl_cod"] == "OBL-BUSQUEDA"


def test_orden_seguro_paginacion_de_ocho_y_filtros_invalidos(cliente, alta):
    for numero in range(1, 12):
        respuesta = alta(obl_sol_cod=f"sol-{numero}", obl_doc_num=f"{numero:03d}", obl_imp=str(numero))
        assert respuesta.status_code == 201, respuesta.data
    por_defecto = cliente.get(OBLIGACIONES).data
    assert por_defecto["count"] == 11 and len(por_defecto["results"]) == 10
    assert por_defecto["results"][0]["obl_imp"] == "11.00"
    primera = cliente.get(OBLIGACIONES, {"page_size": 8, "orden": "obl_imp"}).data
    segunda = cliente.get(OBLIGACIONES, {"page_size": 8, "orden": "obl_imp", "page": 2}).data
    assert primera["count"] == segunda["count"] == 11
    assert [item["obl_imp"] for item in primera["results"]] == [f"{i}.00" for i in range(1, 9)]
    assert [item["obl_imp"] for item in segunda["results"]] == [f"{i}.00" for i in range(9, 12)]
    assert "page=2" in primera["next"] and primera["previous"] is None
    assert segunda["next"] is None and "page_size=8" in segunda["previous"]
    comprobar_error(cliente.get(OBLIGACIONES, {"orden": "moneda"}), 400, "ERROR_VALIDACION", "orden")
    comprobar_error(cliente.get(OBLIGACIONES, {"page": 99}), 404, "NO_ENCONTRADO")
    comprobar_error(
        cliente.get(OBLIGACIONES, {"fecha_emision_desde": "2026-01-02", "fecha_emision_hasta": "2026-01-01"}),
        400, "ERROR_VALIDACION", "fecha_emision_hasta",
    )


def test_modifica_campos_permitidos_y_sincroniza_referencias(cliente, alta):
    inicial = alta(referencia_compra_oc="OC-1").data
    url = f"{OBLIGACIONES}{inicial['obl_cod']}/"
    cambios = {
        "tipo_comprobante": "14", "obl_doc_ser": "", "obl_doc_num": " 000-04 ",
        "referencias_compra": [
            {"ref_tip": "RECEPCION", "ref_ext": "REC-1"},
            {"ref_tip": "OC", "ref_ext": "OC-2"},
            {"ref_tip": "OC", "ref_ext": "OC-2"},
            {"ref_tip": "OC", "ref_ext": "OC-3"},
        ],
        "referencia_compra_oc": "OC-IGNORADA", "obl_con": "Concepto corregido",
    }
    respuesta = cliente.put(url, cambios, format="json")
    assert respuesta.status_code == 200, respuesta.data
    assert respuesta.data["tipo_comprobante"] == "14"
    assert respuesta.data["obl_doc_num"] == "000-04"
    assert respuesta.data["referencia_compra_oc"] == "OC-2"
    assert respuesta.data["referencias_compra"] == cambios["referencias_compra"][:2] + cambios["referencias_compra"][3:]
    assert cliente.patch(url, {"obl_con": "Otro concepto"}, format="json").data["referencia_compra_oc"] == "OC-2"
    assert cliente.patch(url, {"referencia_compra_oc": "OC-4"}, format="json").data["referencias_compra"] == [
        {"ref_tip": "OC", "ref_ext": "OC-4"},
    ]
    assert cliente.patch(url, {"referencia_compra_oc": ""}, format="json").data["referencias_compra"] == []


@pytest.mark.parametrize(
    ("campo", "valor"), [("proveedor", "PRV-0002"), ("moneda", "USD"), ("obl_imp", "126.00")],
)
def test_edicion_rechaza_cambio_economico(cliente, alta, campo, valor):
    Proveedor.objects.create(
        prv_cod="PRV-0002", prv_doc_tip="1", prv_doc_num="00000001", prv_nom="Otro", prv_est_reg="A",
    )
    obligacion = alta().data
    url = f"{OBLIGACIONES}{obligacion['obl_cod']}/"
    respuesta = cliente.patch(url, {campo: valor}, format="json")
    comprobar_error(respuesta, 400, "ERROR_VALIDACION", campo)
    assert "RE_OblInmut" in respuesta.data["errores"][campo][0]
    assert cliente.get(url).data[campo] == obligacion[campo]


@pytest.mark.parametrize(
    ("campo", "valor"), [("tipo_comprobante", "03"), ("obl_doc_ser", "D001"), ("obl_doc_num", "02")],
)
def test_pago_vigente_bloquea_cambios_documentales_y_anulacion(cliente, alta, crear_pago, campo, valor):
    codigo = alta().data["obl_cod"]
    crear_pago(Obligacion.objects.get(pk=codigo), "1.00")
    url = f"{OBLIGACIONES}{codigo}/"
    comprobar_error(cliente.patch(url, {campo: valor}, format="json"), 409, "ESTADO_INVALIDO", campo)
    comprobar_error(
        cliente.post(f"{url}anular/", {"motivo": "Documento incorrecto"}, format="json"),
        409, "ESTADO_INVALIDO",
    )
    respuesta = cliente.patch(url, {"obl_con": "Concepto permitido"}, format="json")
    assert respuesta.status_code == 200 and respuesta.data["estado_pago"] == "PARCIAL"


def test_detalle_con_importe_legacy_agregado_mayor_a_la_precision_de_un_pago(cliente, alta, crear_pago):
    codigo = alta(obl_imp="999999999999.99").data["obl_cod"]
    obligacion = Obligacion.objects.get(pk=codigo)
    crear_pago(obligacion, "999999999999.99")
    crear_pago(obligacion, "0.02", codigo="PAG-02")
    respuesta = cliente.get(f"{OBLIGACIONES}{codigo}/")
    assert respuesta.status_code == 200, respuesta.data
    assert respuesta.data["total_pagado"] == "1000000000000.01"
    assert respuesta.data["saldo"] == "-0.02"


def test_anulacion_logica_valida_audita_y_libera_la_clave_documental(cliente, alta):
    codigo = alta().data["obl_cod"]
    url = f"{OBLIGACIONES}{codigo}/"
    for datos in ({}, {"motivo": " " * 15}, {"motivo": "123456789"}):
        comprobar_error(cliente.post(f"{url}anular/", datos, format="json"), 400, "ERROR_VALIDACION", "motivo")
    comprobar_error(cliente.delete(url), 405, "METODO_NO_PERMITIDO")
    datos = {"motivo": "  Documento incorrecto  ", "actor": "supervisor.cxp"}
    respuesta = cliente.post(f"{url}anular/", datos, format="json")
    assert respuesta.status_code == 200, respuesta.data
    assert respuesta.data["obl_est"] == "ANULADA"
    assert respuesta.data["obl_anu_mot"] == "Documento incorrecto"
    assert respuesta.data["obl_anu_act"] == "supervisor.cxp" and respuesta.data["obl_anu_ins"]
    assert respuesta.data["condicion_vencimiento"] == respuesta.data["estado_pago"] == "NO_APLICA"
    assert respuesta.data["saldo"] == "0.00"
    comprobar_error(cliente.post(f"{url}anular/", datos, format="json"), 409, "ESTADO_INVALIDO")
    comprobar_error(cliente.patch(url, {"obl_con": "Edición prohibida"}, format="json"), 409, "ESTADO_INVALIDO")
    comprobar_error(cliente.post(f"{OBLIGACIONES}no-existe/anular/", datos, format="json"), 404, "NO_ENCONTRADO")
    reingreso = alta(obl_sol_cod="nuevo-ingreso")
    assert reingreso.status_code == 201 and reingreso.data["obl_cod"] != codigo
    assert cliente.get(url).data["obl_est"] == "ANULADA"
    assert Obligacion.objects.count() == 2


@pytest.mark.parametrize(
    ("cambios", "campo"),
    [
        ({"prv_doc_num": "2012345678"}, "prv_doc_num"),
        ({"prv_doc_num": "2012345678A"}, "prv_doc_num"),
        ({"prv_doc_tip": "1", "prv_doc_num": "0000123"}, "prv_doc_num"),
        ({"prv_doc_tip": "4", "prv_doc_num": " "}, "prv_doc_num"),
        ({"prv_doc_tip": " "}, "prv_doc_tip"),
        ({"prv_nom": " "}, "prv_nom"),
        ({"prv_est_reg": "X"}, "prv_est_reg"),
    ],
)
def test_proveedores_validan_dni_ruc_y_estado(cliente, cambios, campo):
    datos = {"prv_doc_tip": "6", "prv_doc_num": "20123456789", "prv_nom": "Proveedor", "prv_est_reg": "A"}
    comprobar_error(cliente.post(PROVEEDORES, {**datos, **cambios}, format="json"), 400, "ERROR_VALIDACION", campo)


def test_proveedores_alta_detalle_edicion_duplicidad_y_busqueda(cliente):
    ruc = {"prv_doc_tip": "6", "prv_doc_num": " 20123456789 ", "prv_nom": "Distribuidora", "prv_est_reg": "A"}
    dni = {"prv_doc_tip": "1", "prv_doc_num": " 00001234 ", "prv_nom": "Distribuidora DNI", "prv_est_reg": "I"}
    primera = cliente.post(PROVEEDORES, ruc, format="json")
    segunda = cliente.post(PROVEEDORES, dni, format="json")
    assert primera.status_code == segunda.status_code == 201
    assert primera.data["prv_cod"] == "PRV-0001"
    assert segunda.data["prv_doc_num"] == "00001234"
    url = f"{PROVEEDORES}{segunda.data['prv_cod']}/"
    assert cliente.get(url).data == segunda.data
    comprobar_error(cliente.post(PROVEEDORES, ruc, format="json"), 409, "PROVEEDOR_DUPLICADO")
    comprobar_error(cliente.patch(url, ruc, format="json"), 409, "PROVEEDOR_DUPLICADO")
    assert cliente.get(PROVEEDORES, {"q": "disTRI", "estado": "I"}).data == [segunda.data]
    assert cliente.get(PROVEEDORES, {"q": "00001234"}).data == [segunda.data]
    respuesta = cliente.put(url, {**dni, "prv_est_reg": "*"}, format="json")
    assert respuesta.status_code == 200 and respuesta.data["prv_est_reg"] == "*"
    comprobar_error(cliente.delete(url), 405, "METODO_NO_PERMITIDO")


def test_carga_catalogos_es_idempotente_y_api_filtra_estados(cliente):
    salida = StringIO()
    call_command("cargar_catalogos", stdout=salida)
    assert Proveedor.objects.count() == 0
    for _ in range(2):
        call_command("cargar_catalogos", con_proveedores_demo=True, stdout=salida)
    assert salida.getvalue().splitlines() == ["Catálogos base cargados."] * 3
    assert Proveedor.objects.count() == 2
    catalogos = [
        ("tipos-comprobante", TipoComprobante, "doc_tip", ["01", "02", "03", "08", "14"]),
        ("monedas", Moneda, "mon", ["PEN", "USD"]),
        ("medios-pago", MedioPago, "med", ["EFECTIVO", "TRANSFERENCIA"]),
        ("bancos", Banco, "ban", ["BBVA", "BCP", "INTERBANK", "SCOTIABANK"]),
    ]
    for nombre, modelo, prefijo, codigos in catalogos:
        url = f"/api/catalogos/{nombre}/"
        modelo.objects.filter(pk=codigos[0]).update(**{f"{prefijo}_est_reg": "I"})
        for filtros in ({}, {"solo_activos": "true"}):
            respuesta = cliente.get(url, filtros)
            assert respuesta.status_code == 200
            assert [item[f"{prefijo}_cod"] for item in respuesta.data] == codigos[1:]
        respuesta = cliente.get(url, {"solo_activos": "false"})
        assert [item[f"{prefijo}_cod"] for item in respuesta.data] == codigos
        comprobar_error(cliente.get(url, {"solo_activos": "otro"}), 400, "ERROR_VALIDACION", "solo_activos")


def test_salud_schema_swagger_y_ruta_inexistente(cliente):
    assert connection.vendor == "postgresql"
    salud = cliente.get("/api/salud/")
    assert salud.status_code == 200 and salud.data == {
        "estado": "ok", "modulo": "cuentas-por-pagar", "version": "0.2.0",
        "base_datos": "conectada", "integracion_compras_modo": settings.INTEGRACION_COMPRAS_MODO,
    }
    schema = cliente.get("/api/schema/", HTTP_ACCEPT="application/vnd.oai.openapi+json")
    assert schema.status_code == 200
    contrato = schema.json()
    assert contrato["info"]["version"] == "0.2.0"
    rutas = contrato["paths"]
    assert set(rutas[OBLIGACIONES]["post"]["responses"]) == {"200", "201", "400", "409", "502"}
    assert set(rutas["/api/integracion/compras/eventos/"]["post"]["responses"]) == {"200", "201", "400"}
    assert "Idempotency-Key" in {param["name"] for param in rutas[OBLIGACIONES]["post"]["parameters"]}
    assert "page_size" in {param["name"] for param in rutas[OBLIGACIONES]["get"]["parameters"]}
    assert "delete" not in rutas[f"{OBLIGACIONES}{{obl_cod}}/"]
    assert "post" in rutas[f"{OBLIGACIONES}{{obl_cod}}/anular/"]
    docs = cliente.get("/api/docs/")
    assert docs.status_code == 200 and b"SwaggerUIBundle" in docs.content
    comprobar_error(cliente.get("/api/inexistente/"), 404, "NO_ENCONTRADO")
