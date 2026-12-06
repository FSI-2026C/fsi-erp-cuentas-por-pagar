import type { AlertaVencimiento, FiltrosObligacion } from "../types/obligacion";
import { formatearFecha, formatearImporte } from "../utils/formato";
import { urlObligacion } from "../utils/rutas";

interface Props {
  alertas: AlertaVencimiento[];
  totalVencidas: number;
  aplicarFiltro: (filtros: FiltrosObligacion) => void;
}

function etiquetaPlazo(alerta: AlertaVencimiento): { texto: string; clase: string } {
  if (alerta.dias_restantes < 0) {
    const dias = Math.abs(alerta.dias_restantes);
    return {
      texto: `Venció hace ${dias} ${dias === 1 ? "día" : "días"}`,
      clase: "rounded-full bg-red-50 px-1.5 py-0.5 text-[10px] font-semibold text-red-700",
    };
  }
  if (alerta.dias_restantes === 0) {
    return { texto: "Vence hoy", clase: "rounded-full bg-amber-50 px-1.5 py-0.5 text-[10px] font-semibold text-amber-700" };
  }
  if (alerta.dias_restantes <= 7) {
    return {
      texto: `En ${alerta.dias_restantes} ${alerta.dias_restantes === 1 ? "día" : "días"}`,
      clase: "rounded-full bg-amber-50 px-1.5 py-0.5 text-[10px] font-semibold text-amber-700",
    };
  }
  return { texto: `En ${alerta.dias_restantes} días`, clase: "rounded-full bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600" };
}

export function PanelAlertasVencimiento({ alertas, totalVencidas, aplicarFiltro }: Props) {
  return (
    <section className="flex flex-col gap-3.5 rounded-[10px] border border-slate-200 bg-white px-5 py-4.5 shadow-xs" aria-label="Próximos vencimientos y alertas">
      <div className="flex flex-wrap items-start justify-between gap-2.5">
        <div>
          <h3 className="m-0 text-sm font-bold text-erp-ink">Próximos vencimientos</h3>
          <p className="mt-0.5 text-[11px] text-erp-muted">Obligaciones registradas con saldo abierto ordenadas por prioridad.</p>
        </div>
        {totalVencidas > 0 && (
          <button
            type="button"
            className="boton boton-pequeno"
            onClick={() => aplicarFiltro({ estado: "REGISTRADA", vencimiento: "VENCIDA" })}
          >
            Ver vencidas ({totalVencidas})
          </button>
        )}
      </div>

      {alertas.length === 0 ? (
        <div className="grid min-h-[150px] content-center justify-items-center text-center text-xs text-erp-muted">
          No hay obligaciones pendientes de pago próximas a vencer.
        </div>
      ) : (
        <ul className="m-0 grid list-none gap-2 p-0">
          {alertas.map((alerta) => {
            const plazo = etiquetaPlazo(alerta);
            return (
              <li key={alerta.obl_cod} className="flex items-center justify-between gap-2.5 rounded-md border border-slate-200 bg-slate-50 px-3 py-2 transition-colors duration-150 hover:border-slate-300 hover:bg-white">
                <div className="grid min-w-0 gap-0.5">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-erp-ink">
                    <span className="tabular-nums">{alerta.comprobante}</span>
                    <span className={plazo.clase}>{plazo.texto}</span>
                  </div>
                  <span className="truncate text-[11px] text-erp-muted" title={alerta.prv_nom}>
                    {alerta.prv_nom} · Vence {formatearFecha(alerta.obl_fec_ven)}
                  </span>
                </div>
                <div className="grid shrink-0 justify-items-end gap-0.5">
                  <span className="text-xs font-bold text-erp-ink tabular-nums">{formatearImporte(alerta.moneda, alerta.saldo)}</span>
                  <a className="text-[11px] font-medium text-erp-accent hover:underline" href={urlObligacion(alerta.obl_cod)}>Ver detalle</a>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
