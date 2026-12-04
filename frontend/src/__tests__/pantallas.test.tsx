// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/http";
import { ModalAnularObligacion } from "../components/ModalAnularObligacion";
import { FormularioObligacionPage } from "../pages/FormularioObligacionPage";
import { ListadoObligacionesPage } from "../pages/ListadoObligacionesPage";
import { obligacion } from "./obligacion.fixture";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

function apiSimulada() {
  vi.stubEnv("VITE_API_URL", "/api");
  const fetchMock = vi.fn(async (ruta: string, opciones?: RequestInit) => {
    if (opciones?.method === "PATCH") {
      return Response.json({ codigo: "ERROR_VALIDACION", mensaje: "Revise los datos.", errores: { obl_doc_num: ["Número rechazado."] } }, { status: 400 });
    }
    if (ruta.includes("tipos-comprobante")) return Response.json([
      { ...obligacion.tipo_comprobante_detalle, doc_tip_est_reg: "A" },
      { doc_tip_cod: "14", doc_tip_des: "Recibo", doc_req_ser: false, doc_tip_est_reg: "A" },
    ]);
    if (ruta.includes("catalogos/monedas")) return Response.json([{ ...obligacion.moneda_detalle, mon_est_reg: "A" }]);
    if (ruta.endsWith(`/obligaciones/${obligacion.obl_cod}/`)) return Response.json(obligacion);
    if (ruta.includes("proveedores")) return Response.json([obligacion.proveedor_detalle]);
    return Response.json({ count: 2, next: null, previous: null, results: [
      obligacion,
      { ...obligacion, obl_cod: "OBL-2026-0002", obl_doc_num: "00001249", obl_est: "ANULADA", condicion_vencimiento: "NO_APLICA" },
    ] });
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

describe("Operación del listado y los formularios", () => {
  it("consulta la API real por defecto y conserva la consulta de anuladas", async () => {
    const fetchMock = apiSimulada();
    render(<ListadoObligacionesPage diagnostico={null} />);
    const acciones = await screen.findByRole("group", { name: "Acciones de F001-00001249" });
    expect(fetchMock).toHaveBeenCalledWith("/api/obligaciones/?page=1&page_size=8", expect.anything());
    expect(within(acciones).getByRole("link", { name: "Ver" })).toHaveAttribute("href", "#/obligaciones/OBL-2026-0002");
    expect(within(acciones).getByRole("button", { name: "Editar" })).toBeDisabled();
    expect(within(acciones).getByRole("button", { name: "Anular" })).toBeDisabled();
    expect(screen.getByText("Vencida")).toBeInTheDocument();
  });

  it("muestra el error de diagnóstico y consulta la API al reintentar", async () => {
    const fetchMock = apiSimulada();
    render(<ListadoObligacionesPage diagnostico="error" />);
    expect(screen.getByRole("alert")).toHaveTextContent("No se pudo consultar el listado");
    expect(fetchMock).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(await screen.findByRole("table", { name: "Obligaciones" })).toBeInTheDocument();
  });

  it("cambia la obligatoriedad de serie de acuerdo con el catálogo", async () => {
    apiSimulada();
    render(<FormularioObligacionPage />);
    const tipo = await screen.findByRole("combobox", { name: "Tipo de comprobante" });
    fireEvent.change(tipo, { target: { value: "01" } });
    expect(screen.getByRole("textbox", { name: "Serie" })).toBeRequired();
    fireEvent.change(tipo, { target: { value: "14" } });
    expect(screen.getByRole("textbox", { name: /^Serie/ })).not.toBeRequired();
  });

  it("inhabilita los datos económicos y vincula errores del PATCH al campo", async () => {
    const fetchMock = apiSimulada();
    render(<FormularioObligacionPage codigo={obligacion.obl_cod} />);
    const numero = await screen.findByRole("textbox", { name: "Número" });
    for (const etiqueta of ["Proveedor", "Moneda", "Importe"]) {
      expect(screen.getByLabelText(new RegExp(`^${etiqueta}(?:\\s*\\*)?$`))).toBeDisabled();
    }
    fireEvent.change(numero, { target: { value: "123" } });
    fireEvent.click(screen.getByRole("button", { name: "Guardar cambios" }));
    expect(await screen.findByText("Número rechazado.")).toBeInTheDocument();
    expect(numero).toHaveAttribute("aria-invalid", "true");
    expect(fetchMock).toHaveBeenCalledWith(`/api/obligaciones/${obligacion.obl_cod}/`,
      expect.objectContaining({ method: "PATCH", body: JSON.stringify({ obl_doc_num: "123" }) }));
  });

  it("valida el motivo de anulación y conserva el modal ante un conflicto", async () => {
    const prototipo = HTMLDialogElement.prototype;
    const showModal = Object.getOwnPropertyDescriptor(prototipo, "showModal");
    const close = Object.getOwnPropertyDescriptor(prototipo, "close");
    Object.defineProperties(prototipo, {
      showModal: { configurable: true, value(this: HTMLDialogElement) { this.open = true; } },
      close: { configurable: true, value(this: HTMLDialogElement) { this.open = false; } },
    });
    try {
      const confirmar = vi.fn().mockRejectedValue(new ApiError(409, "ESTADO_INVALIDO", "La obligación tiene pagos vigentes."));
      const cerrar = vi.fn();
      render(<ModalAnularObligacion obligacion={obligacion} confirmar={confirmar} cerrar={cerrar} />);
      const boton = screen.getByRole("button", { name: "Confirmar anulación" });
      fireEvent.click(boton);
      expect(screen.getByText("El motivo debe tener al menos 10 caracteres.")).toBeInTheDocument();
      expect(confirmar).not.toHaveBeenCalled();
      fireEvent.change(screen.getByRole("textbox", { name: "Motivo de anulación" }), { target: { value: " Comprobante registrado por error. " } });
      fireEvent.click(boton);
      await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("La obligación tiene pagos vigentes."));
      expect(confirmar).toHaveBeenCalledWith({ motivo: "Comprobante registrado por error." });
      expect(screen.getByRole("dialog")).toBeInTheDocument();
      expect(cerrar).not.toHaveBeenCalled();
    } finally {
      cleanup();
      if (showModal) Object.defineProperty(prototipo, "showModal", showModal);
      else Reflect.deleteProperty(prototipo, "showModal");
      if (close) Object.defineProperty(prototipo, "close", close);
      else Reflect.deleteProperty(prototipo, "close");
    }
  });
});
