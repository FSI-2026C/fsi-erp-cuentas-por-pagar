const simbolos: Record<string, string> = { PEN: "S/", USD: "$" };

export function formatearImporte(moneda: string, valor: string): string {
  const partes = /^(-?)(\d+)(?:\.(\d{1,2}))?$/.exec(valor);
  if (!partes) return "—";
  const [, signo, entero, decimal = ""] = partes;
  const miles = entero.replace(/^0+(?=\d)/, "").replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return `${simbolos[moneda] ?? moneda} ${signo}${miles}.${decimal.padEnd(2, "0")}`;
}

export function fechaIsoValida(fecha: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(fecha) || fecha.startsWith("0000")) return false;
  const instante = new Date(`${fecha}T00:00:00Z`);
  return !Number.isNaN(instante.getTime()) && instante.toISOString().slice(0, 10) === fecha;
}

export function formatearFecha(fecha: string): string {
  return fechaIsoValida(fecha) ? fecha.split("-").reverse().join("/") : "—";
}

const fechaHoraLima = new Intl.DateTimeFormat("es-PE", {
  timeZone: "America/Lima", day: "2-digit", month: "2-digit", year: "numeric",
  hour: "2-digit", minute: "2-digit", hourCycle: "h23",
});

export function formatearFechaHora(fecha: string | null): string {
  if (!fecha) return "—";
  const instante = new Date(fecha);
  return Number.isNaN(instante.getTime()) ? "—" : fechaHoraLima.format(instante);
}

export function formatearComprobante(serie: string, numero: string): string {
  return serie ? `${serie}-${numero}` : numero;
}

export function nombreDocumentoIdentidad(tipo: string): string {
  if (tipo === "6") return "RUC";
  if (tipo === "1") return "DNI";
  return `Tipo ${tipo}`;
}

export function textoACentavos(valor: string): bigint {
  const partes = /^(-?)(\d+)(?:\.(\d{1,2}))?$/.exec(valor.trim());
  if (!partes) return 0n;
  const [, signo, entero, decimal = ""] = partes;
  const magnitud = BigInt(entero) * 100n + BigInt(decimal.padEnd(2, "0"));
  return signo ? -magnitud : magnitud;
}

export function centavosATexto(centavos: bigint): string {
  const negativo = centavos < 0n;
  const abs = negativo ? -centavos : centavos;
  const entero = abs / 100n;
  const dec = (abs % 100n).toString().padStart(2, "0");
  return `${negativo ? "-" : ""}${entero}.${dec}`;
}

export function sumarImportesTexto(a: string, b: string): string {
  return centavosATexto(textoACentavos(a) + textoACentavos(b));
}

export function razonCentavos(valor: bigint, base: bigint, escala = 100000): number {
  if (base <= 0n || valor <= 0n) return 0;
  const factor = BigInt(escala);
  const unidades = (valor * factor) / base;
  return Number(unidades) / escala;
}
