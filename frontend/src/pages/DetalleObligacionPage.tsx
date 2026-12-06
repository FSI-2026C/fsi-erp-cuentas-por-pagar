import { useState } from "react";
import { Dato } from "../components/Campo";
import { EstadoBadge } from "../components/EstadoBadge";
import { EstadoListado } from "../components/EstadoListado";
import { ModalAnularObligacion } from "../components/ModalAnularObligacion";
import { useObligacion } from "../hooks/useObligaciones";
import type { RefCompra } from "../types/obligacion";
import { formatearComprobante, formatearFecha, formatearFechaHora, formatearImporte, nombreDocumentoIdentidad } from "../utils/formato";
import { urlObligacion } from "../utils/rutas";

const tiposReferencia: Record<RefCompra["ref_tip"], string> = {
  OC: "Orden de compra", OC_LINEA: "Línea de orden de compra", RECEPCION: "Recepción",
  RECEPCION_LINEA: "Línea de recepción", CONFORMIDAD: "Conformidad",
};

export function DetalleObligacionPage({ codigo }: { codigo: string }) {
  const { datos: o, cargando, error, recargar, anular } = useObligacion(codigo);
  const [confirmarAnulacion, setConfirmarAnulacion] = useState(false);
  const anulada = o?.obl_est === "ANULADA";

  return (
    <>
      <a className="mb-3.5 inline-flex items-center gap-1.5 text-xs font-medium text-erp-muted hover:text-erp-accent hover:underline" href="#/obligaciones">
        ← Volver al listado
      </a>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="m-0 text-[17px] font-bold text-erp-ink">Detalle de obligación</h2>
          {o && <p className="mt-1 text-xs text-erp-muted tabular-nums">{formatearComprobante(o.obl_doc_ser, o.obl_doc_num)} · {o.obl_cod}</p>}
        </div>
        {o && (
          <div className="flex flex-wrap items-center gap-2">
            {anulada ? <button type="button" className="boton" disabled>Editar</button>
              : <a className="boton" href={urlObligacion(codigo, true)}>Editar</a>}
            <button type="button" className="boton" disabled={anulada} onClick={() => setConfirmarAnulacion(true)}>Anular obligación</button>
          </div>
        )}
      </div>

      {!o ? (
        <div className="min-w-0 rounded-[10px] border border-slate-200 bg-white shadow-xs">
          <EstadoListado cargando={cargando} error={error} reintentar={recargar} recurso="datos de la obligación" />
        </div>
      ) : (
        <>
          <div className="mb-5 grid grid-cols-4 gap-3 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3.5 max-[950px]:grid-cols-2 max-[480px]:grid-cols-1" aria-label="Resumen económico de la obligación">
            <div className="grid gap-1">
              <span className="text-[11px] text-erp-muted">Importe registrado</span>
              <strong className="text-[15px] text-erp-ink tabular-nums">{formatearImporte(o.moneda, o.obl_imp)}</strong>
            </div>
            <div className="grid gap-1">
              <span className="text-[11px] text-erp-muted">Saldo por pagar</span>
              <strong className="text-[15px] text-erp-ink tabular-nums">{formatearImporte(o.moneda, o.saldo)}</strong>
            </div>
            <div className="grid gap-1">
              <span className="text-[11px] text-erp-muted">Vencimiento</span>
              <strong className="text-[15px] text-erp-ink tabular-nums">{formatearFecha(o.obl_fec_ven)}</strong>
            </div>
            <div className="grid gap-1">
              <span className="text-[11px] text-erp-muted">Estado operativo</span>
              <div className="flex flex-wrap items-center gap-1">
                <EstadoBadge valor={o.obl_est} />
                <EstadoBadge valor={o.estado_pago} />
              </div>
            </div>
          </div>

          <article className="min-w-0 rounded-[10px] border border-slate-200 bg-white p-6 shadow-xs max-md:p-4">
            <section aria-labelledby="datos-obligacion">
              <div className="mb-4 flex items-center justify-between gap-2.5">
                <h3 id="datos-obligacion" className="m-0 text-sm font-bold text-erp-ink">Datos de la obligación</h3>
                <div className="inline-flex items-center gap-1.5 text-[11px] text-erp-muted">
                  <span>Estado</span>
                  <EstadoBadge valor={o.obl_est} />
                </div>
              </div>
              <dl className="m-0 grid grid-cols-3 items-start gap-x-4 gap-y-4.5 max-md:grid-cols-2">
                <Dato etiqueta="Proveedor">
                  {o.proveedor_detalle.prv_nom}
                  <small className="mt-0.5 block text-[10px] text-erp-muted tabular-nums">
                    {nombreDocumentoIdentidad(o.proveedor_detalle.prv_doc_tip)} {o.proveedor_detalle.prv_doc_num}
                  </small>
                </Dato>
                <Dato etiqueta="Tipo de comprobante">{o.tipo_comprobante_detalle.doc_tip_des}</Dato>
                <Dato etiqueta="Serie">{o.obl_doc_ser || "—"}</Dato>
                <Dato etiqueta="Número">{o.obl_doc_num}</Dato>
                <Dato etiqueta="Fecha de emisión">{formatearFecha(o.obl_fec_emi)}</Dato>
                <Dato etiqueta="Fecha de vencimiento">{formatearFecha(o.obl_fec_ven)}</Dato>
                <Dato etiqueta="Moneda">{o.moneda} · {o.moneda_detalle.mon_des}</Dato>
                <Dato etiqueta="Importe">{formatearImporte(o.moneda, o.obl_imp)}</Dato>
                <Dato etiqueta="Referencia de compra">
                  {o.referencias_compra.length === 0 ? "—" : (
                    <ul className="m-0 space-y-1 pl-4">
                      {o.referencias_compra.map((referencia) => (
                        <li key={`${referencia.ref_tip}:${referencia.ref_ext}`}>
                          {referencia.ref_tip === "OC" ? referencia.ref_ext : `${tiposReferencia[referencia.ref_tip]} · ${referencia.ref_ext}`}
                        </li>
                      ))}
                    </ul>
                  )}
                </Dato>
                <Dato etiqueta="Condición de vencimiento"><EstadoBadge valor={o.condicion_vencimiento} /></Dato>
                <Dato etiqueta="Estado de pago"><EstadoBadge valor={o.estado_pago} /></Dato>
                <Dato etiqueta="Saldo pendiente">{formatearImporte(o.moneda, o.saldo)}</Dato>
                <Dato etiqueta="Concepto" ancho>{o.obl_con || "—"}</Dato>
              </dl>
            </section>

            <section className="mt-5.5 border-t border-slate-200 pt-5" aria-labelledby="datos-registro">
              <h3 id="datos-registro" className="mb-4 text-sm font-bold text-erp-ink">Datos de registro</h3>
              <dl className="m-0 grid grid-cols-3 items-start gap-x-4 gap-y-4.5 max-md:grid-cols-2">
                <Dato etiqueta="Registrado por">{o.obl_reg_act}</Dato>
                <Dato etiqueta="Fecha de registro">{formatearFechaHora(o.obl_reg_ins)}</Dato>
                <Dato etiqueta="Token de alta">{o.obl_sol_cod}</Dato>
              </dl>
            </section>

            {anulada && (
              <section className="mt-5.5 border-t border-slate-200 pt-5" aria-labelledby="datos-anulacion">
                <h3 id="datos-anulacion" className="mb-4 text-sm font-bold text-erp-ink">Datos de anulación</h3>
                <dl className="m-0 grid grid-cols-3 items-start gap-x-4 gap-y-4.5 max-md:grid-cols-2">
                  <Dato etiqueta="Anulado por">{o.obl_anu_act}</Dato>
                  <Dato etiqueta="Fecha de anulación">{formatearFechaHora(o.obl_anu_ins)}</Dato>
                  <Dato etiqueta="Motivo de anulación" ancho>{o.obl_anu_mot}</Dato>
                </dl>
              </section>
            )}
          </article>

          <div className="mt-4 grid gap-1.5 text-[11px] text-erp-muted">
            <p className="m-0">Las obligaciones anuladas permanecen disponibles para consulta y no admiten edición ni una nueva anulación.</p>
          </div>

          {confirmarAnulacion && (
            <ModalAnularObligacion
              obligacion={o}
              cerrar={() => setConfirmarAnulacion(false)}
              confirmar={async (payload) => {
                await anular(payload);
                window.location.hash = "#/obligaciones";
              }}
            />
          )}
        </>
      )}
    </>
  );
}
