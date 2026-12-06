import type { Moneda, TipoComprobante } from "./catalogo";
import type { Proveedor } from "./proveedor";

export type EstadoObligacion = "REGISTRADA" | "ANULADA";
export type CondicionVencimiento = "VIGENTE" | "VENCIDA" | "NO_APLICA";
export type EstadoPago = "PENDIENTE" | "PARCIAL" | "PAGADA" | "NO_APLICA";

export interface RefCompra {
  ref_tip: "OC" | "OC_LINEA" | "RECEPCION" | "RECEPCION_LINEA" | "CONFORMIDAD";
  ref_ext: string;
}

interface DatosDocumento {
  tipo_comprobante: string;
  obl_doc_num: string;
  obl_fec_emi: string;
  obl_fec_ven: string;
}

interface DatosEconomicos {
  proveedor: string;
  moneda: string;
  obl_imp: string;
}

interface DatosOpcionales {
  obl_doc_ser: string;
  obl_con: string;
  referencias_compra: RefCompra[];
  referencia_compra_oc: string;
}

export interface Obligacion extends DatosDocumento, DatosEconomicos, DatosOpcionales {
  obl_cod: string;
  obl_sol_cod: string;
  proveedor_detalle: Proveedor;
  tipo_comprobante_detalle: Omit<TipoComprobante, "doc_tip_est_reg">;
  moneda_detalle: Omit<Moneda, "mon_est_reg">;
  obl_est: EstadoObligacion;
  condicion_vencimiento: CondicionVencimiento;
  estado_pago: EstadoPago;
  total_pagado: string;
  saldo: string;
  obl_anu_mot: string;
  obl_anu_ins: string | null;
  obl_anu_act: string;
  obl_reg_ins: string;
  obl_reg_act: string;
}

export interface ObligacionPaginada {
  count: number;
  next: string | null;
  previous: string | null;
  results: Obligacion[];
}

export interface ObligacionNuevaPayload extends DatosDocumento, DatosEconomicos, Partial<DatosOpcionales> {
  obl_sol_cod: string;
  obl_cod?: string;
  obl_reg_act?: string;
}

export interface ObligacionEdicionPayload extends Partial<DatosDocumento & DatosEconomicos & DatosOpcionales> {}

export interface AnularObligacionPayload {
  motivo: string;
  actor?: string;
}

export interface FiltrosObligacion {
  q?: string;
  estado?: EstadoObligacion;
  vencimiento?: CondicionVencimiento;
  estado_pago?: EstadoPago;
  proveedor?: string;
  moneda?: string;
  tipo_comprobante?: string;
  fecha_emision_desde?: string;
  fecha_emision_hasta?: string;
  fecha_vencimiento_desde?: string;
  fecha_vencimiento_hasta?: string;
  orden?: "-obl_reg_ins" | "obl_fec_emi" | "-obl_fec_emi" | "obl_fec_ven" | "-obl_fec_ven" | "obl_imp" | "-obl_imp";
  page?: number;
  page_size?: number;
}

export interface ConteosResumen {
  total_registradas: number;
  pendientes_pago: number;
  vencidas: number;
  por_vencer_7d: number;
  pagadas: number;
  anuladas: number;
}

export interface SaldoMonedaResumen {
  moneda: string;
  mon_des: string;
  total_registrado: string;
  saldo_por_pagar: string;
  saldo_vencido: string;
  cantidad_pendientes: number;
}

export interface ItemDistribucionEstado {
  clave: "VENCIDA" | "PROXIMA" | "VIGENTE" | "PAGADA" | "ANULADA";
  etiqueta: string;
  cantidad: number;
  saldo_pen: string;
  saldo_usd: string;
}

export interface ItemDistribucionProveedor {
  prv_cod: string;
  prv_nom: string;
  cantidad: number;
  saldo_pen: string;
  saldo_usd: string;
}

export interface AlertaVencimiento {
  obl_cod: string;
  comprobante: string;
  prv_nom: string;
  obl_fec_ven: string;
  moneda: string;
  saldo: string;
  condicion_vencimiento: "VIGENTE" | "VENCIDA";
  dias_restantes: number;
}

export interface ResumenObligaciones {
  fecha_corte: string;
  conteos: ConteosResumen;
  saldos_por_moneda: SaldoMonedaResumen[];
  por_estado: ItemDistribucionEstado[];
  por_proveedor: ItemDistribucionProveedor[];
  alertas_vencimiento: AlertaVencimiento[];
}
