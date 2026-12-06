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

const claseChip = (activo: boolean) =>
  `inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-[11px] transition-colors duration-150 ${
    activo
      ? "border-blue-200 bg-blue-50 font-semibold text-erp-accent"
      : "border-slate-200 bg-slate-50 font-medium text-erp-text hover:border-slate-300 hover:bg-slate-100"
  }`;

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
    <div className="px-4.5 pb-3.5 pt-4 max-md:px-3.5">
      <div className="grid grid-cols-[minmax(0,1fr)_minmax(168px,190px)_auto] items-end gap-3 max-md:grid-cols-[minmax(0,1fr)_auto] max-md:gap-2.5">
        <label className="campo flex min-w-0 flex-col gap-1.5 text-xs font-medium text-erp-text max-md:col-span-full">Buscar obligación
          <input type="search" value={filtros.q ?? ""} placeholder="Proveedor, RUC, comprobante u OC"
            onChange={(evento) => cambiar({ q: evento.target.value })} />
        </label>
        <label className="campo flex min-w-0 flex-col gap-1.5 text-xs font-medium text-erp-text">Estado
          <select value={estado} onChange={(evento) => cambiar(opcionesEstado[evento.target.value as keyof typeof opcionesEstado])}>
            <option value="todos">Todos los estados</option>
            <option value="vigentes">Registradas vigentes</option>
            <option value="vencidas">Vencidas</option>
            <option value="anuladas">Anuladas</option>
          </select>
        </label>
        <button className="boton" type="button" onClick={limpiar}>Limpiar filtros</button>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-1.5" role="group" aria-label="Filtros rápidos">
        <button type="button" className={claseChip(sinFiltros)} aria-pressed={sinFiltros} onClick={limpiar}>
          Todas
        </button>
        <button type="button" className={claseChip(estado === "vigentes")} aria-pressed={estado === "vigentes"}
          onClick={() => cambiar({ estado: "REGISTRADA", vencimiento: "VIGENTE" })}>
          Vigentes
        </button>
        <button type="button" className={claseChip(estado === "vencidas")} aria-pressed={estado === "vencidas"}
          onClick={() => cambiar({ estado: "REGISTRADA", vencimiento: "VENCIDA" })}>
          Vencidas
        </button>
        <button type="button" className={claseChip(filtros.estado_pago === "PENDIENTE")} aria-pressed={filtros.estado_pago === "PENDIENTE"}
          onClick={() => cambiar({ estado: "REGISTRADA", estado_pago: filtros.estado_pago === "PENDIENTE" ? undefined : "PENDIENTE" })}>
          Por pagar
        </button>
        <button type="button" className={claseChip(filtros.moneda === "PEN")} aria-pressed={filtros.moneda === "PEN"}
          onClick={() => cambiar({ moneda: filtros.moneda === "PEN" ? undefined : "PEN" })}>
          Soles (PEN)
        </button>
        <button type="button" className={claseChip(filtros.moneda === "USD")} aria-pressed={filtros.moneda === "USD"}
          onClick={() => cambiar({ moneda: filtros.moneda === "USD" ? undefined : "USD" })}>
          Dólares (USD)
        </button>
        <button type="button" className={claseChip(estado === "anuladas")} aria-pressed={estado === "anuladas"}
          onClick={() => cambiar({ estado: "ANULADA", vencimiento: undefined })}>
          Anuladas
        </button>
        {filtros.proveedor && (
          <button type="button" className={claseChip(true)} aria-pressed={true}
            onClick={() => cambiar({ proveedor: undefined })}>
            Proveedor: {filtros.proveedor} ×
          </button>
        )}
      </div>

      <details className="mt-2.5 text-[11px] text-erp-muted open:[&>summary]:mb-3">
        <summary className="w-fit font-semibold text-erp-text">Filtros adicionales</summary>
        <div className="grid grid-cols-4 items-start gap-4 max-[950px]:grid-cols-2">
          <label className="campo flex min-w-0 flex-col gap-1.5 text-xs font-medium text-erp-text">Moneda
            <select value={filtros.moneda ?? ""} disabled={catalogosCargando || Boolean(errorCatalogos)}
              onChange={(evento) => cambiar({ moneda: evento.target.value || undefined })}>
              <option value="">Todas</option>
              {monedas.map((moneda) => <option key={moneda.mon_cod} value={moneda.mon_cod}>{moneda.mon_cod} · {moneda.mon_des}</option>)}
            </select>
          </label>
          <label className="campo flex min-w-0 flex-col gap-1.5 text-xs font-medium text-erp-text">Tipo de comprobante
            <select value={filtros.tipo_comprobante ?? ""} disabled={catalogosCargando || Boolean(errorCatalogos)}
              onChange={(evento) => cambiar({ tipo_comprobante: evento.target.value || undefined })}>
              <option value="">Todos</option>
              {tipos.map((tipo) => <option key={tipo.doc_tip_cod} value={tipo.doc_tip_cod}>{tipo.doc_tip_des}</option>)}
            </select>
          </label>
          <label className="campo flex min-w-0 flex-col gap-1.5 text-xs font-medium text-erp-text">Estado de pago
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
            <label className="campo flex min-w-0 flex-col gap-1.5 text-xs font-medium text-erp-text" key={campo}>{etiqueta}
              <input type="date" value={filtros[campo] ?? ""} onChange={(evento) => cambiar({ [campo]: evento.target.value || undefined })} />
            </label>
          ))}
        </div>
        {errorCatalogos && (
          <p className="mt-2 text-[11px] font-normal text-red-700" role="alert">
            {errorCatalogos}{" "}
            <button type="button" className="font-medium text-erp-accent hover:underline" onClick={reintentarCatalogos}>
              Reintentar catálogos
            </button>
          </p>
        )}
      </details>
    </div>
  );
}
