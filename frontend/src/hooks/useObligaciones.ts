import { useCallback, useState } from "react";
import { obligacionesApi } from "../api/obligaciones";
import type {
  AnularObligacionPayload, FiltrosObligacion, ObligacionEdicionPayload,
  ObligacionNuevaPayload, ObligacionPaginada,
} from "../types/obligacion";
import { useConsulta } from "./useConsulta";

export const TAMANO_PAGINA = 8;
const filtrosIniciales: FiltrosObligacion = { page: 1, page_size: TAMANO_PAGINA };
const vacio: ObligacionPaginada = { count: 0, next: null, previous: null, results: [] };

export function useObligaciones(diagnostico: string | null) {
  const [filtros, setFiltros] = useState(filtrosIniciales);
  const [reintentoReal, setReintentoReal] = useState(false);
  const escenario = reintentoReal ? null : diagnostico;
  const simulado = escenario === "vacio" || escenario === "carga" || escenario === "error";
  const cargar = useCallback((signal: AbortSignal) => obligacionesApi.listar({ ...filtros, q: filtros.q?.trim() }, signal), [filtros]);
  const consulta = useConsulta(cargar, !simulado);

  function recargar() {
    setReintentoReal(true);
    consulta.recargar();
  }

  async function anular(cod: string, payload: AnularObligacionPayload) {
    await obligacionesApi.anular(cod, payload);
    setFiltros((actuales) => ({ ...actuales, page: 1 }));
  }

  return {
    filtros,
    diagnosticoActivo: simulado,
    cambiarFiltros: (cambios: FiltrosObligacion) => setFiltros((actuales) => ({ ...actuales, ...cambios, page: 1 })),
    aplicarFiltrosExactos: (nuevos: FiltrosObligacion) => setFiltros({ ...filtrosIniciales, ...nuevos, page: 1 }),
    cambiarPagina: (page: number) => setFiltros((actuales) => ({ ...actuales, page })),
    limpiarFiltros: () => setFiltros(filtrosIniciales),
    datos: escenario === "vacio" ? vacio : consulta.datos,
    cargando: escenario === "carga" || consulta.cargando,
    error: escenario === "error" ? "No se pudo consultar el listado de obligaciones." : consulta.error,
    recargar,
    anular,
  };
}

export function useObligacion(cod: string) {
  const cargar = useCallback((signal: AbortSignal) => obligacionesApi.obtener(cod, signal), [cod]);
  const consulta = useConsulta(cargar);

  return {
    ...consulta,
    anular: (payload: AnularObligacionPayload) => obligacionesApi.anular(cod, payload),
  };
}

export function useMutacionObligaciones() {
  return {
    crear: (datos: ObligacionNuevaPayload) => obligacionesApi.crear(datos),
    actualizar: (cod: string, cambios: ObligacionEdicionPayload) => obligacionesApi.actualizar(cod, cambios),
  };
}
