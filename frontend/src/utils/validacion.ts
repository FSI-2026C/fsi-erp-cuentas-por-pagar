import type { Obligacion, ObligacionEdicionPayload, ObligacionNuevaPayload, RefCompra } from "../types/obligacion";
import type { ProveedorPayload } from "../types/proveedor";
import { fechaIsoValida } from "./formato";

export type BorradorObligacion = Pick<Obligacion,
  "proveedor" | "tipo_comprobante" | "obl_doc_ser" | "obl_doc_num" | "obl_fec_emi" | "obl_fec_ven" |
  "moneda" | "obl_imp" | "obl_con" | "referencia_compra_oc"
>;

export function datosFormulario(o?: Obligacion): BorradorObligacion {
  return {
    proveedor: o?.proveedor ?? "", tipo_comprobante: o?.tipo_comprobante ?? "",
    obl_doc_ser: o?.obl_doc_ser ?? "", obl_doc_num: o?.obl_doc_num ?? "",
    obl_fec_emi: o?.obl_fec_emi ?? "", obl_fec_ven: o?.obl_fec_ven ?? "",
    moneda: o?.moneda ?? "", obl_imp: o?.obl_imp ?? "", obl_con: o?.obl_con ?? "",
    referencia_compra_oc: o?.referencia_compra_oc ?? "",
  };
}

function normalizarBorrador(datos: BorradorObligacion): BorradorObligacion {
  return {
    ...datos,
    obl_doc_ser: datos.obl_doc_ser.trim().toUpperCase().replace(/\s+/g, " "),
    obl_doc_num: datos.obl_doc_num.trim(),
    obl_imp: datos.obl_imp.trim().replace(",", "."),
    obl_con: datos.obl_con.trim(),
    referencia_compra_oc: datos.referencia_compra_oc.trim(),
  };
}

const camposDocumento = ["tipo_comprobante", "obl_doc_ser", "obl_doc_num"] as const;

export function validarObligacion(datos: BorradorObligacion, requiereSerie: boolean, original?: Obligacion) {
  const limpio = normalizarBorrador(datos);
  const errores: Partial<Record<keyof BorradorObligacion, string>> = {};

  if (!original) {
    if (!limpio.proveedor) errores.proveedor = "Seleccione un proveedor activo.";
    if (!limpio.moneda) errores.moneda = "Seleccione una moneda.";
    if (!/^\d{1,12}(?:\.\d{1,2})?$/.test(limpio.obl_imp) || !/[1-9]/.test(limpio.obl_imp)) {
      errores.obl_imp = "Ingrese un importe mayor que cero, con hasta 12 dígitos enteros y 2 decimales.";
    }
  }

  const anterior = original && normalizarBorrador(datosFormulario(original));
  if (!anterior || camposDocumento.some((campo) => limpio[campo] !== anterior[campo])) {
    if (!limpio.tipo_comprobante) errores.tipo_comprobante = "Seleccione un tipo de comprobante.";
    if (requiereSerie && !limpio.obl_doc_ser) errores.obl_doc_ser = "El tipo de comprobante requiere serie.";
    if (limpio.obl_doc_ser.length > 64) errores.obl_doc_ser = "La serie admite hasta 64 caracteres.";
    if (!limpio.obl_doc_num) errores.obl_doc_num = "Ingrese el número del comprobante.";
  }

  if (!fechaIsoValida(limpio.obl_fec_emi)) errores.obl_fec_emi = "Ingrese una fecha de emisión válida.";
  if (!fechaIsoValida(limpio.obl_fec_ven)) errores.obl_fec_ven = "Ingrese una fecha de vencimiento válida.";
  else if (!errores.obl_fec_emi && limpio.obl_fec_ven < limpio.obl_fec_emi) {
    errores.obl_fec_ven = "El vencimiento debe ser igual o posterior a la emisión.";
  }
  return errores;
}

export function payloadAlta(datos: BorradorObligacion, token: string): ObligacionNuevaPayload {
  return { ...normalizarBorrador(datos), obl_sol_cod: token };
}

export function payloadEdicion(datos: BorradorObligacion, original: Obligacion): ObligacionEdicionPayload {
  const actual = normalizarBorrador(datos);
  const anterior = normalizarBorrador(datosFormulario(original));
  const cambios: ObligacionEdicionPayload = {};
  for (const campo of [...camposDocumento, "obl_fec_emi", "obl_fec_ven", "obl_con"] as const) {
    if (actual[campo] !== anterior[campo]) cambios[campo] = actual[campo];
  }
  if (actual.referencia_compra_oc !== anterior.referencia_compra_oc) {
    const referencias = [...original.referencias_compra];
    const primeraOc = referencias.findIndex((ref) => ref.ref_tip === "OC");
    const reemplazo: RefCompra[] = actual.referencia_compra_oc ? [{ ref_tip: "OC", ref_ext: actual.referencia_compra_oc }] : [];
    referencias.splice(primeraOc < 0 ? referencias.length : primeraOc, primeraOc < 0 ? 0 : 1, ...reemplazo);
    cambios.referencias_compra = referencias;
  }
  return cambios;
}

export function validarMotivoAnulacion(motivo: string): string | undefined {
  const longitud = [...motivo.trim()].length;
  if (longitud < 10) return "El motivo debe tener al menos 10 caracteres.";
  if (longitud > 500) return "El motivo admite hasta 500 caracteres.";
}

export function validarProveedor(datos: ProveedorPayload) {
  const errores: Partial<Record<keyof ProveedorPayload, string>> = {};
  const documento = datos.prv_doc_num.trim();
  if (!datos.prv_doc_tip.trim()) errores.prv_doc_tip = "Seleccione un tipo de documento.";
  if (!documento) errores.prv_doc_num = "Ingrese el número de documento.";
  else if (datos.prv_doc_tip === "6" && !/^\d{11}$/.test(documento)) errores.prv_doc_num = "El RUC debe tener exactamente 11 dígitos.";
  else if (datos.prv_doc_tip === "1" && !/^\d{8}$/.test(documento)) errores.prv_doc_num = "El DNI debe tener exactamente 8 dígitos.";
  if (!datos.prv_nom.trim()) errores.prv_nom = "Ingrese la razón social o el nombre.";
  return errores;
}
