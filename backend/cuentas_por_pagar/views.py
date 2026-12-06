from django.conf import settings
from django.db import DatabaseError, connection
from django.db.models import Prefetch, Q
from drf_spectacular.utils import (
    OpenApiParameter, PolymorphicProxySerializer, extend_schema, extend_schema_view,
)
from rest_framework import generics, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.parsers import JSONParser
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .exceptions import ErrorNegocio
from .integraciones.servicios_integracion import procesar_evento_compra
from .models import Banco, MedioPago, Moneda, Obligacion, Proveedor, RefCompra, TipoComprobante
from .pagination import ObligacionPagination
from .serializers import (
    AnularObligacionSerializer,
    BancoSerializer,
    CompraAnuladaSerializer,
    CompraRegistradaSerializer,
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
    ResultadoEventoCompraSerializer,
    ResumenObligacionesSerializer,
    SaludSerializer,
    TipoComprobanteSerializer,
)

ERROR = ErrorRespuestaSerializer
RESPUESTAS_OBLIGACION = {200: ObligacionReadSerializer, 400: ERROR, 404: ERROR, 409: ERROR}
RESPUESTAS_EDICION_OBLIGACION = {**RESPUESTAS_OBLIGACION, 502: ERROR}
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


class EventoCompraAPIView(APIView):
    parser_classes = [JSONParser]

    @extend_schema(
        tags=["Integración preliminar con Compras"],
        summary="Procesar un evento referencial de Compras",
        description="Propuesta interna sustituible, sujeta a confirmación bilateral con Compras.",
        request=PolymorphicProxySerializer(
            component_name="EventoCompra",
            serializers={
                "compra.registrada": CompraRegistradaSerializer,
                "compra.anulada": CompraAnuladaSerializer,
            },
            resource_type_field_name="tipo_evento",
        ),
        responses={200: ResultadoEventoCompraSerializer, 201: ResultadoEventoCompraSerializer, 400: ERROR},
    )
    def post(self, request):
        resultado = procesar_evento_compra(payload=request.data)
        estado = status.HTTP_200_OK if resultado["procesado_previamente"] else status.HTTP_201_CREATED
        return Response(resultado, status=estado)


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


@extend_schema(tags=["Obligaciones"])
@extend_schema_view(
    list=extend_schema(
        summary="Buscar obligaciones", parameters=[FiltrosObligacionSerializer],
        responses={200: ObligacionReadSerializer(many=True), 400: ERROR, 404: ERROR},
    ),
    retrieve=extend_schema(
        summary="Consultar obligación", responses={200: ObligacionReadSerializer, 404: ERROR},
    ),
    update=extend_schema(
        summary="Actualizar campos editables de una obligación",
        request=ObligacionUpdateSerializer, responses=RESPUESTAS_EDICION_OBLIGACION,
    ),
    partial_update=extend_schema(
        summary="Modificar campos editables de una obligación",
        request=ObligacionUpdateSerializer, responses=RESPUESTAS_EDICION_OBLIGACION,
    ),
)
class ObligacionViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin, viewsets.GenericViewSet,
):
    queryset = Obligacion.objects.con_saldo().select_related(
        "proveedor", "tipo_comprobante", "moneda",
    ).prefetch_related(Prefetch("referencias_compra", queryset=RefCompra.objects.order_by("pk")))
    serializer_class = ObligacionReadSerializer
    lookup_field = "obl_cod"
    pagination_class = ObligacionPagination

    def get_queryset(self):
        consulta = super().get_queryset()
        if self.action == "list":
            filtros = FiltrosObligacionSerializer(data=self.request.query_params.dict())
            filtros.is_valid(raise_exception=True)
            consulta = consulta.filtrar(filtros.validated_data)
        return consulta

    def get_serializer_class(self):
        if self.action == "create":
            return ObligacionCreateSerializer
        if self.action in {"update", "partial_update"}:
            return ObligacionUpdateSerializer
        if self.action == "anular":
            return AnularObligacionSerializer
        return super().get_serializer_class()

    def _respuesta_obligacion(self, codigo, estado=status.HTTP_200_OK):
        obligacion = self.get_queryset().get(pk=codigo)
        salida = ObligacionReadSerializer(obligacion, context=self.get_serializer_context())
        return Response(salida.data, status=estado)

    @extend_schema(
        summary="Registrar obligación o recuperar un alta idempotente",
        parameters=[OpenApiParameter(
            "Idempotency-Key", str, OpenApiParameter.HEADER,
            description="Clave de 1 a 64 caracteres. Debe coincidir con obl_sol_cod si se envían ambos.",
        )],
        request=ObligacionCreateSerializer,
        responses={200: ObligacionReadSerializer, 201: ObligacionReadSerializer, 400: ERROR, 409: ERROR, 502: ERROR},
    )
    def create(self, request, *args, **kwargs):
        entrada = self.get_serializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        obligacion, creada = services.registrar_obligacion(
            datos=datos, actor=datos["obl_reg_act"],
        )
        estado = status.HTTP_201_CREATED if creada else status.HTTP_200_OK
        return self._respuesta_obligacion(obligacion.pk, estado)

    def update(self, request, *args, **kwargs):
        entrada = self.get_serializer(
            self.get_object(), data=request.data, partial=kwargs.pop("partial", False),
        )
        entrada.is_valid(raise_exception=True)
        obligacion = entrada.save()
        return self._respuesta_obligacion(obligacion.pk)

    @extend_schema(
        summary="Obtener resumen operativo y métricas KPI de obligaciones",
        responses={200: ResumenObligacionesSerializer},
    )
    @action(detail=False, methods=["get"], url_path="resumen")
    def resumen(self, request):
        salida = ResumenObligacionesSerializer(services.obtener_resumen_obligaciones())
        return Response(salida.data)

    @extend_schema(
        summary="Anular lógicamente una obligación",
        request=AnularObligacionSerializer, responses=RESPUESTAS_OBLIGACION,
    )
    @action(detail=True, methods=["post"])
    def anular(self, request, obl_cod=None):
        entrada = self.get_serializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        obligacion = services.anular_obligacion(obl_cod=obl_cod, **entrada.validated_data)
        return self._respuesta_obligacion(obligacion.pk)


@extend_schema(exclude=True)
class RutaApiNoEncontrada(APIView):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        raise NotFound("No se encontró la ruta solicitada.")
