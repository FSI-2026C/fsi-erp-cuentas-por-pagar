import { useEffect, useReducer, useState } from "react";
import { extraerErroresCampo } from "../api/http";

export function useConsulta<T>(cargar: (signal: AbortSignal) => Promise<T>, habilitada = true) {
  const [version, recargar] = useReducer((actual: number) => actual + 1, 0);
  const [respuesta, setRespuesta] = useState<{
    cargar: typeof cargar;
    version: number;
    datos?: T;
    error?: string;
  }>();

  useEffect(() => {
    if (!habilitada) return;
    const controlador = new AbortController();
    void cargar(controlador.signal).then(
      (datos) => {
        if (!controlador.signal.aborted) setRespuesta({ cargar, version, datos });
      },
      (error: unknown) => {
        if (!controlador.signal.aborted) {
          setRespuesta({ cargar, version, error: extraerErroresCampo(error).mensajeGeneral });
        }
      },
    );
    return () => controlador.abort();
  }, [cargar, version, habilitada]);

  const actual = habilitada && respuesta?.cargar === cargar && respuesta.version === version ? respuesta : undefined;
  return { datos: actual?.datos, error: actual?.error, cargando: habilitada && !actual, recargar };
}
