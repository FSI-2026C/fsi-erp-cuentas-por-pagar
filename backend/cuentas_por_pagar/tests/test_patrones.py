from dataclasses import FrozenInstanceError
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework import mixins
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from cuentas_por_pagar import services
from cuentas_por_pagar.exceptions import (
    ConflictoIdempotencia,
    ConflictoNegocio,
    ErrorIntegracionExterna,
)
from cuentas_por_pagar.integraciones.adaptadores.compras_http import ComprasHttpAdapter
from cuentas_por_pagar.integraciones.adaptadores.compras_simulado import ComprasSimuladoAdapter
from cuentas_por_pagar.integraciones.configuracion import obtener_puerto_compras
from cuentas_por_pagar.integraciones.contratos import (
    EventoCompraDTO,
    OrdenCompraExternaDTO,
    ProyeccionActivoFijoDTO,
    ProyeccionContableDTO,
)
from cuentas_por_pagar.integraciones.puertos import PuertoCompras
from cuentas_por_pagar.integraciones.servicios_integracion import validar_facturacion_contra_oc
from cuentas_por_pagar.integraciones.traductores import (
    proyectar_para_control_activos,
    proyectar_para_motor_contable,
    traducir_evento_compra,
)
from cuentas_por_pagar.models import (
    EstadoObligacion,
    HuellaAltaObligacion,
    Moneda,
    Obligacion,
    ObligacionQuerySet,
    RefCompra,
)
from cuentas_por_pagar.normalizadores import (
    construir_huella_alta,
    normalizar_documento_identidad,
    normalizar_numero,
    normalizar_referencias,
    normalizar_serie,
)
from cuentas_por_pagar.serializers import (
    ObligacionCreateSerializer,
    ObligacionEscrituraSerializer,
    ObligacionReadSerializer,
    ObligacionUpdateSerializer,
)
from cuentas_por_pagar.services import anular_obligacion, modificar_obligacion, registrar_obligacion
from cuentas_por_pagar.views import ObligacionViewSet, ProveedorViewSet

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

    assert "moneda" not in ObligacionQuerySet.ORDENES
    orden_respaldo = list(Obligacion.objects.con_saldo().filtrar({"orden": "moneda"}))
    assert len(orden_respaldo) == 3


def test_p03_queryset_por_token_retorna_instancia_o_none(datos_obligacion):
    obligacion, _ = registrar_obligacion(datos=datos_obligacion, actor="patrones.test")

    assert Obligacion.objects.por_token(obligacion.obl_sol_cod) == obligacion
    assert Obligacion.objects.por_token("token-ausente") is None
    assert Obligacion.objects.por_token("") is None
    assert Obligacion.objects.por_token(None) is None


# ---------------------------------------------------------------------------
# P-04: Receptor idempotente (normalización y determinismo de la huella)
# ---------------------------------------------------------------------------

def test_p04_normalizadores_producen_valores_canonicos():
    assert normalizar_serie("  f001   a  ") == "F001 A"
    assert normalizar_numero("  000-015 ") == "000-015"
    assert normalizar_documento_identidad(" 20123456789 ") == "20123456789"
    assert normalizar_referencias([
        {"ref_tip": "OC", "ref_ext": " OC-01 "},
        {"ref_tip": "OC", "ref_ext": "OC-01"},
        {"ref_tip": "RECEPCION", "ref_ext": " REC-02 "},
    ]) == [
        {"ref_tip": "OC", "ref_ext": "OC-01"},
        {"ref_tip": "RECEPCION", "ref_ext": "REC-02"},
    ]


