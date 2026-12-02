from django.conf import settings
from django.db import DatabaseError, connection
from django.db.models import Prefetch, Q
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import generics, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .exceptions import ErrorNegocio
from .models import Banco, MedioPago, Moneda, Obligacion, Proveedor, RefCompra, TipoComprobante
from .pagination import ObligacionPagination
from .serializers import (
    AnularObligacionSerializer,
    BancoSerializer,
    ErrorRespuestaSerializer,
    FiltrosCatalogoSerializer,
    FiltrosObligacionSerializer,
    FiltrosProveedorSerializer,
    MedioPagoSerializer,
    MonedaSerializer,
    ObligacionCreateSerializer,
    ObligacionReadSerializer,
    ObligacionUpdateSerializer,
    ProveedorSerializer,
    SaludSerializer,
    TipoComprobanteSerializer,
)

ERROR = ErrorRespuestaSerializer
RESPUESTAS_OBLIGACION = {200: ObligacionReadSerializer, 400: ERROR, 404: ERROR, 409: ERROR}
RESPUESTAS_PROVEEDOR = {200: ProveedorSerializer, 400: ERROR, 404: ERROR, 409: ERROR}


class BaseDatosNoDisponible(ErrorNegocio):
    status_code = 503
    codigo = "BASE_DATOS_NO_DISPONIBLE"
    mensaje = "No fue posible consultar PostgreSQL."


class SaludAPIView(APIView):
    @extend_schema(
        tags=["Salud"], summary="Verificar la conexión con PostgreSQL",
        responses={200: SaludSerializer, 503: ERROR},
    )
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except DatabaseError as exc:
            raise BaseDatosNoDisponible() from exc
        return Response({
            "estado": "ok",
            "modulo": "cuentas-por-pagar",
            "version": settings.SPECTACULAR_SETTINGS["VERSION"],
            "base_datos": "conectada",
            "integracion_compras_modo": settings.INTEGRACION_COMPRAS_MODO,
        })


class CatalogoAPIView(generics.ListAPIView):
    campo_estado = None

    def get_queryset(self):
        filtros = FiltrosCatalogoSerializer(data=self.request.query_params.dict())
        filtros.is_valid(raise_exception=True)
        consulta = super().get_queryset()
        if filtros.validated_data["solo_activos"]:
            consulta = consulta.filter(**{self.campo_estado: "A"})
        return consulta.order_by("pk")


@extend_schema_view(get=extend_schema(
    tags=["Catálogos"], summary="Listar tipos de comprobante",
    parameters=[FiltrosCatalogoSerializer], responses={200: TipoComprobanteSerializer(many=True), 400: ERROR},
))
class TipoComprobanteAPIView(CatalogoAPIView):
    queryset = TipoComprobante.objects.all()
    serializer_class = TipoComprobanteSerializer
    campo_estado = "doc_tip_est_reg"


@extend_schema_view(get=extend_schema(
    tags=["Catálogos"], summary="Listar monedas",
    parameters=[FiltrosCatalogoSerializer], responses={200: MonedaSerializer(many=True), 400: ERROR},
))
class MonedaAPIView(CatalogoAPIView):
    queryset = Moneda.objects.all()
    serializer_class = MonedaSerializer
    campo_estado = "mon_est_reg"


@extend_schema_view(get=extend_schema(
    tags=["Catálogos"], summary="Listar medios de pago",
    parameters=[FiltrosCatalogoSerializer], responses={200: MedioPagoSerializer(many=True), 400: ERROR},
))
class MedioPagoAPIView(CatalogoAPIView):
    queryset = MedioPago.objects.all()
    serializer_class = MedioPagoSerializer
    campo_estado = "med_est_reg"


@extend_schema_view(get=extend_schema(
    tags=["Catálogos"], summary="Listar bancos",
    parameters=[FiltrosCatalogoSerializer], responses={200: BancoSerializer(many=True), 400: ERROR},
))
class BancoAPIView(CatalogoAPIView):
    queryset = Banco.objects.all()
    serializer_class = BancoSerializer
    campo_estado = "ban_est_reg"


@extend_schema(tags=["Proveedores"])
@extend_schema_view(
    list=extend_schema(
        summary="Buscar proveedores", parameters=[FiltrosProveedorSerializer],
        responses={200: ProveedorSerializer(many=True), 400: ERROR},
    ),
    retrieve=extend_schema(summary="Consultar proveedor", responses=RESPUESTAS_PROVEEDOR),
    create=extend_schema(
        summary="Registrar proveedor", responses={201: ProveedorSerializer, 400: ERROR, 409: ERROR},
    ),
    update=extend_schema(summary="Actualizar proveedor", responses=RESPUESTAS_PROVEEDOR),
    partial_update=extend_schema(summary="Modificar proveedor", responses=RESPUESTAS_PROVEEDOR),
)
class ProveedorViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin, viewsets.GenericViewSet,
):
    queryset = Proveedor.objects.order_by("pk")
    serializer_class = ProveedorSerializer
    lookup_field = "prv_cod"

    def get_queryset(self):
        consulta = super().get_queryset()
        if self.action != "list":
            return consulta
        filtros = FiltrosProveedorSerializer(data=self.request.query_params.dict())
        filtros.is_valid(raise_exception=True)
        if estado := filtros.validated_data.get("estado"):
            consulta = consulta.filter(prv_est_reg=estado)
        if busqueda := filtros.validated_data.get("q"):
            consulta = consulta.filter(
                Q(prv_cod__icontains=busqueda)
                | Q(prv_nom__icontains=busqueda)
                | Q(prv_doc_num__icontains=busqueda)
            )
        return consulta


