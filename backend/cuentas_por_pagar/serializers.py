from decimal import Decimal

from rest_framework import serializers

from . import services
from .integraciones.contratos import PATRON_IMPORTE_AUTORIZADO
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


class TipoComprobanteDetalleSerializer(TipoComprobanteSerializer):
    class Meta(TipoComprobanteSerializer.Meta):
        fields = ("doc_tip_cod", "doc_tip_des", "doc_req_ser")


class MonedaDetalleSerializer(MonedaSerializer):
    class Meta(MonedaSerializer.Meta):
        fields = ("mon_cod", "mon_des")


class RefCompraSerializer(serializers.ModelSerializer):
    class Meta:
        model = RefCompra
        fields = ("ref_tip", "ref_ext")


class ObligacionReadSerializer(serializers.ModelSerializer):
    proveedor_detalle = ProveedorSerializer(source="proveedor", read_only=True)
    tipo_comprobante_detalle = TipoComprobanteDetalleSerializer(
        source="tipo_comprobante", read_only=True,
    )
    moneda_detalle = MonedaDetalleSerializer(source="moneda", read_only=True)
    obl_imp = serializers.DecimalField(
        max_digits=14, decimal_places=2, coerce_to_string=True, read_only=True,
    )
    condicion_vencimiento = serializers.ChoiceField(
        choices=CONDICIONES_VENCIMIENTO, read_only=True,
    )
    estado_pago = serializers.ChoiceField(choices=ESTADOS_PAGO, read_only=True)
    total_pagado = serializers.DecimalField(
        source="calcular_total_pagado", max_digits=None, decimal_places=2,
        coerce_to_string=True, read_only=True,
    )
    saldo = serializers.DecimalField(
        source="saldo_calculado", max_digits=None, decimal_places=2,
        coerce_to_string=True, read_only=True,
    )
    referencias_compra = RefCompraSerializer(many=True, read_only=True)
    referencia_compra_oc = serializers.SerializerMethodField()

    def get_referencia_compra_oc(self, obj) -> str:
        return next((ref.ref_ext for ref in obj.referencias_compra.all() if ref.ref_tip == "OC"), "")

    class Meta:
        model = Obligacion
        fields = (
            "obl_cod", "obl_sol_cod", "proveedor", "proveedor_detalle", "tipo_comprobante",
            "tipo_comprobante_detalle", "obl_doc_ser", "obl_doc_num", "obl_fec_emi",
            "obl_fec_ven", "moneda", "moneda_detalle", "obl_imp", "obl_con", "obl_est",
            "condicion_vencimiento", "estado_pago", "total_pagado", "saldo",
            "referencias_compra", "referencia_compra_oc", "obl_anu_mot", "obl_anu_ins",
            "obl_anu_act", "obl_reg_ins", "obl_reg_act",
        )
        read_only_fields = fields


class ObligacionEscrituraSerializer(serializers.Serializer):
    tipo_comprobante = serializers.PrimaryKeyRelatedField(queryset=TipoComprobante.objects.all())
    obl_doc_ser = serializers.CharField(max_length=64, required=False, allow_blank=True)
    obl_doc_num = serializers.CharField(max_length=64)
    obl_fec_emi = serializers.DateField()
    obl_fec_ven = serializers.DateField()
    obl_con = serializers.CharField(max_length=500, required=False, allow_blank=True)
    referencias_compra = RefCompraSerializer(
        many=True, required=False, help_text="Lista completa de referencias. Tiene prioridad si se envían ambos formatos.",
    )
    referencia_compra_oc = serializers.CharField(
        max_length=128, required=False, allow_blank=True,
        help_text="Forma abreviada para una sola OC. Vacía equivale a una lista vacía.",
    )

    def validate_obl_doc_ser(self, valor):
        serie = normalizar_serie(valor)
        if len(serie) > 64:
            raise serializers.ValidationError("La serie normalizada admite hasta 64 caracteres.")
        return serie

    def validate_obl_doc_num(self, valor):
        return normalizar_numero(valor)


