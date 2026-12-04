from typing import TYPE_CHECKING, Protocol

from .contratos import (
    EventoCompraDTO,
    OrdenCompraExternaDTO,
    ProyeccionActivoFijoDTO,
    ProyeccionContableDTO,
)

if TYPE_CHECKING:
    from ..models import Obligacion


class PuertoCompras(Protocol):
    def consultar_orden(self, oc_cod: str) -> OrdenCompraExternaDTO | None: ...

    def obtener_eventos_pendientes(self) -> list[EventoCompraDTO]: ...

    def confirmar_evento(self, evento_id: str) -> None: ...


class PuertoControlActivos(Protocol):
    def proyectar_obligacion_activo(self, obligacion: "Obligacion") -> ProyeccionActivoFijoDTO: ...


class PuertoContabilidad(Protocol):
    def proyectar_obligacion_contable(self, obligacion: "Obligacion") -> ProyeccionContableDTO: ...