def test_p04_huella_alta_es_determinista_ante_formato_y_orden_de_referencias(datos_obligacion):
    variante_a = {
        **datos_obligacion,
        "obl_doc_ser": "  f001 ",
        "obl_doc_num": " 000-001  ",
        "obl_imp": "125.5",
        "obl_con": "  Insumos de oficina ",
        "referencias_compra": [
            {"ref_tip": "RECEPCION", "ref_ext": " REC-01 "},
            {"ref_tip": "OC", "ref_ext": "OC-01"},
        ],
    }
    variante_b = {
        **datos_obligacion,
        "obl_doc_ser": "F001",
        "obl_doc_num": "000-001",
        "obl_imp": Decimal("125.50"),
        "obl_con": "Insumos de oficina",
        "referencias_compra": [
            {"ref_tip": "OC", "ref_ext": " OC-01 "},
            {"ref_tip": "RECEPCION", "ref_ext": "REC-01"},
            {"ref_tip": "OC", "ref_ext": "OC-01"},
        ],
    }
    assert construir_huella_alta(variante_a) == construir_huella_alta(variante_b)

    huella_abreviada = construir_huella_alta({**datos_obligacion, "referencia_compra_oc": " OC-99 "})
    huella_explicita = construir_huella_alta({
        **datos_obligacion,
        "referencias_compra": [{"ref_tip": "OC", "ref_ext": "OC-99"}],
    })
    assert huella_abreviada == huella_explicita


def test_p04_reenvio_idempotente_conserva_huella_y_detecta_conflicto(datos_obligacion):
    datos = {**datos_obligacion, "obl_sol_cod": "idem-p04-1"}
    obligacion, creada = registrar_obligacion(datos=datos, actor="actor.inicial")
    assert creada is True
    assert HuellaAltaObligacion.objects.filter(obligacion=obligacion).exists()

    modificar_obligacion(obligacion=obligacion, datos={"obl_con": "Glosa actualizada"})
    repetida, creada_repetida = registrar_obligacion(datos=datos, actor="actor.reintento")
    assert (repetida.pk, creada_repetida) == (obligacion.pk, False)
    assert repetida.obl_con == "Glosa actualizada"

    with pytest.raises(ConflictoIdempotencia):
        registrar_obligacion(datos={**datos, "obl_con": "Otra glosa"}, actor="actor.conflicto")
    assert Obligacion.objects.count() == 1


# ---------------------------------------------------------------------------
# P-05: ViewSet sin eliminación física y con acción explícita de anulación
# ---------------------------------------------------------------------------

def test_p05_viewsets_excluyen_destroy_mixin_y_exponen_accion_anular():
    for viewset in (ObligacionViewSet, ProveedorViewSet):
        assert not issubclass(viewset, mixins.DestroyModelMixin)
        assert not hasattr(viewset, "destroy")
    assert hasattr(ObligacionViewSet, "anular")
    assert ObligacionViewSet.anular.mapping == {"post": "anular"}


def test_p05_delete_responde_405_y_anular_conserva_registro_en_bd(datos_obligacion):
    cliente = APIClient()
    payload = {
        **datos_obligacion,
        "proveedor": datos_obligacion["proveedor"].pk,
        "tipo_comprobante": datos_obligacion["tipo_comprobante"].pk,
        "moneda": datos_obligacion["moneda"].pk,
        "obl_fec_emi": datos_obligacion["obl_fec_emi"].isoformat(),
        "obl_fec_ven": datos_obligacion["obl_fec_ven"].isoformat(),
        "obl_imp": str(datos_obligacion["obl_imp"]),
    }
    creada = cliente.post("/api/obligaciones/", payload, format="json")
    assert creada.status_code == 201, creada.data
    obl_cod = creada.data["obl_cod"]

    borrado_obl = cliente.delete(f"/api/obligaciones/{obl_cod}/")
    assert borrado_obl.status_code == 405
    assert borrado_obl.data["codigo"] == "METODO_NO_PERMITIDO"

    borrado_prv = cliente.delete(f"/api/proveedores/{datos_obligacion['proveedor'].pk}/")
    assert borrado_prv.status_code == 405
    assert borrado_prv.data["codigo"] == "METODO_NO_PERMITIDO"

    anulada = cliente.post(
        f"/api/obligaciones/{obl_cod}/anular/",
        {"motivo": "Anulación lógica verificada en pruebas.", "actor": "supervisor.cxp"},
        format="json",
    )
    assert anulada.status_code == 200, anulada.data
    assert anulada.data["obl_est"] == EstadoObligacion.ANULADA
    assert Obligacion.objects.filter(pk=obl_cod).exists()


