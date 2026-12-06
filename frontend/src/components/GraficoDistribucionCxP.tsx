import { useState } from "react";
import type { FiltrosObligacion, ResumenObligaciones } from "../types/obligacion";
import { formatearImporte, razonCentavos, textoACentavos } from "../utils/formato";

type Dimension = "estado" | "proveedor";
type Metrica = "cantidad" | "PEN" | "USD";

interface FilaGrafico {
  id: string;
  etiqueta: string;
  magnitud: bigint;
  textoValor: string;
  color: string;
  filtro: FiltrosObligacion;
}

const coloresEstado: Record<string, string> = {
  VENCIDA: "#b42318",
  PROXIMA: "#d97706",
  VIGENTE: "#0d5bd7",
  PAGADA: "#067647",
  ANULADA: "#94a3b8",
};

const coloresProveedor = ["#0d5bd7", "#0f766e", "#1e3a5f", "#d97706", "#475569", "#0284c7"];

function filtroPorEstado(clave: string): FiltrosObligacion {
  if (clave === "VENCIDA") return { estado: "REGISTRADA", vencimiento: "VENCIDA" };
  if (clave === "PROXIMA" || clave === "VIGENTE") return { estado: "REGISTRADA", vencimiento: "VIGENTE" };
  if (clave === "PAGADA") return { estado_pago: "PAGADA" };
  return { estado: "ANULADA" };
}

interface Props {
  resumen: ResumenObligaciones;
  filtrosActuales: FiltrosObligacion;
  aplicarFiltro: (filtros: FiltrosObligacion) => void;
}

