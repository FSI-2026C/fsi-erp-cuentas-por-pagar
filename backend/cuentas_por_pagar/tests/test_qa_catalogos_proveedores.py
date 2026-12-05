import pytest
from rest_framework.test import APIClient

from cuentas_por_pagar.models import Banco, MedioPago, Moneda, Proveedor, TipoComprobante

pytestmark = pytest.mark.django_db
PROVEEDORES = "/api/proveedores/"

CATALOGOS = [
    (
        "tipos-comprobante",
        TipoComprobante,
        "doc_tip",
        ("doc_tip_cod", "doc_tip_des", "doc_req_ser", "doc_tip_est_reg"),
        {"doc_tip_cod": "98", "doc_tip_des": "Reservado QA", "doc_req_ser": False, "doc_tip_est_reg": "*"},
    ),
    (
        "monedas",
        Moneda,
        "mon",
        ("mon_cod", "mon_des", "mon_est_reg"),
        {"mon_cod": "CLP", "mon_des": "Peso chileno", "mon_est_reg": "*"},
    ),
    (
        "medios-pago",
        MedioPago,
        "med",
        ("med_cod", "med_des", "med_est_reg"),
        {"med_cod": "CHEQUE", "med_des": "Cheque bancario", "med_est_reg": "*"},
    ),
    (
        "bancos",
        Banco,
        "ban",
        ("ban_cod", "ban_des", "ban_est_reg"),
        {"ban_cod": "NACION", "ban_des": "Banco de la Nación", "ban_est_reg": "*"},
    ),
]


@pytest.fixture
def cliente():
    return APIClient()


def comprobar_error(respuesta, estado, codigo, campo=None):
    assert respuesta.status_code == estado, getattr(respuesta, "data", respuesta.content)
    assert set(respuesta.data) == {"codigo", "mensaje", "errores"}
    assert respuesta.data["codigo"] == codigo
    assert isinstance(respuesta.data["mensaje"], str) and respuesta.data["mensaje"]
    assert isinstance(respuesta.data["errores"], dict)
    if campo:
        assert campo in respuesta.data["errores"]


@pytest.mark.parametrize(("nombre", "modelo", "prefijo", "campos", "extra_reservado"), CATALOGOS)
def test_catalogos_vacios_contrato_orden_y_exclusiones_de_estado(
    cliente, nombre, modelo, prefijo, campos, extra_reservado,
):
    url = f"/api/catalogos/{nombre}/"
    vacio = cliente.get(url)
    assert vacio.status_code == 200 and vacio.data == []

    from django.core.management import call_command

    call_command("cargar_catalogos", verbosity=0)
    reservado = modelo.objects.create(**extra_reservado)
    primero = modelo.objects.order_by("pk").first()
    setattr(primero, f"{prefijo}_est_reg", "I")
    primero.save(update_fields=[f"{prefijo}_est_reg"])

    todos = list(modelo.objects.order_by("pk").values_list("pk", flat=True))
    solo_activos_esperados = [
        codigo for codigo in todos if codigo not in {primero.pk, reservado.pk}
    ]

    for query in ({}, {"solo_activos": "true"}, {"solo_activos": "1"}):
        respuesta = cliente.get(url, query)
        assert respuesta.status_code == 200, respuesta.data
        assert [tuple(item.keys()) for item in respuesta.data] == [campos] * len(solo_activos_esperados)
        assert [item[f"{prefijo}_cod"] for item in respuesta.data] == solo_activos_esperados

    for query in ({"solo_activos": "false"}, {"solo_activos": "0"}):
        respuesta = cliente.get(url, query)
        assert respuesta.status_code == 200, respuesta.data
        assert [item[f"{prefijo}_cod"] for item in respuesta.data] == todos


@pytest.mark.parametrize("nombre", [item[0] for item in CATALOGOS])
def test_catalogos_solo_lectura_y_parametro_invalido(cliente, nombre):
    url = f"/api/catalogos/{nombre}/"
    comprobar_error(cliente.post(url, {}, format="json"), 405, "METODO_NO_PERMITIDO")
    comprobar_error(cliente.delete(url), 405, "METODO_NO_PERMITIDO")
    for valor in ("talvez", "2"):
        comprobar_error(cliente.get(url, {"solo_activos": valor}), 400, "ERROR_VALIDACION", "solo_activos")


@pytest.mark.parametrize("ruta", ["/api/catalogos/inexistente/", "/api/catalogos/monedas/PEN/"])
def test_catalogo_inexistente_devuelve_no_encontrado(cliente, ruta):
    comprobar_error(cliente.get(ruta), 404, "NO_ENCONTRADO")


