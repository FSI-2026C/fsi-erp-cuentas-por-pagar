from datetime import timedelta
from decimal import Decimal

from django.db import models
from django.db.models import Case, Count, F, OuterRef, Q, Subquery, Sum, Value, When
from django.db.models.functions import Coalesce, Concat
from django.utils import timezone


ESTADOS_REGISTRO = [("A", "Activo"), ("I", "Inactivo"), ("*", "Reservado")]


class EstadoObligacion(models.TextChoices):
    REGISTRADA = "REGISTRADA", "Registrada"
    ANULADA = "ANULADA", "Anulada"


# ---------------------------------------------------------------------------
# Tablas referenciales (catálogos)
# ---------------------------------------------------------------------------

class TipoComprobante(models.Model):
    """F1Z_TIPO_COMPROBANTE — Tipos documentales que sustentan una obligación."""

    doc_tip_cod = models.CharField(
        "Código tipo comprobante", max_length=32, primary_key=True
    )
    doc_tip_des = models.CharField("Descripción tipo", max_length=200)
    doc_req_ser = models.BooleanField(
        "Requiere serie",
        default=True,
        help_text="Indica si este tipo documental exige serie en el comprobante.",
    )
    doc_tip_est_reg = models.CharField(
        "Estado de registro", max_length=1, choices=ESTADOS_REGISTRO
    )

    class Meta:
        db_table = "f1z_tipo_comprobante"
        verbose_name = "Tipo de comprobante"
        verbose_name_plural = "Tipos de comprobante"

    def __str__(self):
        return f"{self.doc_tip_cod} — {self.doc_tip_des}"


class Moneda(models.Model):
    """F1Z_MONEDA — Monedas utilizadas para registrar obligaciones."""

    mon_cod = models.CharField(
        "Código moneda", max_length=3, primary_key=True
    )
    mon_des = models.CharField("Descripción moneda", max_length=200)
    mon_est_reg = models.CharField(
        "Estado de registro", max_length=1, choices=ESTADOS_REGISTRO
    )

    class Meta:
        db_table = "f1z_moneda"
        verbose_name = "Moneda"
        verbose_name_plural = "Monedas"

    def __str__(self):
        return f"{self.mon_cod} — {self.mon_des}"


class MedioPago(models.Model):
    """F1Z_MEDIO_PAGO — Medios utilizados en el registro de pagos."""

    med_cod = models.CharField(
        "Código medio", max_length=32, primary_key=True
    )
    med_des = models.CharField("Descripción medio", max_length=200)
    med_est_reg = models.CharField(
        "Estado de registro", max_length=1, choices=ESTADOS_REGISTRO
    )

    class Meta:
        db_table = "f1z_medio_pago"
        verbose_name = "Medio de pago"
        verbose_name_plural = "Medios de pago"

    def __str__(self):
        return f"{self.med_cod} — {self.med_des}"


class Banco(models.Model):
    """F1Z_BANCO — Bancos asociados a los pagos por transferencia."""

    ban_cod = models.CharField(
        "Código banco", max_length=32, primary_key=True
    )
    ban_des = models.CharField("Descripción banco", max_length=200)
    ban_est_reg = models.CharField(
        "Estado de registro", max_length=1, choices=ESTADOS_REGISTRO
    )

    class Meta:
        db_table = "f1z_banco"
        verbose_name = "Banco"
        verbose_name_plural = "Bancos"

    def __str__(self):
        return f"{self.ban_cod} — {self.ban_des}"


# ---------------------------------------------------------------------------
# Tabla maestra
# ---------------------------------------------------------------------------

