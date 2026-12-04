from http.client import HTTPException
from math import isfinite
from urllib import request
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit

from rest_framework.exceptions import ValidationError
from rest_framework.utils import json

from ...exceptions import ErrorIntegracionExterna
from ..contratos import EventoCompraDTO, OrdenCompraExternaDTO
from ..traductores import traducir_evento_compra


class ComprasHttpAdapter:
    """Transporte HTTP de la propuesta interna de eventos de Compras."""

    ruta_eventos = "/api/v1/integracion/eventos"

    def __init__(self, *, base_url: str, timeout: float, empresa: str, usuario="integracion.cxp"):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.empresa = empresa
        self.usuario = usuario

    def consultar_orden(self, oc_cod: str) -> OrdenCompraExternaDTO | None:
        # El servicio resuelve por código desde los eventos persistidos de CxP.
        return None

    def obtener_eventos_pendientes(self) -> list[EventoCompraDTO]:
        consulta = urlencode({"destino": "cuentas-por-pagar", "estado": "P"})
        datos = self._solicitar(f"{self.ruta_eventos}?{consulta}", metodo="GET")
        if not isinstance(datos, list):
            raise ErrorIntegracionExterna("Compras debe devolver una lista de eventos.")
        try:
            return [traducir_evento_compra(payload) for payload in datos]
        except ValidationError as exc:
            raise ErrorIntegracionExterna("Compras devolvió un evento inválido.") from exc

    def confirmar_evento(self, evento_id: str) -> None:
        segmento = quote(evento_id, safe="")
        if segmento in {".", ".."}:
            segmento = segmento.replace(".", "%2E")
        self._solicitar(f"{self.ruta_eventos}/{segmento}/ack", metodo="POST")

    def _solicitar(self, ruta, *, metodo):
        try:
            base = urlsplit(self.base_url)
            if (
                base.scheme not in {"http", "https"} or not base.hostname
                or base.query or base.fragment or not isfinite(self.timeout) or self.timeout <= 0
            ):
                raise ValueError("URL base o timeout inválido")
            solicitud = request.Request(
                f"{self.base_url}{ruta}", method=metodo,
                headers={
                    "X-Empresa": self.empresa,
                    "X-Usuario": self.usuario,
                    "Accept": "application/json",
                },
            )
            with request.urlopen(solicitud, timeout=self.timeout) as respuesta:
                cuerpo = respuesta.read()
            if metodo == "POST" and not cuerpo:
                return None
            return json.loads(cuerpo)
        except HTTPError as exc:
            exc.close()
            raise ErrorIntegracionExterna() from exc
        except (URLError, TimeoutError, HTTPException, ValueError) as exc:
            raise ErrorIntegracionExterna() from exc
