import type { ErrorApiPayload } from "../types/api";

export class ApiError extends Error implements ErrorApiPayload {
  constructor(
    readonly status: number,
    readonly codigo: string,
    readonly mensaje: string,
    readonly errores: Record<string, unknown> = {},
  ) {
    super(mensaje);
    this.name = "ApiError";
  }
}

function esObjeto(valor: unknown): valor is Record<string, unknown> {
  return typeof valor === "object" && valor !== null && !Array.isArray(valor);
}

export async function http<T>(ruta: string, opciones: RequestInit = {}): Promise<T> {
  const base = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api";
  const headers = new Headers(opciones.headers);
  headers.set("Accept", "application/json");
  if (opciones.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");

  let respuesta: Response;
  try {
    respuesta = await fetch(`${base.replace(/\/+$/, "")}${ruta}`, { ...opciones, headers });
  } catch (error) {
    if (opciones.signal?.aborted) throw error;
    throw new ApiError(0, "ERROR_RED", "No se pudo conectar con el servidor.");
  }

  if (respuesta.status === 204) return undefined as T;
  let cuerpo: unknown;
  try {
    cuerpo = await respuesta.json();
  } catch (error) {
    if (opciones.signal?.aborted) throw error;
    if (respuesta.ok) {
      throw new ApiError(respuesta.status, "RESPUESTA_INVALIDA", "El servidor devolvió una respuesta inválida.");
    }
  }

  if (respuesta.ok) return cuerpo as T;
  const datos = esObjeto(cuerpo) ? cuerpo : {};
  throw new ApiError(
    respuesta.status,
    typeof datos.codigo === "string" ? datos.codigo : `HTTP_${respuesta.status}`,
    typeof datos.mensaje === "string" ? datos.mensaje : `La solicitud no se completó (HTTP ${respuesta.status}).`,
    esObjeto(datos.errores) ? datos.errores : {},
  );
}

export function conConsulta(ruta: string, filtros: Record<string, string | number | undefined>): string {
  const consulta = new URLSearchParams();
  for (const [clave, valor] of Object.entries(filtros)) {
    if (valor !== undefined && valor !== "") consulta.set(clave, String(valor));
  }
  return consulta.size ? `${ruta}?${consulta}` : ruta;
}

const clavesGenerales = new Set(["non_field_errors", "__all__", "datos", "detail"]);

function leerMensajes(valor: unknown): string[] {
  if (typeof valor === "string") return [valor];
  if (Array.isArray(valor)) return valor.flatMap(leerMensajes);
  if (esObjeto(valor)) return Object.values(valor).flatMap(leerMensajes);
  return [];
}

export function extraerErroresCampo(error: unknown) {
  const campos: Record<string, string> = Object.create(null);
  if (!(error instanceof ApiError)) {
    return { campos, mensajeGeneral: "No se pudo completar la operación." };
  }

  const generales = [error.mensaje];
  for (const [campo, valor] of Object.entries(error.errores)) {
    const mensajes = leerMensajes(valor);
    if (clavesGenerales.has(campo)) generales.push(...mensajes);
    else if (mensajes.length) campos[campo] = mensajes.join(" ");
  }
  return { campos, mensajeGeneral: [...new Set(generales)].join(" ") };
}