class Proveedor(models.Model):
    """F1M_PROVEEDOR — Proveedores vinculados a las obligaciones."""

    prv_cod = models.CharField(
        "Código de proveedor", max_length=64, primary_key=True
    )
    prv_doc_tip = models.CharField("Tipo de identidad", max_length=32)
    prv_doc_num = models.CharField("Número de identidad", max_length=64)
    prv_nom = models.CharField("Nombre de proveedor", max_length=200)
    prv_est_reg = models.CharField(
        "Estado del registro", max_length=1, choices=ESTADOS_REGISTRO
    )

    class Meta:
        db_table = "f1m_proveedor"
        verbose_name = "Proveedor"
        verbose_name_plural = "Proveedores"
        constraints = [
            models.UniqueConstraint(
                fields=["prv_doc_tip", "prv_doc_num"],
                name="uq_proveedor_identidad",
            )
        ]

    def __str__(self):
        return f"{self.prv_cod} — {self.prv_nom}"


# ---------------------------------------------------------------------------
# QuerySet y tablas transaccionales
# ---------------------------------------------------------------------------

class ObligacionQuerySet(models.QuerySet):
    """Consultas reutilizables y cálculo derivado de saldo para obligaciones."""

    ORDENES = (
        "-obl_reg_ins", "obl_fec_emi", "-obl_fec_emi", "obl_fec_ven",
        "-obl_fec_ven", "obl_imp", "-obl_imp",
    )

    def vigentes(self):
        return self.filter(obl_est=EstadoObligacion.REGISTRADA)

    def anuladas(self):
        return self.filter(obl_est=EstadoObligacion.ANULADA)

    def vencidas(self, fecha_corte=None):
        fecha = fecha_corte or timezone.localdate()
        return self.vigentes().filter(obl_fec_ven__lt=fecha)

    def por_token(self, token):
        if not token:
            return None
        return self.filter(obl_sol_cod=token).first()

    def filtrar(self, params):
        consulta = self
        busqueda = params.get("q", "").strip()
        if busqueda:
            # La subconsulta evita multiplicar los pagos por cada referencia coincidente.
            referencias = RefCompra.objects.filter(
                ref_ext__icontains=busqueda
            ).values("obligacion_id")
            consulta = consulta.alias(
                comprobante_texto=Case(
                    When(obl_doc_ser="", then=F("obl_doc_num")),
                    default=Concat("obl_doc_ser", Value("-"), "obl_doc_num"),
                ),
            ).filter(
                Q(obl_cod__icontains=busqueda)
                | Q(obl_doc_ser__icontains=busqueda)
                | Q(obl_doc_num__icontains=busqueda)
                | Q(comprobante_texto__icontains=busqueda)
                | Q(obl_con__icontains=busqueda)
                | Q(proveedor__prv_nom__icontains=busqueda)
                | Q(proveedor__prv_doc_num__icontains=busqueda)
                | Q(pk__in=referencias)
            ).distinct()

        campos = {
            "estado": "obl_est",
            "proveedor": "proveedor_id",
            "moneda": "moneda_id",
            "tipo_comprobante": "tipo_comprobante_id",
            "fecha_emision_desde": "obl_fec_emi__gte",
            "fecha_emision_hasta": "obl_fec_emi__lte",
            "fecha_vencimiento_desde": "obl_fec_ven__gte",
            "fecha_vencimiento_hasta": "obl_fec_ven__lte",
        }
        consulta = consulta.filter(**{
            campo: params[parametro]
            for parametro, campo in campos.items()
            if params.get(parametro)
        })
        vencimiento = params.get("vencimiento")
        if vencimiento == "VIGENTE":
            consulta = consulta.vigentes().filter(obl_fec_ven__gte=timezone.localdate())
        elif vencimiento == "VENCIDA":
            consulta = consulta.vencidas()
        elif vencimiento == "NO_APLICA":
            consulta = consulta.anuladas()

        estado_pago = params.get("estado_pago")
        pagos = {
            "PENDIENTE": Q(total_pagado__lte=0),
            "PARCIAL": Q(total_pagado__gt=0, total_pagado__lt=F("obl_imp")),
            "PAGADA": Q(total_pagado__gte=F("obl_imp")),
        }
        if estado_pago in pagos:
            consulta = consulta.vigentes().filter(pagos[estado_pago])
        elif estado_pago == "NO_APLICA":
            consulta = consulta.anuladas()

        orden = params.get("orden")
        return consulta.order_by(orden if orden in self.ORDENES else "-obl_reg_ins", "pk")

    def con_saldo(self):
        decimal_field = models.DecimalField(max_digits=14, decimal_places=2)
        pagado = Coalesce(
            Sum("pagos__pag_imp", filter=Q(pagos__reverso__isnull=True)),
            Value(Decimal("0.00")),
            output_field=decimal_field,
        )
        return self.annotate(total_pagado=pagado).annotate(
            saldo=Case(
                When(obl_est=EstadoObligacion.ANULADA, then=Value(Decimal("0.00"))),
                default=F("obl_imp") - F("total_pagado"),
                output_field=decimal_field,
            )
        )

    def resumen_operativo(self, fecha_corte=None) -> dict:
        """Agrega KPIs, distribución y próximos vencimientos en PostgreSQL sin multiplicar filas por pagos."""
        hoy = fecha_corte or timezone.localdate()
        limite_proxima = hoy + timedelta(days=7)
        cero = Decimal("0.00")
        decimal_sum = models.DecimalField(max_digits=18, decimal_places=2)

        pago_model = self.model.pagos.rel.related_model
        pagos_subquery = (
            pago_model.objects.filter(obligacion=OuterRef("pk"), reverso__isnull=True)
            .values("obligacion")
            .annotate(total=Sum("pag_imp"))
            .values("total")[:1]
        )
        base = self.annotate(
            pagado_sq=Coalesce(Subquery(pagos_subquery, output_field=decimal_sum), Value(cero)),
        ).annotate(
            saldo_op=Case(
                When(obl_est=EstadoObligacion.ANULADA, then=Value(cero)),
                default=F("obl_imp") - F("pagado_sq"),
                output_field=decimal_sum,
            ),
        )

        vigente_q = Q(obl_est=EstadoObligacion.REGISTRADA)
        pendiente_q = vigente_q & Q(saldo_op__gt=cero)

        conteos = base.aggregate(
            total_registradas=Count("pk", filter=vigente_q),
            pendientes_pago=Count("pk", filter=pendiente_q),
            vencidas=Count("pk", filter=vigente_q & Q(obl_fec_ven__lt=hoy)),
            por_vencer_7d=Count(
                "pk",
                filter=pendiente_q & Q(obl_fec_ven__gte=hoy, obl_fec_ven__lte=limite_proxima),
            ),
            pagadas=Count("pk", filter=vigente_q & Q(saldo_op__lte=cero)),
            anuladas=Count("pk", filter=Q(obl_est=EstadoObligacion.ANULADA)),
        )

        monedas_desc = {"PEN": "Sol", "USD": "Dólar estadounidense"}
        for moneda in Moneda.objects.filter(pk__in=("PEN", "USD")):
            monedas_desc[moneda.pk] = moneda.mon_des

        filas_moneda = {
            fila["moneda_id"]: fila
            for fila in base.filter(vigente_q, moneda_id__in=("PEN", "USD"))
            .values("moneda_id")
            .annotate(
                total_registrado=Coalesce(Sum("obl_imp"), Value(cero), output_field=decimal_sum),
                saldo_por_pagar=Coalesce(
                    Sum("saldo_op", filter=Q(saldo_op__gt=cero)), Value(cero), output_field=decimal_sum,
                ),
                saldo_vencido=Coalesce(
                    Sum("saldo_op", filter=Q(saldo_op__gt=cero, obl_fec_ven__lt=hoy)),
                    Value(cero), output_field=decimal_sum,
                ),
                cantidad_pendientes=Count("pk", filter=Q(saldo_op__gt=cero)),
            )
        }

        filas_estado = {
            fila["categoria_resumen"]: fila
            for fila in base.annotate(
                categoria_resumen=Case(
                    When(obl_est=EstadoObligacion.ANULADA, then=Value("ANULADA")),
                    When(saldo_op__lte=cero, then=Value("PAGADA")),
                    When(obl_fec_ven__lt=hoy, then=Value("VENCIDA")),
                    When(obl_fec_ven__lte=limite_proxima, then=Value("PROXIMA")),
                    default=Value("VIGENTE"),
                    output_field=models.CharField(),
                )
            )
            .values("categoria_resumen")
            .annotate(
                cantidad=Count("pk"),
                saldo_pen=Coalesce(
                    Sum("saldo_op", filter=Q(saldo_op__gt=cero, moneda_id="PEN")),
                    Value(cero), output_field=decimal_sum,
                ),
                saldo_usd=Coalesce(
                    Sum("saldo_op", filter=Q(saldo_op__gt=cero, moneda_id="USD")),
                    Value(cero), output_field=decimal_sum,
                ),
            )
        }

        filas_proveedor = list(
            base.filter(pendiente_q)
            .values("proveedor_id", "proveedor__prv_nom")
            .annotate(
                cantidad=Count("pk"),
                saldo_pen=Coalesce(Sum("saldo_op", filter=Q(moneda_id="PEN")), Value(cero), output_field=decimal_sum),
                saldo_usd=Coalesce(Sum("saldo_op", filter=Q(moneda_id="USD")), Value(cero), output_field=decimal_sum),
            )
            .annotate(orden_total=F("saldo_pen") + F("saldo_usd"))
            .order_by("-orden_total", "-cantidad", "proveedor_id")[:6]
        )

        alertas = [
            {
                "obl_cod": item.obl_cod,
                "comprobante": f"{item.obl_doc_ser}-{item.obl_doc_num}" if item.obl_doc_ser else item.obl_doc_num,
                "prv_nom": item.proveedor.prv_nom,
                "obl_fec_ven": item.obl_fec_ven,
                "moneda": item.moneda_id,
                "saldo": format(Decimal(item.saldo_op), ".2f"),
                "condicion_vencimiento": "VENCIDA" if item.obl_fec_ven < hoy else "VIGENTE",
                "dias_restantes": (item.obl_fec_ven - hoy).days,
            }
            for item in base.filter(pendiente_q).select_related("proveedor").order_by("obl_fec_ven", "obl_cod")[:5]
        ]

        categorias = (
            ("VENCIDA", "Vencidas"),
            ("PROXIMA", "Próximas (<= 7d)"),
            ("VIGENTE", "Vigentes al día"),
            ("PAGADA", "Pagadas"),
            ("ANULADA", "Anuladas"),
        )
        return {
            "fecha_corte": hoy,
            "conteos": conteos,
            "saldos_por_moneda": [
                {
                    "moneda": codigo,
                    "mon_des": monedas_desc[codigo],
                    "total_registrado": format(filas_moneda.get(codigo, {}).get("total_registrado", cero), ".2f"),
                    "saldo_por_pagar": format(filas_moneda.get(codigo, {}).get("saldo_por_pagar", cero), ".2f"),
                    "saldo_vencido": format(filas_moneda.get(codigo, {}).get("saldo_vencido", cero), ".2f"),
                    "cantidad_pendientes": filas_moneda.get(codigo, {}).get("cantidad_pendientes", 0),
                }
                for codigo in ("PEN", "USD")
            ],
            "por_estado": [
                {
                    "clave": clave,
                    "etiqueta": etiqueta,
                    "cantidad": filas_estado.get(clave, {}).get("cantidad", 0),
                    "saldo_pen": format(filas_estado.get(clave, {}).get("saldo_pen", cero), ".2f"),
                    "saldo_usd": format(filas_estado.get(clave, {}).get("saldo_usd", cero), ".2f"),
                }
                for clave, etiqueta in categorias
            ],
            "por_proveedor": [
                {
                    "prv_cod": item["proveedor_id"],
                    "prv_nom": item["proveedor__prv_nom"],
                    "cantidad": item["cantidad"],
                    "saldo_pen": format(item["saldo_pen"], ".2f"),
                    "saldo_usd": format(item["saldo_usd"], ".2f"),
                }
                for item in filas_proveedor
            ],
            "alertas_vencimiento": alertas,
        }


