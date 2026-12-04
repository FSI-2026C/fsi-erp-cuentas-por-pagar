import type { Moneda, TipoComprobante } from "../types/catalogo";
import { conConsulta, http } from "./http";

export const catalogosApi = {
  listarTiposComprobante: (soloActivos = true, signal?: AbortSignal) =>
    http<TipoComprobante[]>(conConsulta("/catalogos/tipos-comprobante/", { solo_activos: String(soloActivos) }), { signal }),
  listarMonedas: (soloActivos = true, signal?: AbortSignal) =>
    http<Moneda[]>(conConsulta("/catalogos/monedas/", { solo_activos: String(soloActivos) }), { signal }),
};
