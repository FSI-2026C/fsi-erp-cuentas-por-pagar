export interface ErrorApiPayload {
  codigo: string;
  mensaje: string;
  errores: Record<string, unknown>;
}