class Obligacion(models.Model):
    obl_cod = models.CharField(
        "Código obligación", max_length=64, primary_key=True
    )
    obl_sol_cod = models.CharField(
        "Token de alta", max_length=64, unique=True,
        help_text="Idempotencia: reenviar el mismo token no crea una nueva obligación.",
    )
    proveedor = models.ForeignKey(
        Proveedor, on_delete=models.PROTECT,
        db_column="prv_cod", verbose_name="Proveedor",
    )
    tipo_comprobante = models.ForeignKey(
        TipoComprobante, on_delete=models.PROTECT,
        db_column="doc_tip_cod", verbose_name="Tipo de comprobante",
    )
    obl_doc_ser = models.CharField(
        "Serie comprobante", max_length=64, blank=True, default="",
        help_text="Vacío si el tipo de comprobante no requiere serie.",
    )
    obl_doc_num = models.CharField("Número comprobante", max_length=64)
    obl_fec_emi = models.DateField("Fecha de emisión")
    obl_fec_ven = models.DateField("Fecha de vencimiento")
    moneda = models.ForeignKey(
        Moneda, on_delete=models.PROTECT,
        db_column="mon_cod", verbose_name="Moneda",
    )
    obl_imp = models.DecimalField(
        "Importe obligación", max_digits=14, decimal_places=2,
    )
    obl_con = models.CharField(
        "Concepto", max_length=500, blank=True, default="",
        help_text="Descripción o glosa comercial opcional de la obligación.",
    )
    obl_est = models.CharField(
        "Estado", max_length=16,
        choices=EstadoObligacion.choices,
        default=EstadoObligacion.REGISTRADA,
    )
    obl_anu_mot = models.CharField(
        "Motivo de anulación", max_length=500, blank=True, default="",
    )
    obl_anu_ins = models.DateTimeField(
        "Instante de anulación", null=True, blank=True,
    )
    obl_anu_act = models.CharField(
        "Actor de anulación", max_length=128, blank=True, default="",
    )
    obl_reg_ins = models.DateTimeField(
        "Instante de registro", auto_now_add=True,
        help_text="Generado por el servidor al registrar la obligación.",
    )
    obl_reg_act = models.CharField(
        "Actor del registro", max_length=128,
        help_text="Identificador del usuario o servicio que registró la obligación.",
    )

    objects = ObligacionQuerySet.as_manager()

    class Meta:
        db_table = "f1t_obligacion"
        verbose_name = "Obligación"
        verbose_name_plural = "Obligaciones"
        constraints = [
            models.UniqueConstraint(
                fields=["proveedor", "tipo_comprobante", "obl_doc_ser", "obl_doc_num"],
                condition=models.Q(obl_est=EstadoObligacion.REGISTRADA),
                name="uq_obligacion_comprobante_vigente",
            ),
            models.CheckConstraint(
                condition=models.Q(obl_imp__gt=0),
                name="ck_obligacion_importe_positivo",
            ),
            models.CheckConstraint(
                condition=models.Q(obl_fec_ven__gte=models.F("obl_fec_emi")),
                name="ck_obligacion_vencimiento_valido",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    obl_est__in=[EstadoObligacion.REGISTRADA, EstadoObligacion.ANULADA]
                ),
                name="ck_obligacion_estado_valido",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        obl_est=EstadoObligacion.REGISTRADA,
                        obl_anu_mot="",
                        obl_anu_ins__isnull=True,
                        obl_anu_act="",
                    )
                    | (
                        models.Q(
                            obl_est=EstadoObligacion.ANULADA,
                            obl_anu_ins__isnull=False,
                        )
                        & ~models.Q(obl_anu_mot="")
                        & ~models.Q(obl_anu_act="")
                    )
                ),
                name="ck_obligacion_anulacion_coherente",
            ),
        ]

    @property
    def condicion_vencimiento(self) -> str:
        if self.obl_est == EstadoObligacion.ANULADA:
            return "NO_APLICA"
        if self.obl_fec_ven < timezone.localdate():
            return "VENCIDA"
        return "VIGENTE"

    def calcular_total_pagado(self) -> Decimal:
        if hasattr(self, "total_pagado") and self.total_pagado is not None:
            return Decimal(self.total_pagado)
        resultado = self.pagos.filter(reverso__isnull=True).aggregate(
            total=Coalesce(
                Sum("pag_imp"),
                Value(Decimal("0.00")),
                output_field=models.DecimalField(max_digits=14, decimal_places=2),
            )
        )
        return Decimal(resultado["total"])

    @property
    def saldo_calculado(self) -> Decimal:
        if self.obl_est == EstadoObligacion.ANULADA:
            return Decimal("0.00")
        if hasattr(self, "saldo") and self.saldo is not None:
            return Decimal(self.saldo)
        return Decimal(self.obl_imp) - self.calcular_total_pagado()

    @property
    def estado_pago(self) -> str:
        if self.obl_est == EstadoObligacion.ANULADA:
            return "NO_APLICA"
        pagado = self.calcular_total_pagado()
        if pagado <= Decimal("0.00"):
            return "PENDIENTE"
        if pagado < Decimal(self.obl_imp):
            return "PARCIAL"
        return "PAGADA"

    def __str__(self):
        serie = f"{self.obl_doc_ser}-" if self.obl_doc_ser else ""
        return f"{self.obl_cod} — {self.proveedor_id} / {self.tipo_comprobante_id} {serie}{self.obl_doc_num}"


