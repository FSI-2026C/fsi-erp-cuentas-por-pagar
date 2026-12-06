import type { Moneda, TipoComprobante } from "../types/catalogo";
import type { EstadoPago, FiltrosObligacion } from "../types/obligacion";

const opcionesEstado = {
  todos: { estado: undefined, vencimiento: undefined },
  vigentes: { estado: "REGISTRADA", vencimiento: "VIGENTE" },
  vencidas: { estado: "REGISTRADA", vencimiento: "VENCIDA" },
  anuladas: { estado: "ANULADA", vencimiento: undefined },
} as const satisfies Record<string, FiltrosObligacion>;

interface Props {
  filtros: FiltrosObligacion;
  tipos: TipoComprobante[];
  monedas: Moneda[];
  catalogosCargando: boolean;
  errorCatalogos?: string;
  reintentarCatalogos: () => void;
  cambiar: (filtros: FiltrosObligacion) => void;
  limpiar: () => void;
}

export function FiltrosObligaciones({
  filtros, tipos, monedas, catalogosCargando, errorCatalogos, reintentarCatalogos, cambiar, limpiar,
}: Props) {
  const estado = Object.entries(opcionesEstado).find(([, opcion]) =>
    opcion.estado === filtros.estado && opcion.vencimiento === filtros.vencimiento,
  )?.[0] ?? "todos";

  const sinFiltros = !filtros.q?.trim()
    && !filtros.estado
    && !filtros.vencimiento
    && !filtros.estado_pago
    && !filtros.moneda
    && !filtros.tipo_comprobante
    && !filtros.proveedor
    && !filtros.fecha_emision_desde
    && !filtros.fecha_emision_hasta
    && !filtros.fecha_vencimiento_desde
    && !filtros.fecha_vencimiento_hasta;

  return (
    <div className="filtros">
      <div className="filtros-principales">
        <label className="campo">Buscar obligación
          <input type="search" value={filtros.q ?? ""} placeholder="Proveedor, RUC, comprobante u OC"
            onChange={(evento) => cambiar({ q: evento.target.value })} />
        </label>
        <label className="campo">Estado
          <select value={estado} onChange={(evento) => cambiar(opcionesEstado[evento.target.value as keyof typeof opcionesEstado])}>
            <option value="todos">Todos los estados</option>
            <option value="vigentes">Registradas vigentes</option>
            <option value="vencidas">Vencidas</option>
            <option value="anuladas">Anuladas</option>
          </select>
        </label>
        <button className="boton" type="button" onClick={limpiar}>Limpiar filtros</button>
      </div>

      <div className="chips-filtro" role="group" aria-label="Filtros rápidos">
        <button type="button" className="chip-filtro" aria-pressed={sinFiltros} onClick={limpiar}>
          Todas
        </button>
        <button type="button" className="chip-filtro" aria-pressed={estado === "vigentes"}
          onClick={() => cambiar({ estado: "REGISTRADA", vencimiento: "VIGENTE" })}>
          Vigentes
        </button>
        <button type="button" className="chip-filtro" aria-pressed={estado === "vencidas"}
          onClick={() => cambiar({ estado: "REGISTRADA", vencimiento: "VENCIDA" })}>
          Vencidas
        </button>
        <button type="button" className="chip-filtro" aria-pressed={filtros.estado_pago === "PENDIENTE"}
          onClick={() => cambiar({ estado: "REGISTRADA", estado_pago: filtros.estado_pago === "PENDIENTE" ? undefined : "PENDIENTE" })}>
          Por pagar
        </button>
        <button type="button" className="chip-filtro" aria-pressed={filtros.moneda === "PEN"}
          onClick={() => cambiar({ moneda: filtros.moneda === "PEN" ? undefined : "PEN" })}>
          Soles (PEN)
        </button>
        <button type="button" className="chip-filtro" aria-pressed={filtros.moneda === "USD"}
          onClick={() => cambiar({ moneda: filtros.moneda === "USD" ? undefined : "USD" })}>
          Dólares (USD)
        </button>
        <button type="button" className="chip-filtro" aria-pressed={estado === "anuladas"}
          onClick={() => cambiar({ estado: "ANULADA", vencimiento: undefined })}>
          Anuladas
        </button>
        {filtros.proveedor && (
          <button type="button" className="chip-filtro" aria-pressed={true}
            onClick={() => cambiar({ proveedor: undefined })}>
            Proveedor: {filtros.proveedor} ×
          </button>
        )}
      </div>

      <details className="filtros-adicionales">
        <summary>Filtros adicionales</summary>
        <div className="cuadricula filtros-secundarios">
          <label className="campo">Moneda
            <select value={filtros.moneda ?? ""} disabled={catalogosCargando || Boolean(errorCatalogos)}
              onChange={(evento) => cambiar({ moneda: evento.target.value || undefined })}>
              <option value="">Todas</option>
              {monedas.map((moneda) => <option key={moneda.mon_cod} value={moneda.mon_cod}>{moneda.mon_cod} · {moneda.mon_des}</option>)}
            </select>
          </label>
          <label className="campo">Tipo de comprobante
            <select value={filtros.tipo_comprobante ?? ""} disabled={catalogosCargando || Boolean(errorCatalogos)}
              onChange={(evento) => cambiar({ tipo_comprobante: evento.target.value || undefined })}>
              <option value="">Todos</option>
              {tipos.map((tipo) => <option key={tipo.doc_tip_cod} value={tipo.doc_tip_cod}>{tipo.doc_tip_des}</option>)}
            </select>
          </label>
          <label className="campo">Estado de pago
            <select value={filtros.estado_pago ?? ""} onChange={(evento) => cambiar({ estado_pago: evento.target.value as EstadoPago || undefined })}>
              <option value="">Todos</option>
              <option value="PENDIENTE">Pendiente</option>
              <option value="PARCIAL">Parcial</option>
              <option value="PAGADA">Pagada</option>
              <option value="NO_APLICA">No aplica</option>
            </select>
          </label>
          {([
            ["fecha_emision_desde", "Emisión desde"], ["fecha_emision_hasta", "Emisión hasta"],
            ["fecha_vencimiento_desde", "Vencimiento desde"], ["fecha_vencimiento_hasta", "Vencimiento hasta"],
          ] as const).map(([campo, etiqueta]) => (
            <label className="campo" key={campo}>{etiqueta}
              <input type="date" value={filtros[campo] ?? ""} onChange={(evento) => cambiar({ [campo]: evento.target.value || undefined })} />
            </label>
          ))}
        </div>
        {errorCatalogos && (
          <p className="error-campo" role="alert">
            {errorCatalogos} <button type="button" className="enlace" onClick={reintentarCatalogos}>Reintentar catálogos</button>
          </p>
        )}
      </details>
    </div>
  );
}
