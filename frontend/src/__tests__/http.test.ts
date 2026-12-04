import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, extraerErroresCampo, http } from "../api/http";
import { obligacionesApi } from "../api/obligaciones";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe("Cliente HTTP", () => {
  it("codifica filtros y consulta la URL configurada", async () => {
    vi.stubEnv("VITE_API_URL", "/api/");
    const pagina = { count: 0, next: null, previous: null, results: [] };
    const fetchMock = vi.fn().mockResolvedValue(Response.json(pagina));
    vi.stubGlobal("fetch", fetchMock);
    await expect(obligacionesApi.listar({ q: "A & B", page: 1, page_size: 8 })).resolves.toEqual(pagina);
    const [url, opciones] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/obligaciones/?q=A+%26+B&page=1&page_size=8");
    expect(opciones.headers.get("Accept")).toBe("application/json");
  });

  it("preserva código, estado y errores estructurados de la API", async () => {
    vi.stubEnv("VITE_API_URL", undefined);
    const errores = { obl_imp: ["Importe inválido."], non_field_errors: ["Revise los importes."], referencias_compra: [{ ref_ext: ["Referencia inválida."] }] };
    const fetchMock = vi.fn().mockResolvedValue(Response.json({ codigo: "ERROR_VALIDACION", mensaje: "Revise los datos.", errores }, { status: 400 }));
    vi.stubGlobal("fetch", fetchMock);
    const respuesta = await http("/obligaciones/").catch((error: unknown) => error);
    expect(fetchMock.mock.calls[0][0]).toBe("http://localhost:8000/api/obligaciones/");
    expect(respuesta).toBeInstanceOf(ApiError);
    expect(respuesta).toMatchObject({ status: 400, codigo: "ERROR_VALIDACION", mensaje: "Revise los datos.", errores });
    expect(extraerErroresCampo(respuesta)).toEqual({
      campos: { obl_imp: "Importe inválido.", referencias_compra: "Referencia inválida." },
      mensajeGeneral: "Revise los datos. Revise los importes.",
    });
  });

  it("normaliza fallos de conexión y respuestas de error sin JSON", async () => {
    const fetchMock = vi.fn().mockRejectedValueOnce(new TypeError("Failed to fetch"))
      .mockResolvedValueOnce(new Response("Servicio no disponible", { status: 503 }));
    vi.stubGlobal("fetch", fetchMock);
    await expect(http("/obligaciones/")).rejects.toMatchObject({ status: 0, codigo: "ERROR_RED" });
    await expect(http("/obligaciones/")).rejects.toMatchObject({ status: 503, codigo: "HTTP_503" });
  });
});
