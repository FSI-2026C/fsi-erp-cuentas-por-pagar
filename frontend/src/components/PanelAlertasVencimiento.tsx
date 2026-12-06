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
      clase: "alerta-plazo alerta-plazo-vencida",
    };
  }
  if (alerta.dias_restantes === 0) {
    return { texto: "Vence hoy", clase: "alerta-plazo alerta-plazo-proxima" };
  }
  if (alerta.dias_restantes <= 7) {
    return {
      texto: `En ${alerta.dias_restantes} ${alerta.dias_restantes === 1 ? "día" : "días"}`,
      clase: "alerta-plazo alerta-plazo-proxima",
    };
  }
  return { texto: `En ${alerta.dias_restantes} días`, clase: "alerta-plazo alerta-plazo-vigente" };
}

export function PanelAlertasVencimiento({ alertas, totalVencidas, aplicarFiltro }: Props) {
  return (
    <section className="panel panel-analitica" aria-label="Próximos vencimientos y alertas">
      <div className="panel-analitica-cabecera">
        <div>
          <h3>Próximos vencimientos</h3>
          <p>Obligaciones registradas con saldo abierto ordenadas por prioridad.</p>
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
        <div className="estado-listado" style={{ minHeight: 150, borderTop: 0 }}>
          No hay obligaciones pendientes de pago próximas a vencer.
        </div>
      ) : (
        <ul className="alertas-lista">
          {alertas.map((alerta) => {
            const plazo = etiquetaPlazo(alerta);
            return (
              <li key={alerta.obl_cod} className="alerta-fila">
                <div className="alerta-info">
                  <div className="alerta-titulo">
                    <span className="tabular">{alerta.comprobante}</span>
                    <span className={plazo.clase}>{plazo.texto}</span>
                  </div>
                  <span className="alerta-sub" title={alerta.prv_nom}>
                    {alerta.prv_nom} · Vence {formatearFecha(alerta.obl_fec_ven)}
                  </span>
                </div>
                <div className="alerta-derecha">
                  <span className="alerta-monto">{formatearImporte(alerta.moneda, alerta.saldo)}</span>
                  <a className="enlace" href={urlObligacion(alerta.obl_cod)}>Ver detalle</a>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
