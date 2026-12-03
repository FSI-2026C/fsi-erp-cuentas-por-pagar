from decimal import Decimal

import pytest
from rest_framework.exceptions import ValidationError

from cuentas_por_pagar import services
from cuentas_por_pagar.models import EstadoObligacion, HuellaAltaObligacion, Obligacion, RefCompra
from cuentas_por_pagar.serializers import (
    ObligacionCreateSerializer,
    ObligacionEscrituraSerializer,
    ObligacionReadSerializer,
    ObligacionUpdateSerializer,
)
from cuentas_por_pagar.services import anular_obligacion, modificar_obligacion, registrar_obligacion

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# P-01: Capa de servicios transaccional (atomicidad ante fallos internos)
# ---------------------------------------------------------------------------

def test_p01_fallo_en_registrar_obligacion_revierte_obligacion_referencias_y_huella(
    datos_obligacion, monkeypatch,
):
    def fallar_huella(*args, **kwargs):
        raise RuntimeError("Fallo simulado al persistir huella.")

    monkeypatch.setattr(HuellaAltaObligacion.objects, "create", fallar_huella)

    with pytest.raises(RuntimeError, match="Fallo simulado"):
        registrar_obligacion(
            datos={
                **datos_obligacion,
                "referencias_compra": [{"ref_tip": "RECEPCION", "ref_ext": "REC-ATOM-01"}],
            },
            actor="patrones.test",
        )

    assert Obligacion.objects.count() == 0
    assert RefCompra.objects.count() == 0
    assert HuellaAltaObligacion.objects.count() == 0


def test_p01_fallo_en_modificar_obligacion_revierte_cambios_y_referencias(
    datos_obligacion, monkeypatch,
):
    obligacion, _ = registrar_obligacion(
        datos={
            **datos_obligacion,
            "referencias_compra": [{"ref_tip": "RECEPCION", "ref_ext": "REC-INI-01"}],
        },
        actor="patrones.test",
    )

    def fallar_referencias(*args, **kwargs):
        raise RuntimeError("Fallo simulado al sincronizar referencias.")

    monkeypatch.setattr(services, "_sincronizar_referencias", fallar_referencias)

    with pytest.raises(RuntimeError, match="Fallo simulado"):
        modificar_obligacion(
            obligacion=obligacion,
            datos={
                "obl_con": "Concepto que debe revertirse",
                "referencias_compra": [{"ref_tip": "RECEPCION", "ref_ext": "REC-NUEVA-02"}],
            },
        )

    obligacion.refresh_from_db()
    assert obligacion.obl_con == "Insumos de oficina"
    assert list(obligacion.referencias_compra.values_list("ref_tip", "ref_ext")) == [
        ("RECEPCION", "REC-INI-01"),
    ]


def test_p01_anular_obligacion_rechaza_motivo_invalido_sin_alterar_estado(datos_obligacion):
    obligacion, _ = registrar_obligacion(datos=datos_obligacion, actor="patrones.test")

    with pytest.raises(ValidationError) as error:
        anular_obligacion(obl_cod=obligacion.pk, motivo="  corto  ", actor="supervisor.cxp")

    assert "motivo" in error.value.detail
    obligacion.refresh_from_db()
    assert obligacion.obl_est == EstadoObligacion.REGISTRADA
    assert obligacion.obl_anu_mot == ""
    assert obligacion.obl_anu_ins is None
    assert obligacion.obl_anu_act == ""


# ---------------------------------------------------------------------------
# P-02: Serializers como DTO y validadores (separación lectura / escritura)
# ---------------------------------------------------------------------------

def test_p02_serializers_separan_lectura_y_escritura(datos_obligacion):
    assert ObligacionReadSerializer.Meta.read_only_fields == ObligacionReadSerializer.Meta.fields
    assert issubclass(ObligacionCreateSerializer, ObligacionEscrituraSerializer)
    assert issubclass(ObligacionUpdateSerializer, ObligacionEscrituraSerializer)

    campos_solo_lectura = {
        "obl_est", "obl_reg_ins", "obl_anu_mot", "obl_anu_ins", "obl_anu_act",
        "saldo", "total_pagado", "condicion_vencimiento", "estado_pago",
    }
    assert campos_solo_lectura.isdisjoint(ObligacionCreateSerializer().fields)
    assert campos_solo_lectura.isdisjoint(ObligacionUpdateSerializer().fields)

    obligacion, _ = registrar_obligacion(datos=datos_obligacion, actor="patrones.test")
    consultada = Obligacion.objects.con_saldo().get(pk=obligacion.pk)
    datos_salida = ObligacionReadSerializer(consultada).data
    assert datos_salida["obl_imp"] == "125.50"
    assert datos_salida["saldo"] == "125.50"
    assert datos_salida["total_pagado"] == "0.00"
    assert datos_salida["proveedor_detalle"]["prv_cod"] == datos_obligacion["proveedor"].pk
    assert datos_salida["tipo_comprobante_detalle"]["doc_tip_cod"] == "01"
    assert datos_salida["moneda_detalle"]["mon_cod"] == "PEN"


def test_p02_escritura_normaliza_serie_y_numero_como_dto(datos_obligacion):
    entrada = {
        "obl_sol_cod": "dto-norm-1",
        "proveedor": datos_obligacion["proveedor"].pk,
        "tipo_comprobante": datos_obligacion["tipo_comprobante"].pk,
        "obl_doc_ser": "  f01   a  ",
        "obl_doc_num": "  000-099 ",
        "obl_fec_emi": datos_obligacion["obl_fec_emi"].isoformat(),
        "obl_fec_ven": datos_obligacion["obl_fec_ven"].isoformat(),
        "moneda": "PEN",
        "obl_imp": "100.00",
    }
    serializer = ObligacionCreateSerializer(data=entrada)
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data["obl_doc_ser"] == "F01 A"
    assert serializer.validated_data["obl_doc_num"] == "000-099"
    assert serializer.validated_data["obl_imp"] == Decimal("100.00")


def test_p02_update_serializer_protege_campos_economicos_inmutables(datos_obligacion):
    obligacion, _ = registrar_obligacion(datos=datos_obligacion, actor="patrones.test")

    serializer = ObligacionUpdateSerializer(
        instance=obligacion,
        data={"obl_imp": "999.00"},
        partial=True,
    )
    assert not serializer.is_valid()
    assert "obl_imp" in serializer.errors
