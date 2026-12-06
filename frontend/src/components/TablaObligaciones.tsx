import type { Obligacion, ObligacionPaginada } from "../types/obligacion";
import { formatearComprobante, formatearFecha, formatearImporte, nombreDocumentoIdentidad } from "../utils/formato";
import { urlObligacion } from "../utils/rutas";
import { EstadoBadge } from "./EstadoBadge";

interface Props {
  datos: ObligacionPaginada;
  pagina: number;
  tamano: number;
  cambiarPagina: (pagina: number) => void;
  solicitarAnulacion: (obligacion: Obligacion) => void;
}

export function TablaObligaciones({ datos, pagina, tamano, cambiarPagina, solicitarAnulacion }: Props) {
  const inicio = (pagina - 1) * tamano + 1;
  const paginas = Math.ceil(datos.count / tamano);
  return (
    <>
      <div className="desplazamiento-tabla" tabIndex={0} role="region" aria-label="Tabla de obligaciones">
        <table className="tabla tabla-obligaciones" aria-label="Obligaciones">
          <thead>
            <tr>
              <th scope="col">Comprobante</th><th scope="col">Proveedor</th><th scope="col">Emisión</th>
              <th scope="col">Vencimiento</th><th scope="col">Moneda</th><th scope="col" className="importe">Importe</th>
              <th scope="col">Estado</th><th scope="col">Acciones</th>
            </tr>
          </thead>
          <tbody>
            {datos.results.map((obligacion) => {
              const o = obligacion;
              const comprobante = formatearComprobante(o.obl_doc_ser, o.obl_doc_num);
              const anulada = o.obl_est === "ANULADA";
              const pagoParcial = !anulada && o.estado_pago === "PARCIAL";
              const pagada = !anulada && o.estado_pago === "PAGADA";
              return (
                <tr key={o.obl_cod}>
                  <td>
                    <a href={urlObligacion(o.obl_cod)} className="dato-principal enlace">{comprobante}</a>
                    <small>{o.tipo_comprobante_detalle.doc_tip_des}</small>
                  </td>
                  <td>
                    <span className="dato-principal">{o.proveedor_detalle.prv_nom}</span>
                    <small className="tabular">{nombreDocumentoIdentidad(o.proveedor_detalle.prv_doc_tip)} {o.proveedor_detalle.prv_doc_num}</small>
                  </td>
                  <td className="tabular">{formatearFecha(o.obl_fec_emi)}</td>
                  <td className="tabular">{formatearFecha(o.obl_fec_ven)}</td>
                  <td>{o.moneda}</td>
                  <td className="importe">
                    {formatearImporte(o.moneda, o.obl_imp)}
                    {pagoParcial && <small className="saldo-sub tabular">Saldo: {formatearImporte(o.moneda, o.saldo)}</small>}
                  </td>
                  <td>
                    <div className="estados-tabla">
                      <EstadoBadge valor={o.obl_est} />
                      {o.condicion_vencimiento === "VENCIDA" && <EstadoBadge valor="VENCIDA" />}
                      {(pagoParcial || pagada) && <EstadoBadge valor={o.estado_pago} />}
                    </div>
                  </td>
                  <td>
                    <div className="acciones-fila" role="group" aria-label={`Acciones de ${comprobante}`}>
                      <a href={urlObligacion(o.obl_cod)} className="boton boton-pequeno">Ver</a>
                      {anulada ? <button type="button" className="boton boton-pequeno" disabled>Editar</button>
                        : <a href={urlObligacion(o.obl_cod, true)} className="boton boton-pequeno">Editar</a>}
                      <button type="button" className="boton boton-pequeno" disabled={anulada} onClick={() => solicitarAnulacion(o)}>Anular</button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="paginacion">
        <p>{inicio}–{inicio + datos.results.length - 1} de {datos.count} obligaciones</p>
        <nav aria-label="Paginación de obligaciones">
          <button className="boton" type="button" disabled={!datos.previous} onClick={() => cambiarPagina(pagina - 1)}>Anterior</button>
          <span>Página {pagina} de {paginas}</span>
          <button className="boton" type="button" disabled={!datos.next} onClick={() => cambiarPagina(pagina + 1)}>Siguiente</button>
        </nav>
      </div>
    </>
  );
}