class Pago(models.Model):
    pag_cod = models.CharField(
        "Código pago", max_length=64, primary_key=True
    )
    pag_sol_cod = models.CharField(
        "Token de pago", max_length=64, unique=True,
        help_text="Idempotencia: una misma solicitud confirmada no produce pagos duplicados.",
    )
    obligacion = models.ForeignKey(
        Obligacion, on_delete=models.PROTECT,
        db_column="obl_cod", verbose_name="Obligación destino",
        related_name="pagos",
    )
    pag_fec = models.DateField("Fecha de pago")
    pag_imp = models.DecimalField(
        "Importe pago", max_digits=14, decimal_places=2,
    )
    medio_pago = models.ForeignKey(
        MedioPago, on_delete=models.PROTECT,
        db_column="med_cod", verbose_name="Medio de pago",
    )
    banco = models.ForeignKey(
        Banco, on_delete=models.PROTECT,
        db_column="ban_cod", verbose_name="Banco referencial",
        null=True, blank=True,
        help_text="Vacío en efectivo; requerido en transferencia.",
    )
    pag_ref_ban = models.CharField(
        "Referencia bancaria", max_length=128, blank=True, default="",
        help_text="Requerida en transferencias; vacía en efectivo.",
    )
    pag_reg_ins = models.DateTimeField(
        "Instante registro pago", auto_now_add=True,
    )
    pag_reg_act = models.CharField("Actor del pago", max_length=128)

    class Meta:
        db_table = "f1t_pago"
        verbose_name = "Pago"
        verbose_name_plural = "Pagos"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(pag_imp__gt=0),
                name="ck_pago_importe_positivo",
            ),
        ]

    def __str__(self):
        return f"{self.pag_cod} — {self.obligacion_id}"


