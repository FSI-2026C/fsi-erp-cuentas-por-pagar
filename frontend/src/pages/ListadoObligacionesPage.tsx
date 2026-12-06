import { useState } from "react";
import { EstadoListado } from "../components/EstadoListado";
import { FiltrosObligaciones } from "../components/FiltrosObligaciones";
import { GraficoDistribucionCxP } from "../components/GraficoDistribucionCxP";
import { ModalAnularObligacion } from "../components/ModalAnularObligacion";
import { PanelAlertasVencimiento } from "../components/PanelAlertasVencimiento";
import { ResumenOperativoCxP } from "../components/ResumenOperativoCxP";
import { TablaObligaciones } from "../components/TablaObligaciones";
import { useCatalogos } from "../hooks/useCatalogos";
import { TAMANO_PAGINA, useObligaciones } from "../hooks/useObligaciones";
import { useResumenObligaciones } from "../hooks/useResumenObligaciones";
import type { Obligacion } from "../types/obligacion";

export function ListadoObligacionesPage({ diagnostico }: { diagnostico: string | null }) {
  const listado = useObligaciones(diagnostico);
  const catalogos = useCatalogos(!listado.diagnosticoActivo);
  const resumen = useResumenObligaciones(!listado.diagnosticoActivo);
  const [seleccionada, setSeleccionada] = useState<Obligacion | null>(null);
  const [mostrarAnalitica, setMostrarAnalitica] = useState(true);
  const { q, page, page_size, ...filtros } = listado.filtros;
  const filtrado = Boolean(q?.trim() || Object.values(filtros).some(Boolean));

  return (
    <>
      <div className="cabecera-pagina">
        <div>
          <h2>Listado de obligaciones</h2>
          <p>Supervise saldos pendientes, vencimientos próximos y comprobantes registrados.</p>
        </div>
        <div className="acciones-cabecera">
          <button type="button" className="boton" aria-expanded={mostrarAnalitica}
            onClick={() => setMostrarAnalitica((visible) => !visible)}>
            {mostrarAnalitica ? "Ocultar análisis" : "Mostrar análisis"}
          </button>
          <a className="boton boton-primario" href="#/obligaciones/registrar">Registrar obligación</a>
        </div>
      </div>

      {!listado.diagnosticoActivo && (
        <ResumenOperativoCxP
          resumen={resumen.datos}
          cargando={resumen.cargando}
          error={resumen.error}
          reintentar={resumen.recargar}
          filtrosActuales={listado.filtros}
          aplicarFiltro={listado.aplicarFiltrosExactos}
        />
      )}

      {!listado.diagnosticoActivo && mostrarAnalitica && resumen.datos && (
        <div className="analitica-grid">
          <GraficoDistribucionCxP
            resumen={resumen.datos}
            filtrosActuales={listado.filtros}
            aplicarFiltro={listado.aplicarFiltrosExactos}
          />
          <PanelAlertasVencimiento
            alertas={resumen.datos.alertas_vencimiento}
            totalVencidas={resumen.datos.conteos.vencidas}
            aplicarFiltro={listado.aplicarFiltrosExactos}
          />
        </div>
      )}

      <section className="panel" aria-label="Consulta de obligaciones">
        <FiltrosObligaciones
          filtros={listado.filtros}
          tipos={catalogos.datos?.tipos ?? []}
          monedas={catalogos.datos?.monedas ?? []}
          catalogosCargando={catalogos.cargando || listado.diagnosticoActivo}
          errorCatalogos={catalogos.error}
          reintentarCatalogos={catalogos.recargar}
          cambiar={listado.cambiarFiltros}
          limpiar={listado.limpiarFiltros}
        />
        {listado.datos?.results.length ? (
          <TablaObligaciones
            datos={listado.datos}
            pagina={page ?? 1}
            tamano={page_size ?? TAMANO_PAGINA}
            cambiarPagina={listado.cambiarPagina}
            solicitarAnulacion={setSeleccionada}
          />
        ) : (
          <EstadoListado
            cargando={listado.cargando}
            error={listado.error}
            reintentar={() => {
              listado.recargar();
              resumen.recargar();
            }}
            filtrado={filtrado}
          />
        )}
      </section>

      <div className="notas-listado">
        <p>La anulación cambia el estado del registro y conserva la información para consulta.</p>
        <p>Las obligaciones anuladas permanecen disponibles para consulta y no admiten edición ni una nueva anulación.</p>
      </div>

      {seleccionada && (
        <ModalAnularObligacion
          obligacion={seleccionada}
          cerrar={() => setSeleccionada(null)}
          confirmar={async (payload) => {
            await listado.anular(seleccionada.obl_cod, payload);
            resumen.recargar();
          }}
        />
      )}
    </>
  );
}
