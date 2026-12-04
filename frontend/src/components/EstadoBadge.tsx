import type { CondicionVencimiento, EstadoObligacion, EstadoPago } from "../types/obligacion";

const etiquetas = {
  REGISTRADA: ["Registrada", "verde"],
  ANULADA: ["Anulada", "gris"],
  VIGENTE: ["Vigente", "gris"],
  VENCIDA: ["Vencida", "ambar"],
  PENDIENTE: ["Pendiente", "gris"],
  PARCIAL: ["Parcial", "ambar"],
  PAGADA: ["Pagada", "verde"],
  NO_APLICA: ["No aplica", "gris"],
} as const satisfies Record<EstadoObligacion | CondicionVencimiento | EstadoPago, readonly [string, string]>;

export function EstadoBadge({ valor }: { valor: keyof typeof etiquetas }) {
  const [texto, color] = etiquetas[valor];
  return <span className={`estado-badge estado-${color}`}>{texto}</span>;
}
