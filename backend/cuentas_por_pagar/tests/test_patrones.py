import pytest
from rest_framework.exceptions import ValidationError

from cuentas_por_pagar import services
from cuentas_por_pagar.models import EstadoObligacion, HuellaAltaObligacion, Obligacion, RefCompra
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
