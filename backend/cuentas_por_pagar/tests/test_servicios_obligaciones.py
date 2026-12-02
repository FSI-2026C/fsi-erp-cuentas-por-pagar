import json
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier

import pytest
from django.db import IntegrityError, close_old_connections, connection, transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from cuentas_por_pagar.exceptions import (
    ComprobanteDuplicadoError,
    ConflictoIdempotencia,
    EstadoInvalidoError,
    ProveedorDuplicadoError,
    manejador_excepciones,
)
from cuentas_por_pagar.models import Obligacion, Proveedor, ReversoPago
from cuentas_por_pagar.normalizadores import construir_huella_alta
from cuentas_por_pagar.services import (
    actualizar_proveedor,
    anular_obligacion,
    modificar_obligacion,
    registrar_obligacion,
    registrar_proveedor,
)

pytestmark = pytest.mark.django_db


def test_registro_normaliza_documento_genera_codigo_y_deduplica_referencias(datos_obligacion):
    referencias = [
        {"ref_tip": "OC", "ref_ext": " OC-001 "},
        {"ref_tip": "OC", "ref_ext": "OC-001"},
        {"ref_tip": "RECEPCION", "ref_ext": "REC-01"},
    ]
    obligacion, creada = registrar_obligacion(
        datos={**datos_obligacion, "obl_doc_ser": " f01  A ", "referencias_compra": referencias},
        actor="registrador",
    )
    assert creada is True
    assert obligacion.pk == f"OBL-{timezone.localdate().year}-0001"
    assert obligacion.obl_doc_ser == "F01 A"
    assert obligacion.obl_doc_num == "000-001"
    assert obligacion.obl_reg_act == "registrador"
    assert list(obligacion.referencias_compra.order_by("pk").values_list("ref_tip", "ref_ext")) == [
        ("OC", "OC-001"), ("RECEPCION", "REC-01"),
    ]


def test_huella_representa_decimales_fechas_codigos_y_referencias_como_json(datos_obligacion):
    datos = {**datos_obligacion, "referencia_compra_oc": " OC-1 "}
    huella = construir_huella_alta(datos)
    assert huella == {
        "proveedor": "PRV-0001", "tipo_comprobante": "01", "obl_doc_ser": "F001",
        "obl_doc_num": "000-001", "obl_fec_emi": datos["obl_fec_emi"].isoformat(),
        "obl_fec_ven": datos["obl_fec_ven"].isoformat(), "moneda": "PEN", "obl_imp": "125.50",
        "obl_con": "Insumos de oficina", "referencias_compra": [{"ref_tip": "OC", "ref_ext": "OC-1"}],
    }
    assert json.loads(json.dumps(huella)) == huella


def test_idempotencia_conserva_huella_original_despues_de_modificar(datos_obligacion):
    datos = {**datos_obligacion, "referencia_compra_oc": "OC-1"}
    obligacion, _ = registrar_obligacion(datos=datos, actor="registrador")
    modificar_obligacion(
        obligacion=obligacion, datos={"obl_con": "Concepto modificado", "referencias_compra": []},
    )

    anterior, creada = registrar_obligacion(datos=datos, actor="otro actor")
    assert (anterior.pk, creada) == (obligacion.pk, False)
    assert anterior.obl_con == "Concepto modificado"
    assert anterior.obl_reg_act == "registrador"
    with pytest.raises(ConflictoIdempotencia):
        registrar_obligacion(datos={**datos, "obl_con": anterior.obl_con}, actor="registrador")
    assert Obligacion.objects.count() == 1


def test_idempotencia_de_obligacion_legacy_se_conserva_al_editar(datos_obligacion):
    obligacion = Obligacion.objects.create(
        obl_cod="OBL-ANTIGUA", obl_reg_act="registrador", **datos_obligacion,
    )
    assert registrar_obligacion(datos=datos_obligacion, actor="operador") == (obligacion, False)
    modificar_obligacion(obligacion=obligacion, datos={"obl_doc_num": "003"})
    assert registrar_obligacion(datos=datos_obligacion, actor="operador") == (obligacion, False)


