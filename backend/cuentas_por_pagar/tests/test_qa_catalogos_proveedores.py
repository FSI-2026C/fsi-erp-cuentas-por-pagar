import pytest
from rest_framework.test import APIClient

from cuentas_por_pagar.models import Banco, MedioPago, Moneda, TipoComprobante

pytestmark = pytest.mark.django_db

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
