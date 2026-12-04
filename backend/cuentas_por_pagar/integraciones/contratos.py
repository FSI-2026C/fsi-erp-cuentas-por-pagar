from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal

EstadoOrden = Literal["APROBADA", "ANULADA", "CERRADA"]
TipoEventoCompra = Literal["compra.registrada", "compra.anulada"]
PATRON_IMPORTE_AUTORIZADO = r"^[0-9]{1,12}(?:\.[0-9]{1,2})?$"


@dataclass(frozen=True)
class OrdenCompraExternaDTO:
    oc_cod: str
    proveedor_doc_tip: str
    proveedor_doc_num: str
    moneda: str
    importe_autorizado: Decimal
    estado_orden: EstadoOrden
    condicion_pago_dias: int
    origen: str


@dataclass(frozen=True)
class EventoCompraDTO:
    evento_id: str
    tipo_evento: TipoEventoCompra
    empresa: str
    usuario: str
    oc_cod: str
    proveedor_doc_tip: str | None
    proveedor_doc_num: str | None
    moneda: str | None
    importe_autorizado: Decimal | None
    payload_crudo: dict


@dataclass(frozen=True)
class ProyeccionActivoFijoDTO:
    obl_cod: str
    proveedor_cod: str
    moneda: str
    importe: Decimal
    estado: str
    referencias_compra: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class ProyeccionContableDTO:
    obl_cod: str
    proveedor_cod: str
    tipo_comprobante: str
    serie: str
    numero: str
    fecha_emision: date
    fecha_vencimiento: date
    moneda: str
    importe: Decimal
    concepto: str
    estado: str
