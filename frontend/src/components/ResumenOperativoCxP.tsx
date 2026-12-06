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

export function ResumenOperativoCxP({
  resumen, cargando, error, reintentar, filtrosActuales, aplicarFiltro,
}: Props) {
  const [monedaPrincipal, setMonedaPrincipal] = useState<"PEN" | "USD">("PEN");

  if (error && !resumen) {
    return (
      <div className="aviso-error" role="status">
        No se pudieron cargar los indicadores operativos.{" "}
        <button type="button" className="enlace" onClick={reintentar}>Reintentar indicadores</button>
      </div>
    );
  }

  if (cargando && !resumen) {
    return (
      <section className="kpi-grid" aria-label="Resumen operativo de Cuentas por Pagar" aria-busy="true">
        {[1, 2, 3, 4].map((indice) => (
          <div key={indice} className={indice === 1 ? "kpi-card kpi-card-destacada" : "kpi-card"}>
            <span className="kpi-titulo">Cargando indicador…</span>
            <strong className="kpi-valor">—</strong>
            <div className="kpi-detalle">Consultando estado en PostgreSQL</div>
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
    <section className="kpi-grid" aria-label="Resumen operativo de Cuentas por Pagar">
      <div
        role="button"
        tabIndex={0}
        className={`kpi-card kpi-card-destacada kpi-card-accion${filtroMonedaActivo ? " kpi-card-activa" : ""}`}
        onClick={() => aplicarFiltro({ estado: "REGISTRADA", moneda: monedaPrincipal })}
        onKeyDown={(evento) => {
          if (evento.key === "Enter" || evento.key === " ") {
            evento.preventDefault();
            aplicarFiltro({ estado: "REGISTRADA", moneda: monedaPrincipal });
          }
        }}
        aria-label={`Filtrar obligaciones registradas en ${monedaPrincipal}`}
      >
        <div className="kpi-cabecera">
          <span className="kpi-titulo">Saldo total por pagar</span>
          <div className="kpi-monedas" role="group" aria-label="Moneda del indicador principal"
            onClick={(evento) => evento.stopPropagation()}
            onKeyDown={(evento) => evento.stopPropagation()}>
            <button type="button" aria-pressed={monedaPrincipal === "PEN"} onClick={() => setMonedaPrincipal("PEN")}>PEN</button>
            <button type="button" aria-pressed={monedaPrincipal === "USD"} onClick={() => setMonedaPrincipal("USD")}>USD</button>
          </div>
        </div>
        <strong className="kpi-valor">{formatearImporte(principal.moneda, principal.saldo_por_pagar)}</strong>
        <div className="kpi-detalle">
          <span className="kpi-pill kpi-pill-primario tabular">
            {secundaria.moneda}: {formatearImporte(secundaria.moneda, secundaria.saldo_por_pagar)}
          </span>
          <span className="tabular">{principal.cantidad_pendientes} por pagar en {principal.moneda}</span>
        </div>
      </div>

      <button
        type="button"
        className={`kpi-card kpi-card-accion${filtroPendientesActivo ? " kpi-card-activa" : ""}`}
        onClick={() => aplicarFiltro({ estado: "REGISTRADA" })}
      >
        <div className="kpi-cabecera">
          <span className="kpi-titulo">Obligaciones pendientes</span>
          <span className="kpi-pill kpi-pill-neutro tabular">{conteos.total_registradas} activas</span>
        </div>
        <strong className="kpi-valor">{conteos.pendientes_pago}</strong>
        <div className="kpi-detalle">
          <span>Comprobantes registrados con saldo abierto</span>
        </div>
      </button>

      <button
        type="button"
        className={`kpi-card kpi-card-accion${filtroVencidasActivo ? " kpi-card-activa" : ""}`}
        onClick={() => aplicarFiltro({ estado: "REGISTRADA", vencimiento: "VENCIDA" })}
      >
        <div className="kpi-cabecera">
          <span className="kpi-titulo">Vencidas y próximas</span>
          <span className={`kpi-pill tabular ${conteos.vencidas > 0 ? "kpi-pill-alerta" : "kpi-pill-verde"}`}>
            {conteos.por_vencer_7d} por vencer ≤ 7d
          </span>
        </div>
        <strong className="kpi-valor">{conteos.vencidas}</strong>
        <div className="kpi-detalle tabular">
          <span>Vencido: {formatearImporte("PEN", saldoPen.saldo_vencido)} · {formatearImporte("USD", saldoUsd.saldo_vencido)}</span>
        </div>
      </button>

      <button
        type="button"
        className={`kpi-card kpi-card-accion${filtroAnuladasActivo ? " kpi-card-activa" : ""}`}
        onClick={() => aplicarFiltro({ estado: "ANULADA" })}
      >
        <div className="kpi-cabecera">
          <span className="kpi-titulo">Liquidadas y anuladas</span>
          <span className="kpi-pill kpi-pill-verde tabular">{conteos.pagadas} pagadas</span>
        </div>
        <strong className="kpi-valor">{conteos.pagadas + conteos.anuladas}</strong>
        <div className="kpi-detalle tabular">
          <span>{conteos.anuladas} anuladas con trazabilidad conservada</span>
        </div>
      </button>
    </section>
  );
}
