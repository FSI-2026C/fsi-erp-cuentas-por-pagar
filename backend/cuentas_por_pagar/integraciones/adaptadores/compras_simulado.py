from decimal import Decimal
from threading import Lock

from ..contratos import EventoCompraDTO, OrdenCompraExternaDTO


class ComprasSimuladoAdapter:
    """Órdenes y cola deterministas en memoria por instancia."""

    def __init__(self):
        ordenes = (
            OrdenCompraExternaDTO(
                "OC-2026-1000", "6", "20900123451", "PEN", Decimal("1000.00"),
                "APROBADA", 30, "SIMULADO",
            ),
            OrdenCompraExternaDTO(
                "OC-2026-0999", "6", "20900123451", "PEN", Decimal("500.00"),
                "ANULADA", 30, "SIMULADO",
            ),
            OrdenCompraExternaDTO(
                "OC-2026-2000", "6", "20900567895", "USD", Decimal("2500.00"),
                "APROBADA", 15, "SIMULADO",
            ),
        )
        self._ordenes = {orden.oc_cod: orden for orden in ordenes}
        self._eventos_pendientes: dict[str, EventoCompraDTO] = {}
        self._eventos_confirmados: set[str] = set()
        self._bloqueo = Lock()

    def registrar_orden(self, orden: OrdenCompraExternaDTO) -> None:
        with self._bloqueo:
            self._ordenes[orden.oc_cod] = orden

    def consultar_orden(self, oc_cod: str) -> OrdenCompraExternaDTO | None:
        with self._bloqueo:
            return self._ordenes.get(oc_cod)

    def encolar_evento(self, evento: EventoCompraDTO) -> None:
        with self._bloqueo:
            if evento.evento_id not in self._eventos_confirmados:
                self._eventos_pendientes.setdefault(evento.evento_id, evento)

    def obtener_eventos_pendientes(self) -> list[EventoCompraDTO]:
        with self._bloqueo:
            return list(self._eventos_pendientes.values())

    def confirmar_evento(self, evento_id: str) -> None:
        with self._bloqueo:
            if self._eventos_pendientes.pop(evento_id, None) is not None:
                self._eventos_confirmados.add(evento_id)