def test_duplicidad_normalizada_considera_documentos_legacy(datos_obligacion):
    Obligacion.objects.create(
        obl_cod="OBL-ANTIGUA", obl_reg_act="registrador",
        **{**datos_obligacion, "obl_doc_ser": " f  001 "},
    )
    with pytest.raises(ComprobanteDuplicadoError):
        registrar_obligacion(
            datos={**datos_obligacion, "obl_sol_cod": "nuevo", "obl_doc_ser": "F 001"},
            actor="registrador",
        )


@pytest.mark.parametrize(
    ("cambios", "campo"),
    [
        ({"obl_imp": Decimal("0")}, "obl_imp"),
        ({"obl_imp": Decimal("-1.01")}, "obl_imp"),
        ({"obl_doc_ser": "   "}, "obl_doc_ser"),
        ({"obl_sol_cod": " "}, "obl_sol_cod"),
    ],
)
def test_registro_directo_valida_datos_invalidos(datos_obligacion, cambios, campo):
    with pytest.raises(ValidationError) as error:
        registrar_obligacion(datos={**datos_obligacion, **cambios}, actor="registrador")
    assert campo in error.value.detail
    assert not Obligacion.objects.exists()


def test_actualizacion_revalida_fechas_y_duplicidad_sin_alterar_referencias(datos_obligacion):
    primera, _ = registrar_obligacion(datos=datos_obligacion, actor="registrador")
    segunda, _ = registrar_obligacion(datos={
        **datos_obligacion, "obl_sol_cod": "otra", "obl_doc_num": "000-002",
        "referencia_compra_oc": "OC-001",
    }, actor="registrador")

    with pytest.raises(ComprobanteDuplicadoError):
        modificar_obligacion(obligacion=segunda, datos={
            "obl_doc_num": primera.obl_doc_num, "referencias_compra": [],
        })
    with pytest.raises(ValidationError) as error:
        modificar_obligacion(
            obligacion=segunda, datos={"obl_fec_emi": segunda.obl_fec_ven + timedelta(days=1)},
        )
    assert "obl_fec_ven" in error.value.detail
    segunda.refresh_from_db()
    assert segunda.obl_doc_num == "000-002"
    assert segunda.referencias_compra.get().ref_ext == "OC-001"


def test_reglas_de_pago_y_anulacion_se_revalidan_bajo_bloqueo(datos_obligacion, crear_pago):
    obligacion, _ = registrar_obligacion(datos=datos_obligacion, actor="registrador")
    entrada_lectura = Obligacion.objects.con_saldo().get(pk=obligacion.pk)
    pago = crear_pago(obligacion, "42.00")
    with pytest.raises(EstadoInvalidoError):
        modificar_obligacion(obligacion=entrada_lectura, datos={"obl_doc_num": "000-002"})
    with pytest.raises(EstadoInvalidoError):
        anular_obligacion(obl_cod=obligacion.pk, motivo="Pago confirmado", actor="supervisor")
    with pytest.raises(ValidationError):
        modificar_obligacion(obligacion=obligacion, datos={"obl_imp": Decimal("150.00")})

    ReversoPago.objects.create(
        pago=pago, rev_sol_cod="rev-vigente", rev_mot="Reversión de pago", rev_reg_act="supervisor",
    )
    anulada = anular_obligacion(obl_cod=obligacion.pk, motivo="  Error de registro  ", actor="supervisor")
    assert anulada.obl_est == "ANULADA"
    assert anulada.obl_anu_mot == "Error de registro"
    assert anulada.obl_anu_ins is not None
    with pytest.raises(EstadoInvalidoError):
        modificar_obligacion(obligacion=obligacion, datos={"obl_con": "Cambio tardío"})
    with pytest.raises(EstadoInvalidoError):
        anular_obligacion(obl_cod=obligacion.pk, motivo="Nueva anulación", actor="supervisor")
    with pytest.raises(NotFound):
        anular_obligacion(obl_cod="inexistente", motivo="Comprobante repetido", actor="supervisor")
    nueva, creada = registrar_obligacion(
        datos={**datos_obligacion, "obl_sol_cod": "reingreso"}, actor="registrador",
    )
    assert creada and nueva.pk != anulada.pk


