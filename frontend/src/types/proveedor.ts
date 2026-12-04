export type EstadoRegistro = "A" | "I" | "*";

export interface ProveedorPayload {
  prv_cod?: string;
  prv_doc_tip: string;
  prv_doc_num: string;
  prv_nom: string;
  prv_est_reg: EstadoRegistro;
}

export interface Proveedor extends ProveedorPayload {
  prv_cod: string;
}
