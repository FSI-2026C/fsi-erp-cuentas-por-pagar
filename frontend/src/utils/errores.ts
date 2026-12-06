import type { ErrorApiPayload } from "../types/api";

function esObjeto(valor: unknown): valor is Record<string, unknown> {
  return typeof valor === "object" && valor !== null && !Array.isArray(valor);
}

function esErrorApi(error: unknown): error is Error & ErrorApiPayload {
  if (!(error instanceof Error)) return false;
  const candidato = error as Partial<ErrorApiPayload>;
  return typeof candidato.codigo === "string"
    && typeof candidato.mensaje === "string"
    && esObjeto(candidato.errores);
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
  if (!esErrorApi(error)) {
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