class ReversoPago(models.Model):
    pago = models.OneToOneField(
        Pago, on_delete=models.PROTECT,
        primary_key=True, db_column="pag_cod",
        verbose_name="Pago revertido",
        related_name="reverso",
    )
    rev_sol_cod = models.CharField(
        "Token de reverso", max_length=64, unique=True,
        help_text="Idempotencia: repetir el reverso de la misma solicitud no duplica su efecto.",
    )
    rev_mot = models.CharField("Motivo reversión", max_length=500)
    rev_reg_ins = models.DateTimeField(
        "Instante reversión", auto_now_add=True,
    )
    rev_reg_act = models.CharField("Actor reversión", max_length=128)

    class Meta:
        db_table = "f1t_reverso_pago"
        verbose_name = "Reverso de pago"
        verbose_name_plural = "Reversos de pago"

    def __str__(self):
        return f"Reverso de {self.pago_id}"


class RefCompra(models.Model):
    TIPO_RECURSO_CHOICES = [
        ("OC", "Orden de compra"),
        ("OC_LINEA", "Línea de orden de compra"),
        ("RECEPCION", "Recepción"),
        ("RECEPCION_LINEA", "Línea de recepción"),
        ("CONFORMIDAD", "Conformidad"),
    ]

    obligacion = models.ForeignKey(
        Obligacion, on_delete=models.PROTECT,
        db_column="obl_cod", verbose_name="Obligación vinculada",
        related_name="referencias_compra",
    )
    ref_tip = models.CharField(
        "Tipo de recurso", max_length=32, choices=TIPO_RECURSO_CHOICES,
    )
    ref_ext = models.CharField(
        "Identificador externo", max_length=128,
        help_text="ID opaco y estable del recurso en Compras; sin FK física.",
    )

    class Meta:
        db_table = "f1t_ref_compra"
        verbose_name = "Referencia a Compras"
        verbose_name_plural = "Referencias a Compras"
        indexes = [models.Index(fields=["ref_tip", "ref_ext"], name="ix_ref_compra_tipo_ext")]
        constraints = [
            models.UniqueConstraint(
                fields=["obligacion", "ref_tip", "ref_ext"],
                name="uq_ref_compra_pk",
            ),
        ]

    def __str__(self):
        return f"{self.obligacion_id} / {self.ref_tip} / {self.ref_ext}"


