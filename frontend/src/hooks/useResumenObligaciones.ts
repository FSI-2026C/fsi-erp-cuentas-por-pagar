import { useCallback } from "react";
import { obligacionesApi } from "../api/obligaciones";
import type { Obligacion, ResumenObligaciones } from "../types/obligacion";
import { formatearComprobante } from "../utils/formato";
import { useConsulta } from "./useConsulta";

function esResumenValido(valor: unknown): valor is ResumenObligaciones {
  if (!valor || typeof valor !== "object") return false;
  const obj = valor as Partial<ResumenObligaciones>;
  return Boolean(obj.conteos && Array.isArray(obj.saldos_por_moneda) && Array.isArray(obj.por_estado));
}

function sumarDecimalTexto(a: string, b: string): string {
  const n = (v: string) => {
    const [ent = "0", dec = ""] = v.split(".");
    const limpio = dec.padEnd(2, "0").slice(0, 2);
    return Number(ent) * 100 + Number(limpio);
  };
  const total = n(a) + n(b);
  const abs = Math.abs(total);
  return `${total < 0 ? "-" : ""}${Math.floor(abs / 100)}.${String(abs % 100).padStart(2, "0")}`;
}

function construirRespaldoDesdeLista(items: Obligacion[]): ResumenObligaciones {
  const hoy = new Date().toISOString().slice(0, 10);
  const saldos = {
    PEN: { moneda: "PEN", mon_des: "Sol", total_registrado: "0.00", saldo_por_pagar: "0.00", saldo_vencido: "0.00", cantidad_pendientes: 0 },
    USD: { moneda: "USD", mon_des: "Dólar estadounidense", total_registrado: "0.00", saldo_por_pagar: "0.00", saldo_vencido: "0.00", cantidad_pendientes: 0 },
  };
  let totalRegistradas = 0;
  let pendientesPago = 0;
  let vencidas = 0;
  let pagadas = 0;
  let anuladas = 0;

  for (const o of items) {
    if (o.obl_est === "ANULADA") {
      anuladas += 1;
      continue;
    }
    totalRegistradas += 1;
    if (o.condicion_vencimiento === "VENCIDA") vencidas += 1;
    if (o.estado_pago === "PAGADA") {
      pagadas += 1;
      continue;
    }
    pendientesPago += 1;
    const moneda = o.moneda === "USD" ? saldos.USD : saldos.PEN;
    moneda.total_registrado = sumarDecimalTexto(moneda.total_registrado, o.obl_imp);
    moneda.saldo_por_pagar = sumarDecimalTexto(moneda.saldo_por_pagar, o.saldo);
    moneda.cantidad_pendientes += 1;
    if (o.condicion_vencimiento === "VENCIDA") {
      moneda.saldo_vencido = sumarDecimalTexto(moneda.saldo_vencido, o.saldo);
    }
  }

  return {
    fecha_corte: hoy,
    conteos: {
      total_registradas: totalRegistradas,
      pendientes_pago: pendientesPago,
      vencidas,
      por_vencer_7d: 0,
      pagadas,
      anuladas,
    },
    saldos_por_moneda: [saldos.PEN, saldos.USD],
    por_estado: [
      { clave: "VENCIDA", etiqueta: "Vencidas", cantidad: vencidas, saldo_pen: saldos.PEN.saldo_vencido, saldo_usd: saldos.USD.saldo_vencido },
      { clave: "PROXIMA", etiqueta: "Próximas (<= 7d)", cantidad: 0, saldo_pen: "0.00", saldo_usd: "0.00" },
      { clave: "VIGENTE", etiqueta: "Vigentes al día", cantidad: Math.max(0, pendientesPago - vencidas), saldo_pen: "0.00", saldo_usd: "0.00" },
      { clave: "PAGADA", etiqueta: "Pagadas", cantidad: pagadas, saldo_pen: "0.00", saldo_usd: "0.00" },
      { clave: "ANULADA", etiqueta: "Anuladas", cantidad: anuladas, saldo_pen: "0.00", saldo_usd: "0.00" },
    ],
    por_proveedor: [],
    alertas_vencimiento: items
      .filter((o) => o.obl_est === "REGISTRADA" && o.estado_pago !== "PAGADA")
      .slice(0, 5)
      .map((o) => ({
        obl_cod: o.obl_cod,
        comprobante: formatearComprobante(o.obl_doc_ser, o.obl_doc_num),
        prv_nom: o.proveedor_detalle.prv_nom,
        obl_fec_ven: o.obl_fec_ven,
        moneda: o.moneda,
        saldo: o.saldo,
        condicion_vencimiento: o.condicion_vencimiento === "VENCIDA" ? "VENCIDA" : "VIGENTE",
        dias_restantes: 0,
      })),
  };
}

export function useResumenObligaciones(habilitada = true) {
  const cargar = useCallback((signal: AbortSignal) => obligacionesApi.resumen(signal), []);
  const consulta = useConsulta<unknown>(cargar, habilitada);

  let datos: ResumenObligaciones | undefined;
  if (esResumenValido(consulta.datos)) {
    datos = consulta.datos;
  } else if (consulta.datos && typeof consulta.datos === "object" && "results" in consulta.datos) {
    const posible = consulta.datos as { results?: Obligacion[] };
    if (Array.isArray(posible.results)) {
      datos = construirRespaldoDesdeLista(posible.results);
    }
  }

  return {
    datos,
    cargando: consulta.cargando,
    error: consulta.error,
    recargar: consulta.recargar,
  };
}
