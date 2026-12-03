from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from cuentas_por_pagar import services
from cuentas_por_pagar.models import (
    EstadoObligacion,
    HuellaAltaObligacion,
    Moneda,
    Obligacion,
    ObligacionQuerySet,
    RefCompra,
)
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


# ---------------------------------------------------------------------------
# P-03: QuerySet personalizado de obligaciones (composición de filtros)
# ---------------------------------------------------------------------------

def test_p03_queryset_encadena_vigentes_vencidas_y_con_saldo(datos_obligacion, crear_pago):
    hoy = timezone.localdate()
    ayer = hoy - timedelta(days=1)

    vigente, _ = registrar_obligacion(
        datos={**datos_obligacion, "obl_sol_cod": "qs-1", "obl_doc_num": "001"},
        actor="patrones.test",
    )
    vencida, _ = registrar_obligacion(
        datos={
            **datos_obligacion, "obl_sol_cod": "qs-2", "obl_doc_num": "002",
            "obl_fec_emi": ayer, "obl_fec_ven": ayer,
        },
        actor="patrones.test",
    )
    para_anular, _ = registrar_obligacion(
        datos={
            **datos_obligacion, "obl_sol_cod": "qs-3", "obl_doc_num": "003",
            "obl_fec_emi": ayer, "obl_fec_ven": ayer,
        },
        actor="patrones.test",
    )
    anular_obligacion(obl_cod=para_anular.pk, motivo="Anulada para prueba de queryset", actor="sup")
    crear_pago(vigente, Decimal("25.50"), codigo="PAG-QS-1")
    crear_pago(vigente, Decimal("50.00"), codigo="PAG-QS-2", revertido=True)

    vigentes = list(Obligacion.objects.vigentes().con_saldo().order_by("pk"))
    assert [o.pk for o in vigentes] == [vigente.pk, vencida.pk]
    assert vigentes[0].saldo == Decimal("100.00")

    assert list(Obligacion.objects.vencidas(hoy)) == [vencida]
    anuladas = list(Obligacion.objects.anuladas().con_saldo())
    assert len(anuladas) == 1 and anuladas[0].saldo == Decimal("0.00")


def test_p03_queryset_filtrar_compone_criterios_y_orden_seguro(datos_obligacion, crear_pago):
    usd = Moneda.objects.get(pk="USD")
    obl_pen_1, _ = registrar_obligacion(
        datos={**datos_obligacion, "obl_sol_cod": "f-1", "obl_doc_num": "101", "obl_imp": Decimal("200.00")},
        actor="patrones.test",
    )
    obl_pen_2, _ = registrar_obligacion(
        datos={**datos_obligacion, "obl_sol_cod": "f-2", "obl_doc_num": "102", "obl_imp": Decimal("50.00")},
        actor="patrones.test",
    )
    obl_usd, _ = registrar_obligacion(
        datos={
            **datos_obligacion, "obl_sol_cod": "f-3", "obl_doc_num": "103",
            "moneda": usd, "obl_imp": Decimal("80.00"),
        },
        actor="patrones.test",
    )
    crear_pago(obl_pen_1, Decimal("20.00"), codigo="PAG-FIL-1")

    pendientes_pen = list(
        Obligacion.objects.con_saldo().filtrar({
            "q": "insumos",
            "estado": EstadoObligacion.REGISTRADA,
            "estado_pago": "PENDIENTE",
            "moneda": "PEN",
            "orden": "obl_imp",
        })
    )
    assert pendientes_pen == [obl_pen_2]

    orden_por_importe = list(
        Obligacion.objects.con_saldo().filtrar({"orden": "obl_imp"})
    )
    assert [o.pk for o in orden_por_importe] == [obl_pen_2.pk, obl_usd.pk, obl_pen_1.pk]

    # Un criterio fuera de la lista blanca ORDENES no falla y usa el orden predeterminado.
    assert "moneda" not in ObligacionQuerySet.ORDENES
    orden_respaldo = list(Obligacion.objects.con_saldo().filtrar({"orden": "moneda"}))
    assert len(orden_respaldo) == 3


def test_p03_queryset_por_token_retorna_instancia_o_none(datos_obligacion):
    obligacion, _ = registrar_obligacion(datos=datos_obligacion, actor="patrones.test")

    assert Obligacion.objects.por_token(obligacion.obl_sol_cod) == obligacion
    assert Obligacion.objects.por_token("token-ausente") is None
    assert Obligacion.objects.por_token("") is None
    assert Obligacion.objects.por_token(None) is None
