import { useState } from "react";
import type { FiltrosObligacion, ResumenObligaciones } from "../types/obligacion";
import { formatearImporte, razonCentavos, textoACentavos } from "../utils/formato";

type Dimension = "estado" | "proveedor";
type Metrica = "cantidad" | "PEN" | "USD";

interface EstiloSerie {
  stroke: string;
  bg: string;
  fill: string;
}

interface FilaGrafico {
  id: string;
  etiqueta: string;
  magnitud: bigint;
  textoValor: string;
  estilo: EstiloSerie;
  filtro: FiltrosObligacion;
}

const estilosEstado: Record<string, EstiloSerie> = {
  VENCIDA: { stroke: "stroke-red-700", bg: "bg-red-700", fill: "fill-red-700" },
  PROXIMA: { stroke: "stroke-amber-600", bg: "bg-amber-600", fill: "fill-amber-600" },
  VIGENTE: { stroke: "stroke-blue-600", bg: "bg-blue-600", fill: "fill-blue-600" },
  PAGADA: { stroke: "stroke-emerald-700", bg: "bg-emerald-700", fill: "fill-emerald-700" },
  ANULADA: { stroke: "stroke-slate-400", bg: "bg-slate-400", fill: "fill-slate-400" },
};

const estilosProveedor: EstiloSerie[] = [
  { stroke: "stroke-blue-600", bg: "bg-blue-600", fill: "fill-blue-600" },
  { stroke: "stroke-teal-700", bg: "bg-teal-700", fill: "fill-teal-700" },
  { stroke: "stroke-slate-800", bg: "bg-slate-800", fill: "fill-slate-800" },
  { stroke: "stroke-amber-600", bg: "bg-amber-600", fill: "fill-amber-600" },
  { stroke: "stroke-slate-600", bg: "bg-slate-600", fill: "fill-slate-600" },
  { stroke: "stroke-sky-600", bg: "bg-sky-600", fill: "fill-sky-600" },
];

const estiloNeutro: EstiloSerie = { stroke: "stroke-slate-500", bg: "bg-slate-500", fill: "fill-slate-500" };

function filtroPorEstado(clave: string): FiltrosObligacion {
  if (clave === "VENCIDA") return { estado: "REGISTRADA", vencimiento: "VENCIDA" };
  if (clave === "PROXIMA" || clave === "VIGENTE") return { estado: "REGISTRADA", vencimiento: "VIGENTE" };
  if (clave === "PAGADA") return { estado_pago: "PAGADA" };
  return { estado: "ANULADA" };
}

interface Props {
  resumen: ResumenObligaciones;
  filtrosActuales: FiltrosObligacion;
  aplicarFiltro: (filtros: FiltrosObligacion) => void;
}

