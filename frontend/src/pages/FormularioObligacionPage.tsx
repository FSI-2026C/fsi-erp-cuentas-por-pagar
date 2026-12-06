import { useState } from "react";
import type { ChangeEvent, FormEvent } from "react";
import { Campo } from "../components/Campo";
import { EstadoListado } from "../components/EstadoListado";
import { useCatalogos } from "../hooks/useCatalogos";
import { useMutacionObligaciones, useObligacion } from "../hooks/useObligaciones";
import { useProveedores } from "../hooks/useProveedores";
import type { Moneda, TipoComprobante } from "../types/catalogo";
import type { Obligacion } from "../types/obligacion";
import type { Proveedor } from "../types/proveedor";
import { extraerErroresCampo } from "../utils/errores";
import { nombreDocumentoIdentidad } from "../utils/formato";
import { urlObligacion } from "../utils/rutas";
import { datosFormulario, payloadAlta, payloadEdicion, validarObligacion } from "../utils/validacion";
import type { BorradorObligacion } from "../utils/validacion";

const notaInmutabilidad = "Dato económico inmutable (RE_OblInmut).";

function Formulario({ original, tipos, monedas, proveedores }: {
  original?: Obligacion; tipos: TipoComprobante[]; monedas: Moneda[]; proveedores: Proveedor[];
}) {
  const mutacion = useMutacionObligaciones();
  const [datos, setDatos] = useState(() => datosFormulario(original));
  const [token] = useState(() => original ? "" : crypto.randomUUID());
  const [errores, setErrores] = useState<Partial<Record<string, string>>>({});
  const [errorGeneral, setErrorGeneral] = useState<string>();
  const [pendiente, setPendiente] = useState(false);
  const proveedor = original?.proveedor_detalle ?? proveedores.find((item) => item.prv_cod === datos.proveedor);
  const proveedorIdentidad = proveedor ? `${nombreDocumentoIdentidad(proveedor.prv_doc_tip)} ${proveedor.prv_doc_num}` : undefined;
  const tipoOriginal = original?.tipo_comprobante_detalle;
  const tiposDisponibles = tipoOriginal && !tipos.some((tipo) => tipo.doc_tip_cod === tipoOriginal.doc_tip_cod) ? [tipoOriginal, ...tipos] : tipos;
  const requiereSerie = tiposDisponibles.find((tipo) => tipo.doc_tip_cod === datos.tipo_comprobante)?.doc_req_ser ?? false;
  const hayPagos = Boolean(original && (original.estado_pago === "PARCIAL" || original.estado_pago === "PAGADA"));

  function campo(nombre: keyof BorradorObligacion) {
    return {
      value: datos[nombre],
      onChange: (evento: ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
        setDatos((actuales) => ({ ...actuales, [nombre]: evento.target.value }));
        setErrores((actuales) => ({
          ...actuales, [nombre]: undefined,
          ...(nombre === "referencia_compra_oc" ? { referencias_compra: undefined } : {}),
        }));
      },
    };
  }

  async function guardar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (pendiente) return;
    setErrorGeneral(undefined);
    const validacion = validarObligacion(datos, requiereSerie, original);
    setErrores(validacion);
    if (Object.keys(validacion).length) {
      setErrorGeneral("Revise los campos marcados.");
      return;
    }

    setPendiente(true);
    try {
      let guardada: Obligacion;
      if (original) {
        const cambios = payloadEdicion(datos, original);
        guardada = Object.keys(cambios).length ? await mutacion.actualizar(original.obl_cod, cambios) : original;
      } else {
        guardada = await mutacion.crear(payloadAlta(datos, token));
      }
      window.location.hash = urlObligacion(guardada.obl_cod);
    } catch (error) {
      const resultado = extraerErroresCampo(error);
      setErrores(resultado.campos);
      setErrorGeneral([resultado.mensajeGeneral, resultado.campos.obl_sol_cod].filter(Boolean).join(" "));
      setPendiente(false);
    }
  }

  return (
    <form className="min-w-0 rounded-[10px] border border-slate-200 bg-white p-6 shadow-xs max-md:p-4" onSubmit={guardar} noValidate>
      {errorGeneral && <p className="mb-3.5 rounded-md border border-red-200 bg-red-50 px-3 py-2.5 text-xs text-red-700" role="alert">{errorGeneral}</p>}
      <fieldset disabled={pendiente} className="m-0 min-w-0 border-0 p-0">
        <section aria-labelledby="proveedor-comprobante">
          <div className="mb-4 flex items-center justify-between gap-2.5">
            <h3 id="proveedor-comprobante" className="m-0 text-sm font-bold text-erp-ink">Proveedor y comprobante</h3>
            {original && <span className="inline-flex rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-erp-muted">Campos económicos bloqueados (RE_OblInmut)</span>}
          </div>
          <div className="grid grid-cols-3 items-start gap-4 max-md:grid-cols-2 max-[480px]:grid-cols-1">
            <Campo etiqueta="Proveedor" obligatorio clase="col-span-2 max-[480px]:col-span-1" error={errores.proveedor}
              ayuda={[proveedorIdentidad, original && notaInmutabilidad].filter(Boolean).join(" · ")}>
              <select required disabled={Boolean(original)} {...campo("proveedor")}>
                <option value="">Seleccione un proveedor</option>
                {(original ? [original.proveedor_detalle] : proveedores).map((item) =>
                  <option key={item.prv_cod} value={item.prv_cod}>{item.prv_nom}</option>)}
              </select>
            </Campo>
            <Campo etiqueta="Tipo de comprobante" obligatorio error={errores.tipo_comprobante}>
              <select required disabled={hayPagos} {...campo("tipo_comprobante")}>
                <option value="">Seleccione un tipo</option>
                {tiposDisponibles.map((tipo) => <option key={tipo.doc_tip_cod} value={tipo.doc_tip_cod}>{tipo.doc_tip_des}</option>)}
              </select>
            </Campo>
            <Campo etiqueta="Serie" obligatorio={requiereSerie} opcional={!requiereSerie} error={errores.obl_doc_ser}>
              <input required={requiereSerie} disabled={hayPagos} maxLength={64} {...campo("obl_doc_ser")} />
            </Campo>
            <Campo etiqueta="Número" obligatorio error={errores.obl_doc_num}>
              <input required disabled={hayPagos} maxLength={64} {...campo("obl_doc_num")} />
            </Campo>
          </div>
          <p className="mt-2.5 text-[11px] text-erp-muted">{hayPagos ? "El comprobante tiene pagos vigentes." : "No se permite repetir proveedor, tipo de comprobante, serie y número."}</p>
        </section>

        <section className="mt-5.5 border-t border-slate-200 pt-5" aria-labelledby="fechas-importe">
          <div className="mb-4 flex items-center justify-between gap-2.5">
            <h3 id="fechas-importe" className="m-0 text-sm font-bold text-erp-ink">Fechas e importe</h3>
            {original && <span className="inline-flex rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-erp-muted">Moneda e importe protegidos</span>}
          </div>
          <div className="grid grid-cols-4 items-start gap-4 max-[950px]:grid-cols-2 max-[480px]:grid-cols-1">
            <Campo etiqueta="Fecha de emisión" obligatorio error={errores.obl_fec_emi}>
              <input required type="date" max="9999-12-31" {...campo("obl_fec_emi")} />
            </Campo>
            <Campo etiqueta="Fecha de vencimiento" obligatorio error={errores.obl_fec_ven}>
              <input required type="date" min={datos.obl_fec_emi || undefined} max="9999-12-31" {...campo("obl_fec_ven")} />
            </Campo>
            <Campo etiqueta="Moneda" obligatorio error={errores.moneda} ayuda={original ? notaInmutabilidad : undefined}>
              <select required disabled={Boolean(original)} {...campo("moneda")}>
                <option value="">Seleccione una moneda</option>
                {(original ? [original.moneda_detalle] : monedas.filter((m) => m.mon_cod === "PEN" || m.mon_cod === "USD")).map((m) =>
                  <option key={m.mon_cod} value={m.mon_cod}>{m.mon_cod} · {m.mon_des}</option>)}
              </select>
            </Campo>
            <Campo etiqueta="Importe" obligatorio error={errores.obl_imp} ayuda={original ? notaInmutabilidad : undefined}>
              <input required inputMode="decimal" disabled={Boolean(original)} maxLength={15} {...campo("obl_imp")} />
            </Campo>
          </div>
        </section>

        <section className="mt-5.5 border-t border-slate-200 pt-5" aria-labelledby="concepto-referencia">
          <h3 id="concepto-referencia" className="mb-4 text-sm font-bold text-erp-ink">Concepto y referencia de compra</h3>
          <div className="grid grid-cols-3 items-start gap-4 max-md:grid-cols-2 max-[480px]:grid-cols-1">
            <Campo etiqueta="Concepto" opcional clase="col-span-2 max-[480px]:col-span-1" error={errores.obl_con}>
              <textarea rows={3} maxLength={500} {...campo("obl_con")} />
            </Campo>
            <Campo etiqueta="Referencia de compra" opcional error={errores.referencia_compra_oc ?? errores.referencias_compra}>
              <input maxLength={128} {...campo("referencia_compra_oc")} />
            </Campo>
          </div>
        </section>

        <div className="mt-5.5 flex flex-wrap items-center justify-end gap-2 border-t border-slate-200 pt-4">
          {pendiente ? <button type="button" className="boton" disabled>Cancelar</button> : <a href="#/obligaciones" className="boton">Cancelar</a>}
          <button className="boton boton-primario" type="submit">{pendiente ? "Guardando…" : original ? "Guardar cambios" : "Registrar obligación"}</button>
        </div>
      </fieldset>
    </form>
  );
}

