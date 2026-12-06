import type { Obligacion, ObligacionPaginada } from "../types/obligacion";
import { formatearComprobante, formatearFecha, formatearImporte, nombreDocumentoIdentidad } from "../utils/formato";
import { urlObligacion } from "../utils/rutas";
import { EstadoBadge } from "./EstadoBadge";

interface Props {
  datos: ObligacionPaginada;
  pagina: number;
  tamano: number;
  cambiarPagina: (pagina: number) => void;
  solicitarAnulacion: (obligacion: Obligacion) => void;
}

export function TablaObligaciones({ datos, pagina, tamano, cambiarPagina, solicitarAnulacion }: Props) {
  const inicio = (pagina - 1) * tamano + 1;
  const paginas = Math.ceil(datos.count / tamano);
  return (
    <>
      <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Tabla de obligaciones">
        <table className="w-full min-w-[920px] border-collapse text-xs text-erp-text" aria-label="Obligaciones">
          <thead className="border-y border-slate-200 bg-slate-50">
            <tr>
              <th scope="col" className="w-[13%] py-2.5 pr-2.5 pl-4.5 text-left text-[11px] font-bold tracking-wide text-erp-muted">Comprobante</th>
              <th scope="col" className="w-[22%] px-2.5 py-2.5 text-left text-[11px] font-bold tracking-wide text-erp-muted">Proveedor</th>
              <th scope="col" className="w-[9%] px-2.5 py-2.5 text-left text-[11px] font-bold tracking-wide text-erp-muted">Emisión</th>
              <th scope="col" className="w-[9%] px-2.5 py-2.5 text-left text-[11px] font-bold tracking-wide text-erp-muted">Vencimiento</th>
              <th scope="col" className="w-[7%] px-2.5 py-2.5 text-left text-[11px] font-bold tracking-wide text-erp-muted">Moneda</th>
              <th scope="col" className="w-[11%] px-2.5 py-2.5 text-right text-[11px] font-bold tracking-wide text-erp-muted">Importe</th>
              <th scope="col" className="w-[11%] px-2.5 py-2.5 text-left text-[11px] font-bold tracking-wide text-erp-muted">Estado</th>
              <th scope="col" className="py-2.5 pl-2.5 pr-4.5 text-left text-[11px] font-bold tracking-wide text-erp-muted">Acciones</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {datos.results.map((obligacion) => {
              const o = obligacion;
              const comprobante = formatearComprobante(o.obl_doc_ser, o.obl_doc_num);
              const anulada = o.obl_est === "ANULADA";
              const pagoParcial = !anulada && o.estado_pago === "PARCIAL";
              const pagada = !anulada && o.estado_pago === "PAGADA";
              return (
                <tr key={o.obl_cod} className="transition-colors duration-150 hover:bg-slate-50">
                  <td className="h-[60px] py-3 pr-2.5 pl-4.5 align-middle">
                    <a href={urlObligacion(o.obl_cod)} className="block break-words font-semibold text-erp-accent hover:underline">
                      {comprobante}
                    </a>
                    <small className="mt-0.5 block text-[10px] font-normal text-erp-muted">{o.tipo_comprobante_detalle.doc_tip_des}</small>
                  </td>
                  <td className="h-[60px] px-2.5 py-3 align-middle">
                    <span className="block break-words font-semibold text-erp-ink">{o.proveedor_detalle.prv_nom}</span>
                    <small className="mt-0.5 block text-[10px] font-normal text-erp-muted tabular-nums">
                      {nombreDocumentoIdentidad(o.proveedor_detalle.prv_doc_tip)} {o.proveedor_detalle.prv_doc_num}
                    </small>
                  </td>
                  <td className="h-[60px] px-2.5 py-3 align-middle tabular-nums">{formatearFecha(o.obl_fec_emi)}</td>
                  <td className="h-[60px] px-2.5 py-3 align-middle tabular-nums">{formatearFecha(o.obl_fec_ven)}</td>
                  <td className="h-[60px] px-2.5 py-3 align-middle">{o.moneda}</td>
                  <td className="h-[60px] px-2.5 py-3 text-right align-middle font-semibold whitespace-nowrap text-erp-ink tabular-nums">
                    {formatearImporte(o.moneda, o.obl_imp)}
                    {pagoParcial && (
                      <small className="mt-0.5 block text-[10px] font-medium text-amber-700 tabular-nums">
                        Saldo: {formatearImporte(o.moneda, o.saldo)}
                      </small>
                    )}
                  </td>
                  <td className="h-[60px] px-2.5 py-3 align-middle">
                    <div className="flex flex-wrap items-center gap-1">
                      <EstadoBadge valor={o.obl_est} />
                      {o.condicion_vencimiento === "VENCIDA" && <EstadoBadge valor="VENCIDA" />}
                      {(pagoParcial || pagada) && <EstadoBadge valor={o.estado_pago} />}
                    </div>
                  </td>
                  <td className="h-[60px] py-3 pl-2.5 pr-4.5 align-middle">
                    <div className="flex items-center gap-1.5" role="group" aria-label={`Acciones de ${comprobante}`}>
                      <a href={urlObligacion(o.obl_cod)} className="boton boton-pequeno">Ver</a>
                      {anulada ? <button type="button" className="boton boton-pequeno" disabled>Editar</button>
                        : <a href={urlObligacion(o.obl_cod, true)} className="boton boton-pequeno">Editar</a>}
                      <button type="button" className="boton boton-pequeno" disabled={anulada} onClick={() => solicitarAnulacion(o)}>Anular</button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2.5 border-t border-slate-200 px-4.5 py-3 text-[11px] text-erp-muted tabular-nums max-md:px-3.5">
        <p className="m-0">{inicio}–{inicio + datos.results.length - 1} de {datos.count} obligaciones</p>
        <nav className="flex items-center gap-2.5 whitespace-nowrap max-md:ml-auto" aria-label="Paginación de obligaciones">
          <button className="boton min-h-[31px] text-[11px]" type="button" disabled={!datos.previous} onClick={() => cambiarPagina(pagina - 1)}>Anterior</button>
          <span>Página {pagina} de {paginas}</span>
          <button className="boton min-h-[31px] text-[11px]" type="button" disabled={!datos.next} onClick={() => cambiarPagina(pagina + 1)}>Siguiente</button>
        </nav>
      </div>
    </>
  );
}
