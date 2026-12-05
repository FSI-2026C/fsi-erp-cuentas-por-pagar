// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { EstadoBadge } from "../components/EstadoBadge";
import type { CondicionVencimiento, EstadoObligacion, EstadoPago } from "../types/obligacion";

afterEach(() => {
  cleanup();
});

type ValorBadge = EstadoObligacion | CondicionVencimiento | EstadoPago;

describe("EstadoBadge", () => {
  it.each<[ValorBadge, string, string]>([
    ["REGISTRADA", "Registrada", "estado-verde"],
    ["ANULADA", "Anulada", "estado-gris"],
    ["VIGENTE", "Vigente", "estado-gris"],
    ["VENCIDA", "Vencida", "estado-ambar"],
    ["PENDIENTE", "Pendiente", "estado-gris"],
    ["PARCIAL", "Parcial", "estado-ambar"],
    ["PAGADA", "Pagada", "estado-verde"],
    ["NO_APLICA", "No aplica", "estado-gris"],
  ])("muestra la etiqueta y color semántico para %s", (valor, etiquetaEsperada, claseColor) => {
    render(<EstadoBadge valor={valor} />);
    const badge = screen.getByText(etiquetaEsperada);
    expect(badge.tagName).toBe("SPAN");
    expect(badge).toHaveClass("estado-badge", claseColor);
  });
});