# ---------------------------------------------------------------------------
# Puerto-Adaptador: sustitución de adaptadores de Compras (T-18)
# ---------------------------------------------------------------------------

def test_puerto_compras_adaptadores_exponen_contrato_comun():
    metodos_puerto = ("consultar_orden", "obtener_eventos_pendientes", "confirmar_evento")
    for metodo in metodos_puerto:
        assert hasattr(PuertoCompras, metodo)

    simulado = ComprasSimuladoAdapter()
    http = ComprasHttpAdapter(base_url="http://127.0.0.1:9000", timeout=2.0, empresa="FSI-UNSA-01")
    for adaptador in (simulado, http):
        for metodo in metodos_puerto:
            assert callable(getattr(adaptador, metodo, None))


def test_puerto_compras_obtener_puerto_segun_configuracion(settings):
    settings.INTEGRACION_COMPRAS_MODO = "SIMULADO"
    assert isinstance(obtener_puerto_compras(), ComprasSimuladoAdapter)

    settings.INTEGRACION_COMPRAS_MODO = "HTTP"
    settings.COMPRAS_BASE_URL = "http://127.0.0.1:9100/"
    settings.COMPRAS_TIMEOUT_SEG = 3.5
    settings.ERP_CODIGO_EMPRESA = "FSI-PRUEBAS"
    adaptador_http = obtener_puerto_compras()
    assert isinstance(adaptador_http, ComprasHttpAdapter)
    assert adaptador_http.base_url == "http://127.0.0.1:9100"
    assert adaptador_http.timeout == 3.5
    assert adaptador_http.empresa == "FSI-PRUEBAS"

    settings.INTEGRACION_COMPRAS_MODO = "DESCONOCIDO"
    with pytest.raises(ErrorIntegracionExterna):
        obtener_puerto_compras()


def test_puerto_compras_admite_adaptador_sustituto_en_validacion(datos_obligacion):
    class AdaptadorComprasEnMemoria:
        def __init__(self, orden):
            self._orden = orden

        def consultar_orden(self, oc_cod):
            return self._orden if oc_cod == self._orden.oc_cod else None

        def obtener_eventos_pendientes(self):
            return []

        def confirmar_evento(self, evento_id):
            return None

    orden_falsa = OrdenCompraExternaDTO(
        oc_cod="OC-SUSTITUTA-01",
        proveedor_doc_tip=datos_obligacion["proveedor"].prv_doc_tip,
        proveedor_doc_num=datos_obligacion["proveedor"].prv_doc_num,
        moneda="PEN",
        importe_autorizado=Decimal("100.00"),
        estado_orden="APROBADA",
        condicion_pago_dias=30,
        origen="SUSTITUTO",
    )
    adaptador = AdaptadorComprasEnMemoria(orden_falsa)

    validar_facturacion_contra_oc(
        oc_cod="OC-SUSTITUTA-01",
        proveedor=datos_obligacion["proveedor"],
        moneda=datos_obligacion["moneda"],
        importe_nuevo=Decimal("100.00"),
        puerto_compras=adaptador,
    )

    with pytest.raises(ConflictoNegocio) as error:
        validar_facturacion_contra_oc(
            oc_cod="OC-SUSTITUTA-01",
            proveedor=datos_obligacion["proveedor"],
            moneda=datos_obligacion["moneda"],
            importe_nuevo=Decimal("100.01"),
            puerto_compras=adaptador,
        )
    assert error.value.codigo == "SALDO_OC_EXCEDIDO"


# ---------------------------------------------------------------------------
# Traductor anti-corrupción de eventos y proyecciones inmutables (T-18)
# ---------------------------------------------------------------------------

