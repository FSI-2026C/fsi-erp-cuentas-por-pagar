import { catalogosApi } from "../api/catalogos";
import { useConsulta } from "./useConsulta";

async function cargarCatalogos(signal: AbortSignal) {
  const [tipos, monedas] = await Promise.all([
    catalogosApi.listarTiposComprobante(true, signal),
    catalogosApi.listarMonedas(true, signal),
  ]);
  return { tipos, monedas };
}

export function useCatalogos(habilitado = true) {
  return useConsulta(cargarCatalogos, habilitado);
}
