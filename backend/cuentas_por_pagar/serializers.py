from decimal import Decimal

from rest_framework import serializers

from . import services
from .models import (
    ESTADOS_REGISTRO,
    Banco,
    EstadoObligacion,
    MedioPago,
    Moneda,
    Obligacion,
    ObligacionQuerySet,
    Proveedor,
    RefCompra,
    TipoComprobante,
)
from .normalizadores import normalizar_documento_identidad, normalizar_numero, normalizar_serie

CONDICIONES_VENCIMIENTO = ("VIGENTE", "VENCIDA", "NO_APLICA")
ESTADOS_PAGO = ("PENDIENTE", "PARCIAL", "PAGADA", "NO_APLICA")
ACTOR_PREDETERMINADO = "operador.cxp"


class TipoComprobanteSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoComprobante
        fields = ("doc_tip_cod", "doc_tip_des", "doc_req_ser", "doc_tip_est_reg")


class MonedaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Moneda
        fields = ("mon_cod", "mon_des", "mon_est_reg")


class MedioPagoSerializer(serializers.ModelSerializer):
    class Meta:
        model = MedioPago
        fields = ("med_cod", "med_des", "med_est_reg")


class BancoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Banco
        fields = ("ban_cod", "ban_des", "ban_est_reg")


class ProveedorSerializer(serializers.ModelSerializer):
    prv_cod = serializers.CharField(max_length=64, required=False)

    class Meta:
        model = Proveedor
        fields = ("prv_cod", "prv_doc_tip", "prv_doc_num", "prv_nom", "prv_est_reg")
        validators = []  # La identidad duplicada se expresa como conflicto de negocio.

    def validate_prv_doc_num(self, valor):
        return normalizar_documento_identidad(valor)

    def validate(self, attrs):
        tipo = attrs.get("prv_doc_tip", getattr(self.instance, "prv_doc_tip", ""))
        numero = attrs.get("prv_doc_num", getattr(self.instance, "prv_doc_num", ""))
        services.validar_datos_proveedor(
            tipo, numero,
            attrs.get("prv_nom", getattr(self.instance, "prv_nom", "")),
            attrs.get("prv_est_reg", getattr(self.instance, "prv_est_reg", "")),
        )
        services.verificar_identidad_proveedor(tipo, numero, excluir=getattr(self.instance, "pk", None))
        return attrs

    def create(self, validated_data):
        return services.registrar_proveedor(datos=validated_data)

    def update(self, instance, validated_data):
        return services.actualizar_proveedor(proveedor=instance, datos=validated_data)