def test_traductor_anticorrupcion_normaliza_evento_registrado_y_aisla_payload():
    payload = {
        "evento_id": "  ev-reg-10  ",
        "tipo_evento": "compra.registrada",
        "empresa": " FSI-UNSA-01 ",
        "usuario": " comprador.erp ",
        "oc_cod": " OC-2026-10 ",
        "proveedor_doc_tip": " 6 ",
        "proveedor_doc_num": " 20123456789 ",
        "moneda": "PEN",
        "importe_autorizado": "250.50",
        "extra": {"detalle": "original"},
    }

    dto = traducir_evento_compra(payload)
    assert isinstance(dto, EventoCompraDTO)
    assert dto.evento_id == "ev-reg-10"
    assert dto.oc_cod == "OC-2026-10"
    assert dto.importe_autorizado == Decimal("250.50")

    payload["extra"]["detalle"] = "mutado"
    assert dto.payload_crudo["extra"]["detalle"] == "original"
    with pytest.raises(FrozenInstanceError):
        dto.oc_cod = "OTRA-OC"


def test_traductor_anticorrupcion_acepta_compra_anulada_y_rechaza_payload_invalido():
    anulada = traducir_evento_compra({
        "evento_id": "ev-anu-1",
        "tipo_evento": "compra.anulada",
        "empresa": "FSI-UNSA-01",
        "usuario": "comprador.erp",
        "oc_cod": "OC-2026-10",
        "proveedor_doc_tip": None,
        "proveedor_doc_num": None,
        "moneda": None,
        "importe_autorizado": None,
    })
    assert anulada.tipo_evento == "compra.anulada"
    assert anulada.importe_autorizado is None

    for invalido in (
        ["no-es-dict"],
        {"tipo_evento": "compra.otro"},
        {
            "evento_id": "ev-bad", "tipo_evento": "compra.registrada", "empresa": "E",
            "usuario": "U", "oc_cod": "OC", "proveedor_doc_tip": "6",
            "proveedor_doc_num": "20123456789", "moneda": "PEN", "importe_autorizado": 250.5,
        },
        {
            "evento_id": "ev-bad", "tipo_evento": "compra.registrada", "empresa": "E",
            "usuario": "U", "oc_cod": "OC", "proveedor_doc_tip": "6",
            "proveedor_doc_num": "20123456789", "moneda": "EUR", "importe_autorizado": "10.00",
        },
    ):
        with pytest.raises(ValidationError):
            traducir_evento_compra(invalido)


def test_proyecciones_externas_generan_dtos_inmutables_desacoplados_del_modelo(datos_obligacion):
    obligacion, _ = registrar_obligacion(
        datos={
            **datos_obligacion,
            "referencias_compra": [
                {"ref_tip": "RECEPCION", "ref_ext": "REC-77"},
                {"ref_tip": "OC", "ref_ext": "OC-EXT-77"},
            ],
        },
        actor="patrones.test",
    )

    activo = proyectar_para_control_activos(obligacion)
    contable = proyectar_para_motor_contable(obligacion)

    assert activo == ProyeccionActivoFijoDTO(
        obl_cod=obligacion.pk,
        proveedor_cod=obligacion.proveedor_id,
        moneda=obligacion.moneda_id,
        importe=Decimal("125.50"),
        estado=EstadoObligacion.REGISTRADA,
        referencias_compra=(("OC", "OC-EXT-77"), ("RECEPCION", "REC-77")),
    )
    assert contable == ProyeccionContableDTO(
        obl_cod=obligacion.pk,
        proveedor_cod=obligacion.proveedor_id,
        tipo_comprobante=obligacion.tipo_comprobante_id,
        serie="F001",
        numero="000-001",
        fecha_emision=obligacion.obl_fec_emi,
        fecha_vencimiento=obligacion.obl_fec_ven,
        moneda="PEN",
        importe=Decimal("125.50"),
        concepto="Insumos de oficina",
        estado=EstadoObligacion.REGISTRADA,
    )
    for proyeccion in (activo, contable):
        with pytest.raises(FrozenInstanceError):
            proyeccion.estado = EstadoObligacion.ANULADA
