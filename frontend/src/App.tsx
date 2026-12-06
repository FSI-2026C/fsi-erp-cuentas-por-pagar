import { useEffect, useSyncExternalStore } from "react";
import { LayoutErp } from "./components/LayoutErp";
import { DetalleObligacionPage } from "./pages/DetalleObligacionPage";
import { FormularioObligacionPage } from "./pages/FormularioObligacionPage";
import { ListadoObligacionesPage } from "./pages/ListadoObligacionesPage";
import { ProveedoresPage } from "./pages/ProveedoresPage";
import { resolverRuta } from "./utils/rutas";

function suscribirRuta(actualizar: () => void) {
  window.addEventListener("hashchange", actualizar);
  return () => window.removeEventListener("hashchange", actualizar);
}

const leerHash = () => window.location.hash;

export default function App() {
  const hash = useSyncExternalStore(suscribirRuta, leerHash);
  const ruta = resolverRuta(hash, window.location.search);

  useEffect(() => { window.scrollTo(0, 0); }, [hash]);

  return (
    <LayoutErp proveedores={ruta.vista === "proveedores"} vista={ruta.vista}>
      {ruta.vista === "listado" && <ListadoObligacionesPage key={ruta.diagnostico} diagnostico={ruta.diagnostico} />}
      {ruta.vista === "nueva" && <FormularioObligacionPage />}
      {ruta.vista === "editar" && <FormularioObligacionPage key={ruta.codigo} codigo={ruta.codigo} />}
      {ruta.vista === "detalle" && <DetalleObligacionPage key={ruta.codigo} codigo={ruta.codigo} />}
      {ruta.vista === "proveedores" && <ProveedoresPage />}
      {ruta.vista === "desconocida" && (
        <div className="rounded-[10px] border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="m-0 text-[17px] font-bold text-erp-ink">Página no encontrada</h2>
          <a className="mt-3 inline-flex items-center gap-1.5 text-xs font-medium text-erp-muted hover:text-erp-accent hover:underline" href="#/obligaciones">
            ← Volver al listado
          </a>
        </div>
      )}
    </LayoutErp>
  );
}
