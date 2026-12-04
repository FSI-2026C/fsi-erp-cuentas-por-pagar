from django.urls import path, re_path
from rest_framework.routers import SimpleRouter

from .views import (
    BancoAPIView,
    EventoCompraAPIView,
    MedioPagoAPIView,
    MonedaAPIView,
    ObligacionViewSet,
    ProveedorViewSet,
    RutaApiNoEncontrada,
    SaludAPIView,
    TipoComprobanteAPIView,
)

app_name = "cuentas_por_pagar"

router = SimpleRouter()
router.register("obligaciones", ObligacionViewSet, basename="obligacion")
router.register("proveedores", ProveedorViewSet, basename="proveedor")

urlpatterns = [
    path("salud/", SaludAPIView.as_view(), name="salud"),
    path("integracion/compras/eventos/", EventoCompraAPIView.as_view(), name="evento-compra"),
    path("catalogos/tipos-comprobante/", TipoComprobanteAPIView.as_view(), name="tipos-comprobante"),
    path("catalogos/monedas/", MonedaAPIView.as_view(), name="monedas"),
    path("catalogos/medios-pago/", MedioPagoAPIView.as_view(), name="medios-pago"),
    path("catalogos/bancos/", BancoAPIView.as_view(), name="bancos"),
    *router.urls,
    re_path(r"^.*$", RutaApiNoEncontrada.as_view()),
]
