from django.conf import settings

from ..exceptions import ErrorIntegracionExterna
from .adaptadores.compras_http import ComprasHttpAdapter
from .adaptadores.compras_simulado import ComprasSimuladoAdapter
from .puertos import PuertoCompras


def obtener_puerto_compras() -> PuertoCompras:
    """Construye el adaptador con la configuración vigente del entorno."""
    modo = settings.INTEGRACION_COMPRAS_MODO
    if modo == "SIMULADO":
        return ComprasSimuladoAdapter()
    if modo == "HTTP":
        return ComprasHttpAdapter(
            base_url=settings.COMPRAS_BASE_URL,
            timeout=settings.COMPRAS_TIMEOUT_SEG,
            empresa=settings.ERP_CODIGO_EMPRESA,
        )
    raise ErrorIntegracionExterna("El modo de integración de Compras es inválido.")