class HuellaAltaObligacion(models.Model):
    """Datos originales del alta para verificar reenvíos tras una modificación."""

    obligacion = models.OneToOneField(
        Obligacion, on_delete=models.CASCADE, primary_key=True,
        db_column="obl_cod", related_name="huella_alta",
    )
    datos = models.JSONField()

    class Meta:
        db_table = "f1t_huella_alta_obligacion"


class RegistroEventoIntegracion(models.Model):
    """Recepción y estado referencial de Compras observado por Cuentas por Pagar."""

    evento_id = models.CharField(max_length=128, unique=True)
    empresa = models.CharField(max_length=128)
    usuario = models.CharField(max_length=128)
    oc_cod = models.CharField(max_length=128)
    estado_orden = models.CharField(max_length=8)
    proveedor_doc_tip = models.CharField(max_length=32, null=True)
    proveedor_doc_num = models.CharField(max_length=64, null=True)
    moneda = models.CharField(max_length=3, null=True)
    importe_autorizado = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    procesado_por = models.CharField(max_length=128)
    procesado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "f1t_evento_integracion"
        indexes = [
            models.Index(fields=["empresa", "oc_cod", "-id"], name="ix_evento_compra_empresa_oc"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(estado_orden="ANULADA") | models.Q(
                    estado_orden="APROBADA",
                    proveedor_doc_tip__isnull=False,
                    proveedor_doc_num__isnull=False,
                    moneda__isnull=False,
                    importe_autorizado__isnull=False,
                ),
                name="ck_evento_compra_estado_datos",
            ),
        ]
