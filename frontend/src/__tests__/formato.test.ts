import { describe, expect, it } from "vitest";
import {
  centavosATexto, formatearComprobante, formatearFecha, formatearFechaHora,
  formatearImporte, razonCentavos, sumarImportesTexto, textoACentavos,
} from "../utils/formato";

describe("Formato de obligaciones", () => {
  it("agrupa miles y conserva los decimales sin pérdida de precisión", () => {
    expect(formatearImporte("PEN", "12450.00")).toBe("S/ 12,450.00");
    expect(formatearImporte("USD", "4200")).toBe("$ 4,200.00");
    expect(formatearImporte("PEN", "900719925474099312345.07")).toBe("S/ 900,719,925,474,099,312,345.07");
    expect(formatearImporte("USD", "-15.2")).toBe("$ -15.20");
    expect(formatearImporte("PEN", "1.239")).toBe("—");
  });

  it("conserva el día de la fecha civil y valida fechas imposibles", () => {
    expect(formatearFecha("2026-10-01")).toBe("01/10/2026");
    expect(formatearFecha("2024-02-29")).toBe("29/02/2024");
    expect(formatearFecha("2026-02-29")).toBe("—");
  });

  it("expresa la fecha y hora de auditoría en Lima", () => {
    const fechaHora = formatearFechaHora("2026-12-03T02:15:00Z");
    expect(fechaHora).toMatch(/02\/12\/2026.*21:15/);
    expect(formatearFechaHora(null)).toBe("—");
  });

  it("presenta comprobantes sin serie sin agregar un separador", () => {
    expect(formatearComprobante("", "00001248")).toBe("00001248");
  });

  it("opera importes y razones en centavos exactos con BigInt", () => {
    expect(textoACentavos("12450.5")).toBe(1245050n);
    expect(centavosATexto(1245050n)).toBe("12450.50");
    expect(sumarImportesTexto("9007199254740993.10", "0.20")).toBe("9007199254740993.30");
    expect(sumarImportesTexto("999999999999.99", "0.01")).toBe("1000000000000.00");
    expect(razonCentavos(25000n, 100000n)).toBe(0.25);
  });
});
