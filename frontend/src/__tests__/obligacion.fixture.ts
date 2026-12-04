import type { Obligacion } from "../types/obligacion";

export const obligacion: Obligacion = {
  obl_cod: "OBL-2026-0001", obl_sol_cod: "c88be61c-0a50-4edb-8f74-6ec154cd79ca",
  proveedor: "PRV-0001",
  proveedor_detalle: { prv_cod: "PRV-0001", prv_nom: "Distribuidora del Sur S.A.C.", prv_doc_tip: "6", prv_doc_num: "20900123451", prv_est_reg: "A" },
  tipo_comprobante: "01", tipo_comprobante_detalle: { doc_tip_cod: "01", doc_tip_des: "Factura", doc_req_ser: true },
  obl_doc_ser: "F001", obl_doc_num: "00001248", obl_fec_emi: "2026-10-17", obl_fec_ven: "2026-11-16",
  moneda: "PEN", moneda_detalle: { mon_cod: "PEN", mon_des: "Soles" },
  obl_imp: "12450.00", obl_con: "Materiales de oficina", obl_est: "REGISTRADA", condicion_vencimiento: "VENCIDA",
  estado_pago: "PENDIENTE", saldo: "12450.00", total_pagado: "0.00",
  referencia_compra_oc: "OC-2026-0142", referencias_compra: [
    { ref_tip: "OC", ref_ext: "OC-2026-0142" }, { ref_tip: "RECEPCION", ref_ext: "REC-01" },
  ],
  obl_anu_ins: null, obl_anu_act: "", obl_anu_mot: "", obl_reg_ins: "2026-10-19T16:12:00Z", obl_reg_act: "operador.cxp",
};
