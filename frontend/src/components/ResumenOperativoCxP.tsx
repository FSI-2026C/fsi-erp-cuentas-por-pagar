import { useState } from "react";
import type { FiltrosObligacion, ResumenObligaciones } from "../types/obligacion";
import { formatearImporte } from "../utils/formato";

interface Props {
  resumen?: ResumenObligaciones;
  cargando: boolean;
  error?: string;
  reintentar: () => void;
  filtrosActuales: FiltrosObligacion;
  aplicarFiltro: (filtros: FiltrosObligacion) => void;
}

const tarjetaBase = "flex w-full flex-col justify-between gap-2.5 rounded-[10px] border bg-white px-4.5 py-4 text-left shadow-xs transition duration-150 hover:-translate-y-0.5 hover:shadow-md";

export function ResumenOperativoCxP({
  resumen, cargando, error, reintentar, filtrosActuales, aplicarFiltro,
}: Props) {
  const [monedaPrincipal, setMonedaPrincipal] = useState<"PEN" | "USD">("PEN");

  if (error && !resumen) {
    return (
      <div className="mb-3.5 rounded-md border border-red-200 bg-red-50 px-3 py-2.5 text-xs text-red-700" role="status">
        No se pudieron cargar los indicadores operativos.{" "}
        <button type="button" className="font-semibold text-erp-accent hover:underline" onClick={reintentar}>
          Reintentar indicadores
        </button>
      </div>
    );
  }

  if (cargando && !resumen) {
    return (
      <section className="mb-4 grid grid-cols-[1.35fr_repeat(3,minmax(0,1fr))] gap-3.5 max-[1120px]:grid-cols-2 max-[480px]:grid-cols-1" aria-label="Resumen operativo de Cuentas por Pagar" aria-busy="true">
        {[1, 2, 3, 4].map((indice) => (
          <div key={indice} className={indice === 1
            ? "flex flex-col justify-between gap-2.5 rounded-[10px] border border-[#16375e] bg-gradient-to-br from-[#0f2540] to-[#15355b] px-4.5 py-4 text-slate-50 shadow-xs"
            : "flex flex-col justify-between gap-2.5 rounded-[10px] border border-slate-200 bg-white px-4.5 py-4 shadow-xs"}>
            <span className={indice === 1 ? "text-xs font-semibold text-slate-300" : "text-xs font-semibold text-erp-muted"}>
              Cargando indicador…
            </span>
            <strong className={indice === 1 ? "text-2xl font-bold tabular-nums text-white" : "text-2xl font-bold tabular-nums text-erp-ink"}>—</strong>
            <div className={indice === 1 ? "text-[11px] text-blue-200" : "text-[11px] text-erp-muted"}>Consultando estado en PostgreSQL</div>
          </div>
        ))}
      </section>
    );
  }

  if (!resumen) return null;

  const saldoPen = resumen.saldos_por_moneda.find((item) => item.moneda === "PEN") ?? {
    moneda: "PEN", mon_des: "Sol", total_registrado: "0.00", saldo_por_pagar: "0.00", saldo_vencido: "0.00", cantidad_pendientes: 0,
  };
  const saldoUsd = resumen.saldos_por_moneda.find((item) => item.moneda === "USD") ?? {
    moneda: "USD", mon_des: "Dólar estadounidense", total_registrado: "0.00", saldo_por_pagar: "0.00", saldo_vencido: "0.00", cantidad_pendientes: 0,
  };

  const principal = monedaPrincipal === "PEN" ? saldoPen : saldoUsd;
  const secundaria = monedaPrincipal === "PEN" ? saldoUsd : saldoPen;
  const { conteos } = resumen;

  const filtroPendientesActivo = filtrosActuales.estado === "REGISTRADA" && !filtrosActuales.vencimiento && !filtrosActuales.moneda;
  const filtroVencidasActivo = filtrosActuales.vencimiento === "VENCIDA";
  const filtroAnuladasActivo = filtrosActuales.estado === "ANULADA";
  const filtroMonedaActivo = filtrosActuales.moneda === monedaPrincipal;

  return (
    <section className="mb-4 grid grid-cols-[1.35fr_repeat(3,minmax(0,1fr))] gap-3.5 max-[1120px]:grid-cols-2 max-[480px]:grid-cols-1" aria-label="Resumen operativo de Cuentas por Pagar">
      <div
        role="button"
        tabIndex={0}
        className={`flex w-full flex-col justify-between gap-2.5 rounded-[10px] border bg-gradient-to-br from-[#0f2540] to-[#15355b] px-4.5 py-4 text-left text-slate-50 shadow-xs transition duration-150 hover:-translate-y-0.5 hover:border-blue-600 hover:shadow-md ${filtroMonedaActivo ? "border-erp-accent ring-1 ring-erp-accent" : "border-[#16375e]"}`}
        onClick={() => aplicarFiltro({ estado: "REGISTRADA", moneda: monedaPrincipal })}
        onKeyDown={(evento) => {
          if (evento.key === "Enter" || evento.key === " ") {
            evento.preventDefault();
            aplicarFiltro({ estado: "REGISTRADA", moneda: monedaPrincipal });
          }
        }}
        aria-label={`Filtrar obligaciones registradas en ${monedaPrincipal}`}
      >
        <div className="flex w-full items-center justify-between gap-2">
          <span className="text-xs font-semibold text-slate-300">Saldo total por pagar</span>
          <div className="inline-flex gap-1 rounded-md bg-white/12 p-0.5" role="group" aria-label="Moneda del indicador principal"
            onClick={(evento) => evento.stopPropagation()}
            onKeyDown={(evento) => evento.stopPropagation()}>
            <button type="button"
              className={`rounded px-1.5 py-0.5 text-[11px] font-semibold transition-colors ${monedaPrincipal === "PEN" ? "bg-white text-[#0f2540]" : "text-slate-300 hover:text-white"}`}
              aria-pressed={monedaPrincipal === "PEN"} onClick={() => setMonedaPrincipal("PEN")}>PEN</button>
            <button type="button"
              className={`rounded px-1.5 py-0.5 text-[11px] font-semibold transition-colors ${monedaPrincipal === "USD" ? "bg-white text-[#0f2540]" : "text-slate-300 hover:text-white"}`}
              aria-pressed={monedaPrincipal === "USD"} onClick={() => setMonedaPrincipal("USD")}>USD</button>
          </div>
        </div>
        <strong className="text-[clamp(21px,1.75vw,26px)] font-bold leading-tight tracking-tight text-white tabular-nums">
          {formatearImporte(principal.moneda, principal.saldo_por_pagar)}
        </strong>
        <div className="flex flex-wrap items-center gap-2 text-[11px] text-blue-200">
          <span className="inline-flex items-center rounded-full border border-white/20 bg-white/14 px-2 py-0.5 text-[10px] font-semibold text-slate-50 tabular-nums">
            {secundaria.moneda}: {formatearImporte(secundaria.moneda, secundaria.saldo_por_pagar)}
          </span>
          <span className="tabular-nums">{principal.cantidad_pendientes} por pagar en {principal.moneda}</span>
        </div>
      </div>

      <button
        type="button"
        className={`${tarjetaBase} ${filtroPendientesActivo ? "border-erp-accent ring-1 ring-erp-accent" : "border-slate-200 hover:border-slate-300"}`}
        onClick={() => aplicarFiltro({ estado: "REGISTRADA" })}
      >
        <div className="flex w-full items-center justify-between gap-2">
          <span className="text-xs font-semibold text-erp-muted">Obligaciones pendientes</span>
          <span className="inline-flex items-center rounded-full border border-slate-200 bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600 tabular-nums">
            {conteos.total_registradas} activas
          </span>
        </div>
        <strong className="text-[clamp(21px,1.75vw,26px)] font-bold leading-tight tracking-tight text-erp-ink tabular-nums">
          {conteos.pendientes_pago}
        </strong>
        <div className="text-[11px] text-erp-muted">Comprobantes registrados con saldo abierto</div>
      </button>

      <button
        type="button"
        className={`${tarjetaBase} ${filtroVencidasActivo ? "border-erp-accent ring-1 ring-erp-accent" : "border-slate-200 hover:border-slate-300"}`}
        onClick={() => aplicarFiltro({ estado: "REGISTRADA", vencimiento: "VENCIDA" })}
      >
        <div className="flex w-full items-center justify-between gap-2">
          <span className="text-xs font-semibold text-erp-muted">Vencidas y próximas</span>
          <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-semibold tabular-nums ${
            conteos.vencidas > 0 ? "border-red-200 bg-red-50 text-red-700" : "border-emerald-200 bg-emerald-50 text-emerald-700"
          }`}>
            {conteos.por_vencer_7d} por vencer ≤ 7d
          </span>
        </div>
        <strong className="text-[clamp(21px,1.75vw,26px)] font-bold leading-tight tracking-tight text-erp-ink tabular-nums">
          {conteos.vencidas}
        </strong>
        <div className="text-[11px] text-erp-muted tabular-nums">
          Vencido: {formatearImporte("PEN", saldoPen.saldo_vencido)} · {formatearImporte("USD", saldoUsd.saldo_vencido)}
        </div>
      </button>

      <button
        type="button"
        className={`${tarjetaBase} ${filtroAnuladasActivo ? "border-erp-accent ring-1 ring-erp-accent" : "border-slate-200 hover:border-slate-300"}`}
        onClick={() => aplicarFiltro({ estado: "ANULADA" })}
      >
        <div className="flex w-full items-center justify-between gap-2">
          <span className="text-xs font-semibold text-erp-muted">Liquidadas y anuladas</span>
          <span className="inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 tabular-nums">
            {conteos.pagadas} pagadas
          </span>
        </div>
        <strong className="text-[clamp(21px,1.75vw,26px)] font-bold leading-tight tracking-tight text-erp-ink tabular-nums">
          {conteos.pagadas + conteos.anuladas}
        </strong>
        <div className="text-[11px] text-erp-muted tabular-nums">{conteos.anuladas} anuladas con trazabilidad conservada</div>
      </button>
    </section>
  );
}
