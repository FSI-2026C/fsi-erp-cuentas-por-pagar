import { useState } from "react";
import { obligacionesApi } from "../api/obligaciones";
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
  const { datos: o, cargando, error, recargar } = useObligacion(codigo);
  const [confirmarAnulacion, setConfirmarAnulacion] = useState(false);
  const anulada = o?.obl_est === "ANULADA";

  return (
    <>
      <a className="volver" href="#/obligaciones">← Volver al listado</a>
      <div className="cabecera-pagina">
        <div>
          <h2>Detalle de obligación</h2>
          {o && <p>{formatearComprobante(o.obl_doc_ser, o.obl_doc_num)} · {o.obl_cod}</p>}
        </div>
        {o && <div className="acciones-detalle">
          {anulada ? <button type="button" className="boton" disabled>Editar</button>
            : <a className="boton" href={urlObligacion(codigo, true)}>Editar</a>}
          <button type="button" className="boton" disabled={anulada} onClick={() => setConfirmarAnulacion(true)}>Anular obligación</button>
        </div>}
      </div>
      {!o ? <div className="panel"><EstadoListado cargando={cargando} error={error} reintentar={recargar} recurso="datos de la obligación" /></div> : (
        <>
          <div className="franja-resumen" aria-label="Resumen económico de la obligación">
            <div className="franja-celda">
              <span className="etiqueta">Importe registrado</span>
              <strong>{formatearImporte(o.moneda, o.obl_imp)}</strong>
            </div>
            <div className="franja-celda">
              <span className="etiqueta">Saldo por pagar</span>
              <strong>{formatearImporte(o.moneda, o.saldo)}</strong>
            </div>
            <div className="franja-celda">
              <span className="etiqueta">Vencimiento</span>
              <strong>{formatearFecha(o.obl_fec_ven)}</strong>
            </div>
            <div className="franja-celda">
              <span className="etiqueta">Estado operativo</span>
              <div className="estados-tabla">
                <EstadoBadge valor={o.obl_est} />
                <EstadoBadge valor={o.estado_pago} />
              </div>
            </div>
          </div>
          <article className="panel panel-interno">
            <section className="seccion-panel" aria-labelledby="datos-obligacion">
              <div className="encabezado-seccion">
                <h3 id="datos-obligacion">Datos de la obligación</h3>
                <div className="estado-detalle"><span>Estado</span><EstadoBadge valor={o.obl_est} /></div>
              </div>
              <dl className="cuadricula detalle-tres">
                <Dato etiqueta="Proveedor">
                  {o.proveedor_detalle.prv_nom}<small>{nombreDocumentoIdentidad(o.proveedor_detalle.prv_doc_tip)} {o.proveedor_detalle.prv_doc_num}</small>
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
                    <ul>{o.referencias_compra.map((referencia) => <li key={`${referencia.ref_tip}:${referencia.ref_ext}`}>
                      {referencia.ref_tip === "OC" ? referencia.ref_ext : `${tiposReferencia[referencia.ref_tip]} · ${referencia.ref_ext}`}
                    </li>)}</ul>
                  )}
                </Dato>
                <Dato etiqueta="Condición de vencimiento"><EstadoBadge valor={o.condicion_vencimiento} /></Dato>
                <Dato etiqueta="Estado de pago"><EstadoBadge valor={o.estado_pago} /></Dato>
                <Dato etiqueta="Saldo pendiente">{formatearImporte(o.moneda, o.saldo)}</Dato>
                <Dato etiqueta="Concepto" ancho>{o.obl_con || "—"}</Dato>
              </dl>
            </section>
            <section className="seccion-panel" aria-labelledby="datos-registro">
              <h3 id="datos-registro">Datos de registro</h3>
              <dl className="cuadricula detalle-tres">
                <Dato etiqueta="Registrado por">{o.obl_reg_act}</Dato>
                <Dato etiqueta="Fecha de registro">{formatearFechaHora(o.obl_reg_ins)}</Dato>
                <Dato etiqueta="Token de alta">{o.obl_sol_cod}</Dato>
              </dl>
            </section>
            {anulada && <section className="seccion-panel" aria-labelledby="datos-anulacion">
              <h3 id="datos-anulacion">Datos de anulación</h3>
              <dl className="cuadricula detalle-tres">
                <Dato etiqueta="Anulado por">{o.obl_anu_act}</Dato>
                <Dato etiqueta="Fecha de anulación">{formatearFechaHora(o.obl_anu_ins)}</Dato>
                <Dato etiqueta="Motivo de anulación" ancho>{o.obl_anu_mot}</Dato>
              </dl>
            </section>}
          </article>
          <div className="notas-listado"><p>Las obligaciones anuladas permanecen disponibles para consulta y no admiten edición ni una nueva anulación.</p></div>
          {confirmarAnulacion && <ModalAnularObligacion obligacion={o} cerrar={() => setConfirmarAnulacion(false)} confirmar={async (payload) => {
            await obligacionesApi.anular(codigo, payload);
            window.location.hash = "#/obligaciones";
          }} />}
        </>
      )}
    </>
  );
}
