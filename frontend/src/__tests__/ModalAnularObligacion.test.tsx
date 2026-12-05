// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/http";
import { ModalAnularObligacion } from "../components/ModalAnularObligacion";
import type { Obligacion } from "../types/obligacion";
import { obligacion } from "./obligacion.fixture";

let showModalOriginal: PropertyDescriptor | undefined;
let closeOriginal: PropertyDescriptor | undefined;

beforeEach(() => {
  const prototipo = HTMLDialogElement.prototype;
  showModalOriginal = Object.getOwnPropertyDescriptor(prototipo, "showModal");
  closeOriginal = Object.getOwnPropertyDescriptor(prototipo, "close");
  Object.defineProperties(prototipo, {
    showModal: { configurable: true, value(this: HTMLDialogElement) { this.open = true; } },
    close: { configurable: true, value(this: HTMLDialogElement) { this.open = false; } },
  });
});

afterEach(() => {
  cleanup();
  const prototipo = HTMLDialogElement.prototype;
  if (showModalOriginal) Object.defineProperty(prototipo, "showModal", showModalOriginal);
  else Reflect.deleteProperty(prototipo, "showModal");
  if (closeOriginal) Object.defineProperty(prototipo, "close", closeOriginal);
  else Reflect.deleteProperty(prototipo, "close");
});

describe("ModalAnularObligacion", () => {
  it("presenta resumen de obligación sin serie, contador dinámico y cierre al cancelar", () => {
    const sinSerie: Obligacion = {
      ...obligacion,
      tipo_comprobante: "14",
      tipo_comprobante_detalle: { doc_tip_cod: "14", doc_tip_des: "Recibo por Servicios Públicos", doc_req_ser: false },
      obl_doc_ser: "",
      obl_doc_num: "00099120",
      moneda: "USD",
      obl_imp: "4200.00",
    };
    const cerrar = vi.fn();

    render(<ModalAnularObligacion obligacion={sinSerie} confirmar={vi.fn()} cerrar={cerrar} />);

    expect(screen.getByText("Distribuidora del Sur S.A.C.")).toBeInTheDocument();
    expect(screen.getByText("Recibo por Servicios Públicos · 00099120")).toBeInTheDocument();
    expect(screen.getByText("$ 4,200.00")).toBeInTheDocument();
    expect(screen.getByText(/El registro no se eliminará\./)).toBeInTheDocument();
    expect(screen.getByText("0/500 caracteres · Mínimo 10")).toBeInTheDocument();

    const motivo = screen.getByRole("textbox", { name: "Motivo de anulación" });
    fireEvent.change(motivo, { target: { value: "  Error de registro  " } });
    expect(screen.getByText("17/500 caracteres · Mínimo 10")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(cerrar).toHaveBeenCalledTimes(1);
  });

  it("bloquea acciones mientras confirma y cierra al completar exitosamente", async () => {
    let resolver!: () => void;
    const confirmar = vi.fn(
      () => new Promise<void>((resolve) => {
        resolver = resolve;
      }),
    );
    const cerrar = vi.fn();

    render(<ModalAnularObligacion obligacion={obligacion} confirmar={confirmar} cerrar={cerrar} />);

    const motivo = screen.getByRole("textbox", { name: "Motivo de anulación" });
    fireEvent.change(motivo, { target: { value: "Comprobante emitido con fecha incorrecta." } });
    fireEvent.click(screen.getByRole("button", { name: "Confirmar anulación" }));

    expect(confirmar).toHaveBeenCalledWith({ motivo: "Comprobante emitido con fecha incorrecta." });
    expect(screen.getByRole("button", { name: "Anulando…" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Cancelar" })).toBeDisabled();
    expect(motivo).toBeDisabled();

    fireEvent(screen.getByRole("dialog"), new Event("cancel", { cancelable: true }));
    expect(cerrar).not.toHaveBeenCalled();

    resolver();
    await waitFor(() => expect(cerrar).toHaveBeenCalledTimes(1));
  });

  it("vincula errores de campo devueltos por el servidor y los limpia al editar", async () => {
    const confirmar = vi.fn().mockRejectedValue(
      new ApiError(400, "ERROR_VALIDACION", "Revise los datos.", {
        motivo: ["El motivo contiene caracteres no permitidos."],
      }),
    );

    render(<ModalAnularObligacion obligacion={obligacion} confirmar={confirmar} cerrar={vi.fn()} />);

    const motivo = screen.getByRole("textbox", { name: "Motivo de anulación" });
    fireEvent.change(motivo, { target: { value: "Motivo de prueba válido" } });
    fireEvent.click(screen.getByRole("button", { name: "Confirmar anulación" }));

    expect(await screen.findByText("El motivo contiene caracteres no permitidos.")).toBeInTheDocument();
    expect(motivo).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByRole("alert")).toHaveTextContent("Revise los datos.");

    fireEvent.change(motivo, { target: { value: "Motivo corregido para anulación" } });
    expect(screen.queryByText("El motivo contiene caracteres no permitidos.")).not.toBeInTheDocument();
    expect(motivo).toHaveAttribute("aria-invalid", "false");
  });
});