class ObligacionCreateSerializer(ObligacionEscrituraSerializer):
    obl_cod = serializers.CharField(max_length=64, required=False)
    obl_sol_cod = serializers.CharField(
        max_length=64, required=False,
        help_text="Obligatoria en el cuerpo o en la cabecera Idempotency-Key.",
    )
    proveedor = serializers.PrimaryKeyRelatedField(queryset=Proveedor.objects.all())
    moneda = serializers.PrimaryKeyRelatedField(queryset=Moneda.objects.all())
    obl_imp = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=Decimal("0.01"), coerce_to_string=True,
    )
    obl_reg_act = serializers.CharField(max_length=128, default=ACTOR_PREDETERMINADO)

    def validate(self, attrs):
        request = self.context.get("request")
        encabezado = request.headers.get("Idempotency-Key", "").strip() if request else ""
        cuerpo = attrs.get("obl_sol_cod")
        if encabezado and cuerpo and encabezado != cuerpo:
            raise serializers.ValidationError({
                "obl_sol_cod": ["El cuerpo y la cabecera Idempotency-Key deben coincidir."],
            })
        token = cuerpo or encabezado
        if not token or len(token) > 64:
            raise serializers.ValidationError({
                "obl_sol_cod": ["Indique una clave de 1 a 64 caracteres en el cuerpo o la cabecera."],
            })
        attrs["obl_sol_cod"] = token
        if not Obligacion.objects.filter(obl_sol_cod=token).exists():
            services.validar_alta_obligacion(attrs)
        return attrs


class ObligacionUpdateSerializer(ObligacionEscrituraSerializer):
    tipo_comprobante = serializers.PrimaryKeyRelatedField(
        queryset=TipoComprobante.objects.all(), required=False,
    )
    obl_doc_num = serializers.CharField(max_length=64, required=False)
    obl_fec_emi = serializers.DateField(required=False)
    obl_fec_ven = serializers.DateField(required=False)
    proveedor = serializers.PrimaryKeyRelatedField(
        queryset=Proveedor.objects.all(), required=False,
        help_text="Campo inmutable. Si se incluye, debe coincidir con el proveedor registrado.",
    )
    moneda = serializers.PrimaryKeyRelatedField(
        queryset=Moneda.objects.all(), required=False,
        help_text="Campo inmutable. Si se incluye, debe coincidir con la moneda registrada.",
    )
    obl_imp = serializers.DecimalField(
        max_digits=14, decimal_places=2, coerce_to_string=True, required=False,
        help_text="Campo inmutable. Si se incluye, debe coincidir con el importe registrado.",
    )

    def validate(self, attrs):
        services.validar_modificacion_obligacion(self.instance, attrs)
        return attrs

    def update(self, instance, validated_data):
        return services.modificar_obligacion(obligacion=instance, datos=validated_data)


class AnularObligacionSerializer(serializers.Serializer):
    motivo = serializers.CharField(min_length=10, max_length=500)
    actor = serializers.CharField(max_length=128, default=ACTOR_PREDETERMINADO)


class FiltrosObligacionSerializer(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True)
    estado = serializers.ChoiceField(choices=EstadoObligacion.choices, required=False)
    vencimiento = serializers.ChoiceField(choices=CONDICIONES_VENCIMIENTO, required=False)
    estado_pago = serializers.ChoiceField(choices=ESTADOS_PAGO, required=False)
    proveedor = serializers.CharField(required=False, max_length=64)
    moneda = serializers.CharField(required=False, max_length=3)
    tipo_comprobante = serializers.CharField(required=False, max_length=32)
    fecha_emision_desde = serializers.DateField(required=False)
    fecha_emision_hasta = serializers.DateField(required=False)
    fecha_vencimiento_desde = serializers.DateField(required=False)
    fecha_vencimiento_hasta = serializers.DateField(required=False)
    orden = serializers.ChoiceField(choices=ObligacionQuerySet.ORDENES, required=False)

    def validate(self, attrs):
        for intervalo in ("emision", "vencimiento"):
            desde = attrs.get(f"fecha_{intervalo}_desde")
            hasta = attrs.get(f"fecha_{intervalo}_hasta")
            if desde and hasta and desde > hasta:
                raise serializers.ValidationError({
                    f"fecha_{intervalo}_hasta": ["El fin del intervalo no puede preceder al inicio."],
                })
        return attrs


class FiltrosProveedorSerializer(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True)
    estado = serializers.ChoiceField(choices=ESTADOS_REGISTRO, required=False)


