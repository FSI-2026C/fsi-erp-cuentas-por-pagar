import { useCallback, useState } from "react";
import { proveedoresApi } from "../api/proveedores";
import type { EstadoRegistro, ProveedorPayload } from "../types/proveedor";
import { useConsulta } from "./useConsulta";

export function useProveedores(estadoInicial?: EstadoRegistro, habilitada = true) {
  const [q, setQ] = useState("");
  const [estado, setEstado] = useState(estadoInicial);
  const cargar = useCallback((signal: AbortSignal) => proveedoresApi.listar(q, estado, signal), [q, estado]);
  const consulta = useConsulta(cargar, habilitada);

  async function crear(datos: ProveedorPayload) {
    const proveedor = await proveedoresApi.crear(datos);
    consulta.recargar();
    return proveedor;
  }

  async function actualizar(cod: string, cambios: Partial<ProveedorPayload>) {
    const proveedor = await proveedoresApi.actualizar(cod, cambios);
    consulta.recargar();
    return proveedor;
  }

  return { ...consulta, q, setQ, estado, setEstado, crear, actualizar };
}