def test_proveedor_genera_codigo_y_verifica_identidad_en_altas_y_cambios(proveedor):
    datos = {
        "prv_doc_tip": "1", "prv_doc_num": " 00001234 ", "prv_nom": "Proveedor DNI",
        "prv_est_reg": "A",
    }
    creado = registrar_proveedor(datos=datos)
    assert creado.pk == "PRV-0002"
    assert creado.prv_doc_num == "00001234"
    with pytest.raises(ProveedorDuplicadoError):
        registrar_proveedor(datos=datos)
    with pytest.raises(ProveedorDuplicadoError):
        actualizar_proveedor(proveedor=proveedor, datos=datos)
    assert actualizar_proveedor(proveedor=creado, datos={"prv_est_reg": "*"}).prv_est_reg == "*"
    assert Proveedor.objects.count() == 2


@pytest.mark.parametrize(
    ("cambios", "estado", "codigo", "campo"),
    [
        ({"obl_imp": Decimal("0")}, 400, "ERROR_VALIDACION", "obl_imp"),
        ({"obl_fec_ven": None}, 400, "ERROR_VALIDACION", "obl_fec_ven"),
        ({}, 409, "COMPROBANTE_DUPLICADO", None),
    ],
    ids=["importe", "vencimiento", "duplicidad"],
)
def test_traduccion_de_restricciones_reales_de_postgresql(
    datos_obligacion, cambios, estado, codigo, campo,
):
    registrar_obligacion(datos=datos_obligacion, actor="registrador")
    datos = {
        **datos_obligacion, "obl_cod": "OBL-DIRECTA", "obl_sol_cod": "directa",
        "obl_doc_ser": "F001", "obl_doc_num": "000-001",
    }
    if "obl_fec_ven" in cambios:
        cambios = {"obl_fec_ven": datos["obl_fec_emi"] - timedelta(days=1)}
    with pytest.raises(IntegrityError) as error, transaction.atomic():
        Obligacion.objects.create(**{**datos, **cambios}, obl_reg_act="registrador")
    respuesta = manejador_excepciones(error.value, {})
    assert respuesta.status_code == estado
    assert respuesta.data["codigo"] == codigo
    assert set(respuesta.data) == {"codigo", "mensaje", "errores"}
    if campo:
        assert campo in respuesta.data["errores"]


@pytest.mark.django_db(transaction=True)
def test_altas_concurrentes_idempotentes_y_secuenciales_en_postgresql(datos_obligacion):
    assert connection.vendor == "postgresql"
    barrera = Barrier(3)
    datos = [
        datos_obligacion, datos_obligacion,
        {**datos_obligacion, "obl_sol_cod": "otra", "obl_doc_num": "000-002"},
    ]

    def registrar(entrada):
        close_old_connections()
        try:
            barrera.wait(timeout=10)
            obligacion, creada = registrar_obligacion(datos=entrada, actor="registrador")
            return obligacion.pk, creada
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=3) as trabajadores:
        resultados = list(trabajadores.map(registrar, datos, timeout=20))
    prefijo = f"OBL-{timezone.localdate().year}"
    assert resultados[0][0] == resultados[1][0]
    assert sorted(creada for _, creada in resultados[:2]) == [False, True]
    assert resultados[2][1] is True
    assert {codigo for codigo, _ in resultados} == {f"{prefijo}-0001", f"{prefijo}-0002"}
    assert Obligacion.objects.count() == 2
