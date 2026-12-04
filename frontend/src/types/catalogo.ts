import type { EstadoRegistro } from "./proveedor";

export interface TipoComprobante {
  doc_tip_cod: string;
  doc_tip_des: string;
  doc_req_ser: boolean;
  doc_tip_est_reg: EstadoRegistro;
}

export interface Moneda {
  mon_cod: string;
  mon_des: string;
  mon_est_reg: EstadoRegistro;
}

export interface MedioPago {
  med_cod: string;
  med_des: string;
  med_est_reg: EstadoRegistro;
}

export interface Banco {
  ban_cod: string;
  ban_des: string;
  ban_est_reg: EstadoRegistro;
}
