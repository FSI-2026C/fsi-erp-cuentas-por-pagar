// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { FiltrosObligaciones } from "../components/FiltrosObligaciones";
import type { Moneda, TipoComprobante } from "../types/catalogo";
import type { FiltrosObligacion } from "../types/obligacion";

afterEach(() => {
  cleanup();
});

const tipos: TipoComprobante[] = [
  { doc_tip_cod: "01", doc_tip_des: "Factura", doc_req_ser: true, doc_tip_est_reg: "A" },
  { doc_tip_cod: "14", doc_tip_des: "Recibo por Servicios Públicos", doc_req_ser: false, doc_tip_est_reg: "A" },
];

const monedas: Moneda[] = [
  { mon_cod: "PEN", mon_des: "Sol peruano", mon_est_reg: "A" },
  { mon_cod: "USD", mon_des: "Dólar estadounidense", mon_est_reg: "A" },
];

function renderizarFiltros(filtros: FiltrosObligacion = {}, extras?: {
  catalogosCargando?: boolean;
  errorCatalogos?: string;
  reintentarCatalogos?: () => void;
  cambiar?: (f: FiltrosObligacion) => void;
  limpiar?: () => void;
}) {
  const cambiar = extras?.cambiar ?? vi.fn();
  const limpiar = extras?.limpiar ?? vi.fn();
  const reintentarCatalogos = extras?.reintentarCatalogos ?? vi.fn();
  render(
    <FiltrosObligaciones
      filtros={filtros}
      tipos={tipos}
      monedas={monedas}
      catalogosCargando={extras?.catalogosCargando ?? false}
      errorCatalogos={extras?.errorCatalogos}
      reintentarCatalogos={reintentarCatalogos}
      cambiar={cambiar}
      limpiar={limpiar}
    />,
  );
  return { cambiar, limpiar, reintentarCatalogos };
}

describe("FiltrosObligaciones", () => {
  it("notifica búsqueda textual, cambios de estado compuesto y limpieza de filtros", () => {
    const { cambiar, limpiar } = renderizarFiltros({ estado: "REGISTRADA", vencimiento: "VENCIDA" });

    expect(screen.getByRole("combobox", { name: "Estado" })).toHaveValue("vencidas");

    fireEvent.change(screen.getByRole("searchbox", { name: "Buscar obligación" }), {
      target: { value: "F001-00001248" },
    });
    expect(cambiar).toHaveBeenCalledWith({ q: "F001-00001248" });

    fireEvent.change(screen.getByRole("combobox", { name: "Estado" }), { target: { value: "vigentes" } });
    expect(cambiar).toHaveBeenCalledWith({ estado: "REGISTRADA", vencimiento: "VIGENTE" });

    fireEvent.change(screen.getByRole("combobox", { name: "Estado" }), { target: { value: "anuladas" } });
    expect(cambiar).toHaveBeenCalledWith({ estado: "ANULADA", vencimiento: undefined });

    fireEvent.change(screen.getByRole("combobox", { name: "Estado" }), { target: { value: "todos" } });
    expect(cambiar).toHaveBeenCalledWith({ estado: undefined, vencimiento: undefined });

    fireEvent.click(screen.getByRole("button", { name: "Limpiar filtros" }));
    expect(limpiar).toHaveBeenCalledTimes(1);
  });

  it("actualiza moneda, tipo de comprobante, estado de pago y rangos de fechas en filtros adicionales", () => {
    const { cambiar } = renderizarFiltros();

    fireEvent.click(screen.getByText("Filtros adicionales"));

    fireEvent.change(screen.getByRole("combobox", { name: "Moneda" }), { target: { value: "USD" } });
    expect(cambiar).toHaveBeenCalledWith({ moneda: "USD" });

    fireEvent.change(screen.getByRole("combobox", { name: "Tipo de comprobante" }), { target: { value: "14" } });
    expect(cambiar).toHaveBeenCalledWith({ tipo_comprobante: "14" });

    fireEvent.change(screen.getByRole("combobox", { name: "Estado de pago" }), { target: { value: "PARCIAL" } });
    expect(cambiar).toHaveBeenCalledWith({ estado_pago: "PARCIAL" });

    fireEvent.change(screen.getByLabelText("Emisión desde"), { target: { value: "2026-11-01" } });
    expect(cambiar).toHaveBeenCalledWith({ fecha_emision_desde: "2026-11-01" });

    fireEvent.change(screen.getByLabelText("Vencimiento hasta"), { target: { value: "2026-12-31" } });
    expect(cambiar).toHaveBeenCalledWith({ fecha_vencimiento_hasta: "2026-12-31" });
  });

  it("deshabilita selectores dependientes al cargar y permite reintentar ante error de catálogos", () => {
    const { rerender } = render(
      <FiltrosObligaciones
        filtros={{}}
        tipos={[]}
        monedas={[]}
        catalogosCargando={true}
        reintentarCatalogos={vi.fn()}
        cambiar={vi.fn()}
        limpiar={vi.fn()}
      />,
    );

    fireEvent.click(screen.getByText("Filtros adicionales"));
    expect(screen.getByRole("combobox", { name: "Moneda" })).toBeDisabled();
    expect(screen.getByRole("combobox", { name: "Tipo de comprobante" })).toBeDisabled();
    expect(screen.getByRole("combobox", { name: "Estado de pago" })).toBeEnabled();

    const reintentar = vi.fn();
    rerender(
      <FiltrosObligaciones
        filtros={{}}
        tipos={[]}
        monedas={[]}
        catalogosCargando={false}
        errorCatalogos="No se pudieron cargar los catálogos."
        reintentarCatalogos={reintentar}
        cambiar={vi.fn()}
        limpiar={vi.fn()}
      />,
    );

    expect(screen.getByRole("combobox", { name: "Moneda" })).toBeDisabled();
    expect(screen.getByRole("combobox", { name: "Tipo de comprobante" })).toBeDisabled();
    expect(screen.getByRole("alert")).toHaveTextContent("No se pudieron cargar los catálogos.");
    fireEvent.click(screen.getByRole("button", { name: "Reintentar catálogos" }));
    expect(reintentar).toHaveBeenCalledTimes(1);
  });
});
