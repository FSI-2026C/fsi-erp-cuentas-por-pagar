import type {
  AnularObligacionPayload, FiltrosObligacion, Obligacion, ObligacionEdicionPayload,
  ObligacionNuevaPayload, ObligacionPaginada, ResumenObligaciones,
} from "../types/obligacion";
import { conConsulta, http } from "./http";

const ruta = "/obligaciones/";
const detalle = (cod: string) => `${ruta}${encodeURIComponent(cod)}/`;

export const obligacionesApi = {
  listar: (filtros: FiltrosObligacion, signal?: AbortSignal) =>
    http<ObligacionPaginada>(conConsulta(ruta, { ...filtros }), { signal }),
  resumen: (signal?: AbortSignal) =>
    http<ResumenObligaciones>(`${ruta}resumen/`, { signal }),
  obtener: (cod: string, signal?: AbortSignal) => http<Obligacion>(detalle(cod), { signal }),
  crear: (datos: ObligacionNuevaPayload) =>
    http<Obligacion>(ruta, { method: "POST", body: JSON.stringify(datos) }),
  actualizar: (cod: string, cambios: ObligacionEdicionPayload) =>
    http<Obligacion>(detalle(cod), { method: "PATCH", body: JSON.stringify(cambios) }),
  anular: (cod: string, payload: AnularObligacionPayload) =>
    http<Obligacion>(`${detalle(cod)}anular/`, { method: "POST", body: JSON.stringify(payload) }),
};
