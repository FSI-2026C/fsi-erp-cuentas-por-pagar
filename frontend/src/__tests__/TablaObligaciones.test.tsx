// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { TablaObligaciones } from "../components/TablaObligaciones";
import type { Obligacion, ObligacionPaginada } from "../types/obligacion";
import { obligacion } from "./obligacion.fixture";

afterEach(() => {
  cleanup();
});

const obligacionVigenteSinSerie: Obligacion = {
  ...obligacion,
  obl_cod: "OBL-2026-0005",
  tipo_comprobante: "14",
  tipo_comprobante_detalle: { doc_tip_cod: "14", doc_tip_des: "Recibo por Servicios Públicos", doc_req_ser: false },
  obl_doc_ser: "",
  obl_doc_num: "00099120",
  obl_fec_emi: "2026-11-22",
  obl_fec_ven: "2026-12-18",
  moneda: "USD",
  moneda_detalle: { mon_cod: "USD", mon_des: "Dólares" },
  obl_imp: "640.50",
  saldo: "640.50",
  condicion_vencimiento: "VIGENTE",
};

const obligacionAnulada: Obligacion = {
  ...obligacion,
  obl_cod: "OBL-2026-0006",
  obl_doc_ser: "F002",
  obl_doc_num: "00000812",
  obl_est: "ANULADA",
  condicion_vencimiento: "NO_APLICA",
  estado_pago: "NO_APLICA",
  saldo: "0.00",
};

describe("TablaObligaciones", () => {
  it("formatea comprobantes con o sin serie, fechas, importes y acciones diferenciadas", () => {
    const solicitarAnulacion = vi.fn();
    const datos: ObligacionPaginada = {
      count: 2,
      next: null,
      previous: null,
      results: [obligacionVigenteSinSerie, obligacionAnulada],
    };

    render(
      <TablaObligaciones
        datos={datos}
        pagina={1}
        tamano={8}
        cambiarPagina={vi.fn()}
        solicitarAnulacion={solicitarAnulacion}
      />,
    );

    const tabla = screen.getByRole("table", { name: "Obligaciones" });
    const filas = within(tabla).getAllByRole("row");
    expect(filas).toHaveLength(3);

    const filaVigente = filas[1];
    expect(within(filaVigente).getByText("00099120")).toBeInTheDocument();
    expect(within(filaVigente).getByText("Recibo por Servicios Públicos")).toBeInTheDocument();
    expect(within(filaVigente).getByText("RUC 20900123451")).toBeInTheDocument();
    expect(within(filaVigente).getByText("22/11/2026")).toBeInTheDocument();
    expect(within(filaVigente).getByText("18/12/2026")).toBeInTheDocument();
    expect(within(filaVigente).getByText("$ 640.50")).toBeInTheDocument();
    expect(within(filaVigente).getByText("Registrada")).toBeInTheDocument();
    expect(within(filaVigente).queryByText("Vigente")).not.toBeInTheDocument();
    expect(within(filaVigente).queryByText("Vencida")).not.toBeInTheDocument();

    expect(within(filaVigente).getByRole("link", { name: "Ver" })).toHaveAttribute("href", "#/obligaciones/OBL-2026-0005");
    expect(within(filaVigente).getByRole("link", { name: "Editar" })).toHaveAttribute("href", "#/obligaciones/OBL-2026-0005/editar");
    const botonAnular = within(filaVigente).getByRole("button", { name: "Anular" });
    expect(botonAnular).toBeEnabled();
    fireEvent.click(botonAnular);
    expect(solicitarAnulacion).toHaveBeenCalledTimes(1);
    expect(solicitarAnulacion).toHaveBeenCalledWith(obligacionVigenteSinSerie);

    const filaAnulada = filas[2];
    expect(within(filaAnulada).getByText("F002-00000812")).toBeInTheDocument();
    expect(within(filaAnulada).getByText("Anulada")).toBeInTheDocument();
    expect(within(filaAnulada).getByRole("button", { name: "Editar" })).toBeDisabled();
    expect(within(filaAnulada).getByRole("button", { name: "Anular" })).toBeDisabled();
  });

  it("muestra el rango paginado y dispara los cambios de página habilitados", () => {
    const cambiarPagina = vi.fn();
    const datos: ObligacionPaginada = {
      count: 18,
      next: "/api/obligaciones/?page=3&page_size=8",
      previous: "/api/obligaciones/?page=1&page_size=8",
      results: [obligacion, obligacionVigenteSinSerie],
    };

    render(
      <TablaObligaciones
        datos={datos}
        pagina={2}
        tamano={8}
        cambiarPagina={cambiarPagina}
        solicitarAnulacion={vi.fn()}
      />,
    );

    expect(screen.getByText("9–10 de 18 obligaciones")).toBeInTheDocument();
    expect(screen.getByText("Página 2 de 3")).toBeInTheDocument();

    const anterior = screen.getByRole("button", { name: "Anterior" });
    const siguiente = screen.getByRole("button", { name: "Siguiente" });
    expect(anterior).toBeEnabled();
    expect(siguiente).toBeEnabled();

    fireEvent.click(anterior);
    fireEvent.click(siguiente);
    expect(cambiarPagina).toHaveBeenNthCalledWith(1, 1);
    expect(cambiarPagina).toHaveBeenNthCalledWith(2, 3);
  });

  it("deshabilita los botones de paginación cuando no existe página previa ni siguiente", () => {
    const datos: ObligacionPaginada = {
      count: 1,
      next: null,
      previous: null,
      results: [obligacion],
    };

    render(
      <TablaObligaciones
        datos={datos}
        pagina={1}
        tamano={8}
        cambiarPagina={vi.fn()}
        solicitarAnulacion={vi.fn()}
      />,
    );

    expect(screen.getByText("1–1 de 1 obligaciones")).toBeInTheDocument();
    expect(screen.getByText("Página 1 de 1")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Anterior" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Siguiente" })).toBeDisabled();
  });
});