def test_proveedores_filtros_por_codigo_estado_y_combinaciones(cliente):
    activo = Proveedor.objects.create(
        prv_cod="PRV-QA-10", prv_doc_tip="6", prv_doc_num="20900111222",
        prv_nom="Almacenes Arequipa S.A.C.", prv_est_reg="A",
    )
    inactivo = Proveedor.objects.create(
        prv_cod="PRV-QA-02", prv_doc_tip="1", prv_doc_num="00456789",
        prv_nom="Consultora Sur", prv_est_reg="I",
    )
    reservado = Proveedor.objects.create(
        prv_cod="PRV-QA-05", prv_doc_tip="4", prv_doc_num="CE-998877",
        prv_nom="Proveedor Reservado", prv_est_reg="*",
    )

    sin_filtro = cliente.get(PROVEEDORES, {"q": "   "})
    assert sin_filtro.status_code == 200
    assert [item["prv_cod"] for item in sin_filtro.data] == ["PRV-QA-02", "PRV-QA-05", "PRV-QA-10"]

    por_codigo = cliente.get(PROVEEDORES, {"q": "prv-qa-10"})
    assert por_codigo.status_code == 200
    assert [item["prv_cod"] for item in por_codigo.data] == [activo.pk]

    solo_reservados = cliente.get(PROVEEDORES, {"estado": "*"})
    assert solo_reservados.status_code == 200
    assert [item["prv_cod"] for item in solo_reservados.data] == [reservado.pk]

    cruce_vacio = cliente.get(PROVEEDORES, {"q": inactivo.prv_nom, "estado": "A"})
    assert cruce_vacio.status_code == 200 and cruce_vacio.data == []

    comprobar_error(cliente.get(PROVEEDORES, {"estado": "Z"}), 400, "ERROR_VALIDACION", "estado")


def test_proveedores_transiciones_de_estado_inmutabilidad_de_codigo_y_no_encontrado(cliente):
    creado = cliente.post(PROVEEDORES, {
        "prv_cod": "PRV-QA-99", "prv_doc_tip": "6", "prv_doc_num": "00123456789",
        "prv_nom": "Logística del Sur", "prv_est_reg": "I",
    }, format="json")
    assert creado.status_code == 201, creado.data
    assert creado.data["prv_cod"] == "PRV-QA-99"
    assert creado.data["prv_doc_num"] == "00123456789"

    url = f"{PROVEEDORES}PRV-QA-99/"
    reactivado = cliente.patch(url, {"prv_est_reg": "A"}, format="json")
    assert reactivado.status_code == 200, reactivado.data
    assert reactivado.data["prv_est_reg"] == "A"
    assert reactivado.data["prv_nom"] == "Logística del Sur"

    reservado = cliente.patch(url, {"prv_est_reg": "*"}, format="json")
    assert reservado.status_code == 200 and reservado.data["prv_est_reg"] == "*"
    reactivado_otra_vez = cliente.patch(url, {"prv_cod": "PRV-QA-99", "prv_est_reg": "A"}, format="json")
    assert reactivado_otra_vez.status_code == 200 and reactivado_otra_vez.data["prv_est_reg"] == "A"

    comprobar_error(cliente.patch(url, {"prv_cod": "PRV-OTRO"}, format="json"), 400, "ERROR_VALIDACION", "prv_cod")
    comprobar_error(cliente.get(f"{PROVEEDORES}PRV-NO-EXISTE/"), 404, "NO_ENCONTRADO")
    comprobar_error(
        cliente.patch(f"{PROVEEDORES}PRV-NO-EXISTE/", {"prv_est_reg": "I"}, format="json"),
        404, "NO_ENCONTRADO",
    )


@pytest.mark.parametrize(
    ("tipo", "numero"),
    [
        ("6", "201234567890"),
        ("6", "20123 45678"),
        ("6", "2012345678²"),
        ("1", "012345678"),
        ("1", "0123 567"),
        ("1", "0123456²"),
    ],
)
def test_proveedores_rechazan_variantes_invalidas_de_ruc_y_dni(cliente, tipo, numero):
    comprobar_error(cliente.post(PROVEEDORES, {
        "prv_doc_tip": tipo, "prv_doc_num": numero, "prv_nom": "Proveedor QA", "prv_est_reg": "A",
    }, format="json"), 400, "ERROR_VALIDACION", "prv_doc_num")


def test_proveedores_aceptan_ceros_iniciales_otros_tipos_y_rechazan_codigo_repetido(cliente):
    dni_ceros = cliente.post(PROVEEDORES, {
        "prv_cod": "PRV-DOC-01", "prv_doc_tip": "1", "prv_doc_num": "00000001",
        "prv_nom": "Persona Con Ceros", "prv_est_reg": "A",
    }, format="json")
    assert dni_ceros.status_code == 201 and dni_ceros.data["prv_doc_num"] == "00000001"

    extranjero_mismo_numero = cliente.post(PROVEEDORES, {
        "prv_doc_tip": "4", "prv_doc_num": "00000001",
        "prv_nom": "Carnet Extranjería", "prv_est_reg": "A",
    }, format="json")
    assert extranjero_mismo_numero.status_code == 201
    assert extranjero_mismo_numero.data["prv_cod"] == "PRV-0001"

    comprobar_error(cliente.post(PROVEEDORES, {
        "prv_cod": "PRV-DOC-01", "prv_doc_tip": "6", "prv_doc_num": "20900999888",
        "prv_nom": "Código Repetido", "prv_est_reg": "A",
    }, format="json"), 409, "CONFLICTO_NEGOCIO", "prv_cod")
