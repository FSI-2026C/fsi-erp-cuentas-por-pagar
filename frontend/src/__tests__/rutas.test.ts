import { describe, expect, it } from "vitest";
import { resolverRuta, urlObligacion } from "../utils/rutas";

describe("Utilidades de enrutamiento por fragmento", () => {
  it("construye URLs de detalle y edición codificando caracteres reservados", () => {
    expect(urlObligacion("OBL-2026-0001")).toBe("#/obligaciones/OBL-2026-0001");
    expect(urlObligacion("OBL/2026 01", false)).toBe("#/obligaciones/OBL%2F2026%2001");
    expect(urlObligacion("OBL/2026 01", true)).toBe("#/obligaciones/OBL%2F2026%2001/editar");
  });

  it("resuelve rutas estáticas y normaliza barras finales", () => {
    expect(resolverRuta("#/obligaciones/", "")).toEqual({ vista: "listado", diagnostico: null });
    expect(resolverRuta("#/obligaciones/registrar", "")).toEqual({ vista: "nueva" });
    expect(resolverRuta("#/obligaciones/registrar/", "")).toEqual({ vista: "nueva" });
    expect(resolverRuta("#/proveedores", "")).toEqual({ vista: "proveedores" });
    expect(resolverRuta("#/proveedores/", "")).toEqual({ vista: "proveedores" });
  });

  it("prioriza el parámetro estado del fragmento sobre la búsqueda del documento", () => {
    expect(resolverRuta("#/obligaciones?estado=carga", "?estado=error")).toEqual({
      vista: "listado",
      diagnostico: "carga",
    });
  });

  it("resuelve rutas de detalle y edición y decodifica el código", () => {
    expect(resolverRuta("#/obligaciones/OBL-2026-0001", "")).toEqual({
      vista: "detalle",
      codigo: "OBL-2026-0001",
    });
    expect(resolverRuta("#/obligaciones/OBL-2026-0001/", "")).toEqual({
      vista: "detalle",
      codigo: "OBL-2026-0001",
    });
    expect(resolverRuta("#/obligaciones/OBL%2F2026/editar/", "")).toEqual({
      vista: "editar",
      codigo: "OBL/2026",
    });
  });

  it("clasifica rutas inexistentes o con secuencias inválidas como desconocidas", () => {
    expect(resolverRuta("#/obligaciones/OBL-1/otro", "")).toEqual({ vista: "desconocida" });
    expect(resolverRuta("#/ruta-inexistente", "")).toEqual({ vista: "desconocida" });
    expect(resolverRuta("#/obligaciones/%E0/editar", "")).toEqual({ vista: "desconocida" });
  });
});