function FormularioConCatalogos({ original }: { original?: Obligacion }) {
  const catalogos = useCatalogos();
  const proveedores = useProveedores("A", !original);
  const error = catalogos.error ?? proveedores.error;
  if (!catalogos.datos || (!original && !proveedores.datos)) {
    return (
      <div className="min-w-0 rounded-[10px] border border-slate-200 bg-white shadow-xs">
        <EstadoListado cargando={!error} error={error} recurso="datos del formulario"
          reintentar={() => { if (catalogos.error) catalogos.recargar(); if (proveedores.error) proveedores.recargar(); }} />
      </div>
    );
  }
  return <Formulario original={original} tipos={catalogos.datos.tipos} monedas={catalogos.datos.monedas} proveedores={proveedores.datos ?? []} />;
}

function FormularioEdicion({ codigo }: { codigo: string }) {
  const consulta = useObligacion(codigo);
  if (!consulta.datos) {
    return (
      <div className="min-w-0 rounded-[10px] border border-slate-200 bg-white shadow-xs">
        <EstadoListado {...consulta} recurso="datos de la obligación" reintentar={consulta.recargar} />
      </div>
    );
  }
  if (consulta.datos.obl_est === "ANULADA") {
    return (
      <div className="min-w-0 rounded-[10px] border border-slate-200 bg-white p-6 shadow-xs">
        <p className="m-0">La obligación está anulada.</p>
        <a className="mt-2 inline-block text-xs font-medium text-erp-accent hover:underline" href={urlObligacion(codigo)}>Ver obligación</a>
      </div>
    );
  }
  return <FormularioConCatalogos original={consulta.datos} />;
}

export function FormularioObligacionPage({ codigo }: { codigo?: string }) {
  return (
    <>
      <a className="mb-3.5 inline-flex items-center gap-1.5 text-xs font-medium text-erp-muted hover:text-erp-accent hover:underline" href="#/obligaciones">
        ← Volver al listado
      </a>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="m-0 text-[17px] font-bold text-erp-ink">{codigo ? "Editar obligación" : "Registrar obligación"}</h2>
          <p className="mt-1 text-xs text-erp-muted">Los campos con <span className="text-red-700">*</span> son obligatorios.</p>
        </div>
      </div>
      {codigo ? <FormularioEdicion codigo={codigo} /> : <FormularioConCatalogos />}
    </>
  );
}
