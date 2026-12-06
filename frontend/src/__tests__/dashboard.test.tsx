// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { GraficoDistribucionCxP } from "../components/GraficoDistribucionCxP";
import { PanelAlertasVencimiento } from "../components/PanelAlertasVencimiento";
import { ResumenOperativoCxP } from "../components/ResumenOperativoCxP";
import type { ResumenObligaciones } from "../types/obligacion";

afterEach(() => {
  cleanup();
});

const resumenEjemplo: ResumenObligaciones = {
  fecha_corte: "2026-12-06",
  conteos: {
    total_registradas: 5,
    pendientes_pago: 4,
    vencidas: 1,
    por_vencer_7d: 2,
    pagadas: 1,
    anuladas: 1,
  },
  saldos_por_moneda: [
    {
      moneda: "PEN",
      mon_des: "Sol",
      total_registrado: "14500.00",
      saldo_por_pagar: "12450.00",
      saldo_vencido: "3200.00",
      cantidad_pendientes: 3,
    },
    {
      moneda: "USD",
      mon_des: "Dólar estadounidense",
      total_registrado: "950.00",
      saldo_por_pagar: "950.00",
      saldo_vencido: "0.00",
      cantidad_pendientes: 1,
    },
  ],
  por_estado: [
    { clave: "VENCIDA", etiqueta: "Vencidas", cantidad: 1, saldo_pen: "3200.00", saldo_usd: "0.00" },
    { clave: "PROXIMA", etiqueta: "Próximas (<= 7d)", cantidad: 2, saldo_pen: "5000.00", saldo_usd: "950.00" },
    { clave: "VIGENTE", etiqueta: "Vigentes al día", cantidad: 1, saldo_pen: "4250.00", saldo_usd: "0.00" },
    { clave: "PAGADA", etiqueta: "Pagadas", cantidad: 1, saldo_pen: "0.00", saldo_usd: "0.00" },
    { clave: "ANULADA", etiqueta: "Anuladas", cantidad: 1, saldo_pen: "0.00", saldo_usd: "0.00" },
  ],
  por_proveedor: [
    { prv_cod: "PRV-0001", prv_nom: "Distribuidora del Sur S.A.C.", cantidad: 3, saldo_pen: "12450.00", saldo_usd: "0.00" },
    { prv_cod: "PRV-0002", prv_nom: "Servicios Logísticos S.A.", cantidad: 1, saldo_pen: "0.00", saldo_usd: "950.00" },
  ],
  alertas_vencimiento: [
    {
      obl_cod: "OBL-2026-0001",
      comprobante: "F001-00001248",
      prv_nom: "Distribuidora del Sur S.A.C.",
      obl_fec_ven: "2026-12-01",
      moneda: "PEN",
      saldo: "3200.00",
      condicion_vencimiento: "VENCIDA",
      dias_restantes: -5,
    },
    {
      obl_cod: "OBL-2026-0002",
      comprobante: "99120",
      prv_nom: "Servicios Logísticos S.A.",
      obl_fec_ven: "2026-12-08",
      moneda: "USD",
      saldo: "950.00",
      condicion_vencimiento: "VIGENTE",
      dias_restantes: 2,
    },
  ],
};

describe("ResumenOperativoCxP", () => {
  it("alterna entre PEN y USD en la tarjeta principal y aplica filtros al pulsar tarjetas", () => {
    const aplicarFiltro = vi.fn();
    render(
      <ResumenOperativoCxP
        resumen={resumenEjemplo}
        cargando={false}
        reintentar={vi.fn()}
        filtrosActuales={{}}
        aplicarFiltro={aplicarFiltro}
      />,
    );

    expect(screen.getByText("S/ 12,450.00")).toBeInTheDocument();
    expect(screen.getByText("USD: $ 950.00")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "USD" }));
    expect(screen.getByText("$ 950.00")).toBeInTheDocument();
    expect(screen.getByText("PEN: S/ 12,450.00")).toBeInTheDocument();
    expect(aplicarFiltro).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: /Obligaciones pendientes/i }));
    expect(aplicarFiltro).toHaveBeenCalledWith({ estado: "REGISTRADA" });

    fireEvent.click(screen.getByRole("button", { name: /Vencidas y próximas/i }));
    expect(aplicarFiltro).toHaveBeenCalledWith({ estado: "REGISTRADA", vencimiento: "VENCIDA" });
  });
});

describe("GraficoDistribucionCxP", () => {
  it("cambia de dimensión y métrica y filtra al seleccionar una barra", () => {
    const aplicarFiltro = vi.fn();
    render(
      <GraficoDistribucionCxP
        resumen={resumenEjemplo}
        filtrosActuales={{}}
        aplicarFiltro={aplicarFiltro}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Saldo PEN" }));
    expect(screen.getAllByText("S/ 12,450.00").length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText("S/ 3,200.00")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Por proveedor" }));
    const barraProveedor = screen.getByRole("button", { name: /Distribuidora del Sur S\.A\.C\./i });
    fireEvent.click(barraProveedor);
    expect(aplicarFiltro).toHaveBeenCalledWith({ proveedor: "PRV-0001" });
  });
});

describe("PanelAlertasVencimiento", () => {
  it("presenta alertas ordenadas con enlace al detalle y acceso a vencidas", () => {
    const aplicarFiltro = vi.fn();
    render(
      <PanelAlertasVencimiento
        alertas={resumenEjemplo.alertas_vencimiento}
        totalVencidas={1}
        aplicarFiltro={aplicarFiltro}
      />,
    );

    expect(screen.getByText("F001-00001248")).toBeInTheDocument();
    expect(screen.getByText("Venció hace 5 días")).toBeInTheDocument();
    expect(screen.getByText("En 2 días")).toBeInTheDocument();

    const enlaces = screen.getAllByRole("link", { name: "Ver detalle" });
    expect(enlaces[0]).toHaveAttribute("href", "#/obligaciones/OBL-2026-0001");

    fireEvent.click(screen.getByRole("button", { name: "Ver vencidas (1)" }));
    expect(aplicarFiltro).toHaveBeenCalledWith({ estado: "REGISTRADA", vencimiento: "VENCIDA" });
  });
});