export function GraficoDistribucionCxP({ resumen, filtrosActuales, aplicarFiltro }: Props) {
  const [dimension, setDimension] = useState<Dimension>("estado");
  const [metrica, setMetrica] = useState<Metrica>("cantidad");
  const [activa, setActiva] = useState<string | null>(null);

  const filasBase: FilaGrafico[] = dimension === "estado"
    ? resumen.por_estado.map((item) => {
      const montoTexto = metrica === "PEN" ? item.saldo_pen : item.saldo_usd;
      const magnitud = metrica === "cantidad" ? BigInt(item.cantidad) : textoACentavos(montoTexto);
      return {
        id: item.clave,
        etiqueta: item.etiqueta,
        magnitud,
        textoValor: metrica === "cantidad" ? `${item.cantidad}` : formatearImporte(metrica, montoTexto),
        estilo: estilosEstado[item.clave] ?? estiloNeutro,
        filtro: filtroPorEstado(item.clave),
      };
    })
    : resumen.por_proveedor.map((item, indice) => {
      const montoTexto = metrica === "PEN" ? item.saldo_pen : item.saldo_usd;
      const magnitud = metrica === "cantidad" ? BigInt(item.cantidad) : textoACentavos(montoTexto);
      return {
        id: item.prv_cod,
        etiqueta: item.prv_nom,
        magnitud,
        textoValor: metrica === "cantidad" ? `${item.cantidad}` : formatearImporte(metrica, montoTexto),
        estilo: estilosProveedor[indice % estilosProveedor.length],
        filtro: { proveedor: item.prv_cod },
      };
    });

  const filasVisibles = dimension === "estado"
    ? filasBase
    : filasBase.filter((item) => item.magnitud > 0n);
  const filasConValor = filasVisibles.filter((item) => item.magnitud > 0n);
  const totalMagnitud = filasConValor.reduce((acc, item) => acc + item.magnitud, 0n);
  const maxMagnitud = filasVisibles.reduce((max, item) => (item.magnitud > max ? item.magnitud : max), 1n);

  const radio = 52;
  const circunferencia = 2 * Math.PI * radio;
  let acumulado = 0;

  const saldoMoneda = resumen.saldos_por_moneda.find((item) => item.moneda === metrica);
  const textoTotalGeneral = metrica === "cantidad"
    ? `${totalMagnitud}`
    : formatearImporte(metrica, saldoMoneda?.saldo_por_pagar ?? "0.00");
  const itemEnfocado = filasVisibles.find((item) => item.id === activa);

  const claseSegmento = (activo: boolean) =>
    `rounded border-0 px-2.5 py-1 text-[11px] font-semibold transition-colors ${
      activo ? "bg-white text-erp-accent shadow-xs" : "bg-transparent text-erp-muted hover:text-erp-ink"
    }`;

  return (
    <section className="flex flex-col gap-3.5 rounded-[10px] border border-slate-200 bg-white px-5 py-4.5 shadow-xs" aria-label="Distribución operativa de obligaciones">
      <div className="flex flex-wrap items-start justify-between gap-2.5">
        <div>
          <h3 className="m-0 text-sm font-bold text-erp-ink">Distribución de obligaciones</h3>
          <p className="mt-0.5 text-[11px] text-erp-muted">Haga clic en una categoría para filtrar el listado inferior.</p>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <div className="inline-flex gap-0.5 rounded-md border border-slate-200 bg-slate-50 p-0.5" role="group" aria-label="Agrupación del gráfico">
            <button type="button" className={claseSegmento(dimension === "estado")} aria-pressed={dimension === "estado"}
              onClick={() => { setDimension("estado"); setActiva(null); }}>Por estado</button>
            <button type="button" className={claseSegmento(dimension === "proveedor")} aria-pressed={dimension === "proveedor"}
              onClick={() => { setDimension("proveedor"); setActiva(null); }}>Por proveedor</button>
          </div>
          <div className="inline-flex gap-0.5 rounded-md border border-slate-200 bg-slate-50 p-0.5" role="group" aria-label="Métrica del gráfico">
            <button type="button" className={claseSegmento(metrica === "cantidad")} aria-pressed={metrica === "cantidad"} onClick={() => setMetrica("cantidad")}>Cantidad</button>
            <button type="button" className={claseSegmento(metrica === "PEN")} aria-pressed={metrica === "PEN"} onClick={() => setMetrica("PEN")}>Saldo PEN</button>
            <button type="button" className={claseSegmento(metrica === "USD")} aria-pressed={metrica === "USD"} onClick={() => setMetrica("USD")}>Saldo USD</button>
          </div>
        </div>
      </div>

      {filasVisibles.length === 0 ? (
        <div className="grid min-h-[150px] content-center justify-items-center text-center text-xs text-erp-muted">
          No hay obligaciones con saldo pendiente para la vista seleccionada.
        </div>
      ) : (
        <div className="grid grid-cols-[152px_minmax(0,1fr)] items-center gap-4.5 max-md:grid-cols-1">
          <div className="relative mx-auto h-[148px] w-[148px]">
            <svg className="h-full w-full -rotate-90 overflow-visible" viewBox="0 0 140 140" role="img" aria-label="Gráfico de distribución">
              <circle cx="70" cy="70" r={radio} fill="none" className="stroke-slate-100" strokeWidth="18" />
              {totalMagnitud > 0n && filasConValor.map((item) => {
                const fraccion = razonCentavos(item.magnitud, totalMagnitud);
                const longitud = fraccion * circunferencia;
                const offset = -acumulado * circunferencia;
                acumulado += fraccion;
                return (
                  <circle
                    key={item.id}
                    cx="70"
                    cy="70"
                    r={radio}
                    fill="none"
                    className={`cursor-pointer transition-[stroke-width] duration-150 ${item.estilo.stroke}`}
                    strokeWidth={activa === item.id ? 21 : 18}
                    strokeDasharray={`${longitud} ${circunferencia}`}
                    strokeDashoffset={offset}
                    onMouseEnter={() => setActiva(item.id)}
                    onMouseLeave={() => setActiva(null)}
                    onClick={() => aplicarFiltro(item.filtro)}
                  />
                );
              })}
            </svg>
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center p-4 text-center">
              <strong className="text-base leading-tight text-erp-ink tabular-nums">
                {itemEnfocado ? itemEnfocado.textoValor : textoTotalGeneral}
              </strong>
              <span className="mt-0.5 max-w-[96px] truncate text-[10px] text-erp-muted">
                {itemEnfocado ? itemEnfocado.etiqueta : metrica === "cantidad" ? "Documentos" : `Total ${metrica}`}
              </span>
            </div>
          </div>

          <div className="grid gap-2">
            {filasVisibles.map((item) => {
              const porcentaje = totalMagnitud > 0n
                ? Math.min(100, Number((item.magnitud * 100n + maxMagnitud / 2n) / maxMagnitud))
                : 0;
              const seleccionada = dimension === "proveedor"
                ? filtrosActuales.proveedor === item.id
                : (item.id === "VENCIDA" && filtrosActuales.vencimiento === "VENCIDA")
                  || (item.id === "ANULADA" && filtrosActuales.estado === "ANULADA");
              return (
                <button
                  key={item.id}
                  type="button"
                  className={`grid w-full gap-1 rounded-md border px-2 py-1.5 text-left transition-colors duration-150 ${
                    seleccionada
                      ? "border-blue-200 bg-blue-50"
                      : "border-transparent bg-transparent hover:border-slate-200 hover:bg-slate-50"
                  }`}
                  aria-pressed={seleccionada}
                  onMouseEnter={() => setActiva(item.id)}
                  onMouseLeave={() => setActiva(null)}
                  onFocus={() => setActiva(item.id)}
                  onBlur={() => setActiva(null)}
                  onClick={() => aplicarFiltro(item.filtro)}
                >
                  <div className="flex items-center justify-between gap-2 text-xs">
                    <span className="inline-flex min-w-0 items-center gap-1.5 font-medium text-erp-text">
                      <span className={`h-2 w-2 shrink-0 rounded-full ${item.estilo.bg}`} aria-hidden="true" />
                      <span className="truncate" title={item.etiqueta}>{item.etiqueta}</span>
                    </span>
                    <span className="whitespace-nowrap font-semibold text-erp-ink tabular-nums">{item.textoValor}</span>
                  </div>
                  <svg viewBox="0 0 100 6" preserveAspectRatio="none" className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100" aria-hidden="true">
                    <rect x="0" y="0" width={porcentaje} height="6" rx="3" className={item.estilo.fill} />
                  </svg>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
