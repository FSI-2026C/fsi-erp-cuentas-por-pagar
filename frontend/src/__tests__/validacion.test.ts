import { describe, expect, it } from "vitest";
import { resolverRuta, urlObligacion } from "../utils/rutas";
import { datosFormulario, payloadAlta, payloadEdicion, validarMotivoAnulacion, validarObligacion, validarProveedor } from "../utils/validacion";
import { obligacion } from "./obligacion.fixture";

describe("Reglas de captura", () => {
  it("adapta la serie al tipo, revisa fechas e importa el decimal como texto", () => {
    const datos = { ...datosFormulario(obligacion), obl_doc_ser: " ", obl_imp: "0.00", obl_fec_ven: "2026-10-16" };
    expect(validarObligacion(datos, true)).toHaveProperty("obl_doc_ser");
    expect(validarObligacion(datos, false)).toEqual({
      obl_imp: "Ingrese un importe mayor que cero, con hasta 12 dígitos enteros y 2 decimales.",
      obl_fec_ven: "El vencimiento debe ser igual o posterior a la emisión.",
    });
    const valida = { ...datos, obl_imp: "999999999999,99", obl_fec_ven: obligacion.obl_fec_emi };
    expect(validarObligacion(valida, false)).toEqual({});
    expect(payloadAlta(valida, "token")).toMatchObject({ obl_imp: "999999999999.99", obl_sol_cod: "token" });
  });

  it("envía cambios editables y conserva las otras referencias de compra", () => {
    const datos = { ...datosFormulario(obligacion), proveedor: "OTRO", obl_imp: "1.00", moneda: "USD", referencia_compra_oc: "OC-02" };
    expect(payloadEdicion(datos, obligacion)).toEqual({ referencias_compra: [
      { ref_tip: "OC", ref_ext: "OC-02" }, { ref_tip: "RECEPCION", ref_ext: "REC-01" },
    ] });
    expect(payloadEdicion({ ...datos, referencia_compra_oc: " " }, obligacion)).toEqual({ referencias_compra: [{ ref_tip: "RECEPCION", ref_ext: "REC-01" }] });
    expect(payloadEdicion(datosFormulario(obligacion), obligacion)).toEqual({});
  });

  it("valida motivo recortado y conserva ceros de RUC o DNI", () => {
    expect(validarMotivoAnulacion("  123456789  ")).toBeDefined();
    expect(validarMotivoAnulacion("  1234567890  ")).toBeUndefined();
    expect(validarProveedor({ ...obligacion.proveedor_detalle, prv_doc_num: "00123456789" })).toEqual({});
    expect(validarProveedor({ ...obligacion.proveedor_detalle, prv_doc_num: "12345678" })).toHaveProperty("prv_doc_num");
    expect(validarProveedor({ ...obligacion.proveedor_detalle, prv_doc_tip: "1", prv_doc_num: "00123456" })).toEqual({});
    expect(validarProveedor({ ...obligacion.proveedor_detalle, prv_doc_tip: "1", prv_doc_num: "1234ABCD" })).toHaveProperty("prv_doc_num");
  });
});

describe("Rutas", () => {
  it("resuelve enlaces directos y aísla el diagnóstico al listado", () => {
    expect(resolverRuta("", "")).toEqual({ vista: "listado", diagnostico: null });
    expect(resolverRuta("#/obligaciones", "?estado=vacio")).toEqual({ vista: "listado", diagnostico: "vacio" });
    expect(resolverRuta(urlObligacion("OBL A", true), "?estado=error")).toEqual({ vista: "editar", codigo: "OBL A" });
    expect(resolverRuta("#/obligaciones/%E0", "")).toEqual({ vista: "desconocida" });
  });
});