class FiltrosCatalogoSerializer(serializers.Serializer):
    solo_activos = serializers.BooleanField(default=True)


class ErrorRespuestaSerializer(serializers.Serializer):
    codigo = serializers.CharField()
    mensaje = serializers.CharField()
    errores = serializers.DictField()


class EventoCompraEntradaSerializer(serializers.Serializer):
    evento_id = serializers.CharField(max_length=128)
    empresa = serializers.CharField(max_length=128)
    usuario = serializers.CharField(max_length=128)
    oc_cod = serializers.CharField(max_length=128)


class CompraRegistradaSerializer(EventoCompraEntradaSerializer):
    tipo_evento = serializers.ChoiceField(choices=["compra.registrada"])
    proveedor_doc_tip = serializers.CharField(max_length=32)
    proveedor_doc_num = serializers.CharField(max_length=64)
    moneda = serializers.ChoiceField(choices=["PEN", "USD"])
    importe_autorizado = serializers.RegexField(regex=PATRON_IMPORTE_AUTORIZADO)


class CompraAnuladaSerializer(EventoCompraEntradaSerializer):
    tipo_evento = serializers.ChoiceField(choices=["compra.anulada"])
    proveedor_doc_tip = serializers.CharField(max_length=32, required=False, allow_null=True)
    proveedor_doc_num = serializers.CharField(max_length=64, required=False, allow_null=True)
    moneda = serializers.ChoiceField(choices=["PEN", "USD"], required=False, allow_null=True)
    importe_autorizado = serializers.RegexField(
        regex=PATRON_IMPORTE_AUTORIZADO, required=False, allow_null=True,
    )


class ResultadoEventoCompraSerializer(serializers.Serializer):
    evento_id = serializers.CharField(max_length=128)
    procesado_previamente = serializers.BooleanField()


class SaludSerializer(serializers.Serializer):
    estado = serializers.CharField()
    modulo = serializers.CharField()
    version = serializers.CharField()
    base_datos = serializers.CharField()
    integracion_compras_modo = serializers.CharField()


class ConteosResumenSerializer(serializers.Serializer):
    total_registradas = serializers.IntegerField()
    pendientes_pago = serializers.IntegerField()
    vencidas = serializers.IntegerField()
    por_vencer_7d = serializers.IntegerField()
    pagadas = serializers.IntegerField()
    anuladas = serializers.IntegerField()


class SaldoMonedaResumenSerializer(serializers.Serializer):
    moneda = serializers.CharField()
    mon_des = serializers.CharField()
    total_registrado = serializers.CharField()
    saldo_por_pagar = serializers.CharField()
    saldo_vencido = serializers.CharField()
    cantidad_pendientes = serializers.IntegerField()


class DistribucionEstadoResumenSerializer(serializers.Serializer):
    clave = serializers.CharField()
    etiqueta = serializers.CharField()
    cantidad = serializers.IntegerField()
    saldo_pen = serializers.CharField()
    saldo_usd = serializers.CharField()


class DistribucionProveedorResumenSerializer(serializers.Serializer):
    prv_cod = serializers.CharField()
    prv_nom = serializers.CharField()
    cantidad = serializers.IntegerField()
    saldo_pen = serializers.CharField()
    saldo_usd = serializers.CharField()


class AlertaVencimientoResumenSerializer(serializers.Serializer):
    obl_cod = serializers.CharField()
    comprobante = serializers.CharField()
    prv_nom = serializers.CharField()
    obl_fec_ven = serializers.DateField()
    moneda = serializers.CharField()
    saldo = serializers.CharField()
    condicion_vencimiento = serializers.ChoiceField(choices=["VIGENTE", "VENCIDA"])
    dias_restantes = serializers.IntegerField()


class ResumenObligacionesSerializer(serializers.Serializer):
    fecha_corte = serializers.DateField()
    conteos = ConteosResumenSerializer()
    saldos_por_moneda = SaldoMonedaResumenSerializer(many=True)
    por_estado = DistribucionEstadoResumenSerializer(many=True)
    por_proveedor = DistribucionProveedorResumenSerializer(many=True)
    alertas_vencimiento = AlertaVencimientoResumenSerializer(many=True)
