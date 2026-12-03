import type { EstadoRegistro, Proveedor, ProveedorPayload } from "../types/proveedor";
import { conConsulta, http } from "./http";

const ruta = "/proveedores/";

export const proveedoresApi = {
  listar: (q?: string, estado?: EstadoRegistro, signal?: AbortSignal) =>
    http<Proveedor[]>(conConsulta(ruta, { q: q?.trim(), estado }), { signal }),
  crear: (datos: ProveedorPayload) =>
    http<Proveedor>(ruta, { method: "POST", body: JSON.stringify(datos) }),
  actualizar: (cod: string, datos: Partial<ProveedorPayload>) =>
    http<Proveedor>(`${ruta}${encodeURIComponent(cod)}/`, { method: "PATCH", body: JSON.stringify(datos) }),
};