export function GraficoDistribucionCxP({ resumen, filtrosActuales, aplicarFiltro }: Props) {
  const [dimension, setDimension] = useState<Dimension>("estado");
  const [metrica, setMetrica] = useState<Metrica>("cantidad");
  const [activa, setActiva] = useState<string | null>(null);

  const filasBase: FilaGrafico[] = dimension === "estado"
    ? resumen.por_estado.map((item) => {
      const montoTexto = metrica === "PEN" ? item.saldo_pen : item.saldo_usd;
      const magnitud = metrica === "cantidad" ? BigInt(item.cantidad) : textoACentavos(montoTexto);
      return {
        id: item.clave,
        etiqueta: item.etiqueta,
        magnitud,
        textoValor: metrica === "cantidad" ? `${item.cantidad}` : formatearImporte(metrica, montoTexto),
        color: coloresEstado[item.clave] ?? "#64748b",
        filtro: filtroPorEstado(item.clave),
      };
    })
    : resumen.por_proveedor.map((item, indice) => {
      const montoTexto = metrica === "PEN" ? item.saldo_pen : item.saldo_usd;
      const magnitud = metrica === "cantidad" ? BigInt(item.cantidad) : textoACentavos(montoTexto);
      return {
        id: item.prv_cod,
        etiqueta: item.prv_nom,
        magnitud,
        textoValor: metrica === "cantidad" ? `${item.cantidad}` : formatearImporte(metrica, montoTexto),
        color: coloresProveedor[indice % coloresProveedor.length],
        filtro: { proveedor: item.prv_cod },
      };
    });

  const filasVisibles = dimension === "estado"
    ? filasBase
    : filasBase.filter((item) => item.magnitud > 0n);
  const filasConValor = filasVisibles.filter((item) => item.magnitud > 0n);
  const totalMagnitud = filasConValor.reduce((acc, item) => acc + item.magnitud, 0n);
  const maxMagnitud = filasVisibles.reduce((max, item) => (item.magnitud > max ? item.magnitud : max), 1n);

  const radio = 52;
  const circunferencia = 2 * Math.PI * radio;
  let acumulado = 0;

  const saldoMoneda = resumen.saldos_por_moneda.find((item) => item.moneda === metrica);
  const textoTotalGeneral = metrica === "cantidad"
    ? `${totalMagnitud}`
    : formatearImporte(metrica, saldoMoneda?.saldo_por_pagar ?? "0.00");
  const itemEnfocado = filasVisibles.find((item) => item.id === activa);

  return (
    <section className="panel panel-analitica" aria-label="Distribución operativa de obligaciones">
      <div className="panel-analitica-cabecera">
        <div>
          <h3>Distribución de obligaciones</h3>
          <p>Haga clic en una categoría para filtrar el listado inferior.</p>
        </div>
        <div className="controles-grafico">
          <div className="segmento" role="group" aria-label="Agrupación del gráfico">
            <button type="button" aria-pressed={dimension === "estado"}
              onClick={() => { setDimension("estado"); setActiva(null); }}>Por estado</button>
            <button type="button" aria-pressed={dimension === "proveedor"}
              onClick={() => { setDimension("proveedor"); setActiva(null); }}>Por proveedor</button>
          </div>
          <div className="segmento" role="group" aria-label="Métrica del gráfico">
            <button type="button" aria-pressed={metrica === "cantidad"} onClick={() => setMetrica("cantidad")}>Cantidad</button>
            <button type="button" aria-pressed={metrica === "PEN"} onClick={() => setMetrica("PEN")}>Saldo PEN</button>
            <button type="button" aria-pressed={metrica === "USD"} onClick={() => setMetrica("USD")}>Saldo USD</button>
          </div>
        </div>
      </div>

      {filasVisibles.length === 0 ? (
        <div className="estado-listado" style={{ minHeight: 150, borderTop: 0 }}>
          No hay obligaciones con saldo pendiente para la vista seleccionada.
        </div>
      ) : (
        <div className="grafico-cuerpo">
          <div className="dona-contenedor">
            <svg className="dona-svg" viewBox="0 0 140 140" role="img" aria-label="Gráfico de distribución">
              <circle cx="70" cy="70" r={radio} fill="none" stroke="#eef2f6" strokeWidth="18" />
              {totalMagnitud > 0n && filasConValor.map((item) => {
                const fraccion = razonCentavos(item.magnitud, totalMagnitud);
                const longitud = fraccion * circunferencia;
                const offset = -acumulado * circunferencia;
                acumulado += fraccion;
                return (
                  <circle
                    key={item.id}
                    cx="70"
                    cy="70"
                    r={radio}
                    className={`dona-segmento${activa === item.id ? " activo" : ""}`}
                    stroke={item.color}
                    strokeDasharray={`${longitud} ${circunferencia}`}
                    strokeDashoffset={offset}
                    onMouseEnter={() => setActiva(item.id)}
                    onMouseLeave={() => setActiva(null)}
                    onClick={() => aplicarFiltro(item.filtro)}
                  />
                );
              })}
            </svg>
            <div className="dona-centro">
              <strong>{itemEnfocado ? itemEnfocado.textoValor : textoTotalGeneral}</strong>
              <span>{itemEnfocado ? itemEnfocado.etiqueta : metrica === "cantidad" ? "Documentos" : `Total ${metrica}`}</span>
            </div>
          </div>

          <div className="barras-lista">
            {filasVisibles.map((item) => {
              const porcentaje = totalMagnitud > 0n
                ? Math.min(100, Number((item.magnitud * 100n + maxMagnitud / 2n) / maxMagnitud))
                : 0;
              const seleccionada = dimension === "proveedor"
                ? filtrosActuales.proveedor === item.id
                : (item.id === "VENCIDA" && filtrosActuales.vencimiento === "VENCIDA")
                  || (item.id === "ANULADA" && filtrosActuales.estado === "ANULADA");
              return (
                <button
                  key={item.id}
                  type="button"
                  className="barra-item"
                  aria-pressed={seleccionada}
                  onMouseEnter={() => setActiva(item.id)}
                  onMouseLeave={() => setActiva(null)}
                  onFocus={() => setActiva(item.id)}
                  onBlur={() => setActiva(null)}
                  onClick={() => aplicarFiltro(item.filtro)}
                >
                  <div className="barra-meta">
                    <span className="barra-etiqueta">
                      <span className="barra-punto" style={{ background: item.color }} aria-hidden="true" />
                      <span title={item.etiqueta}>{item.etiqueta}</span>
                    </span>
                    <span className="barra-cifra">{item.textoValor}</span>
                  </div>
                  <div className="barra-pista" aria-hidden="true">
                    <div className="barra-relleno" style={{ width: `${porcentaje}%`, background: item.color }} />
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
