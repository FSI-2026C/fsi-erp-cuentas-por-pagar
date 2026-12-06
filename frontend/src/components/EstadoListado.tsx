interface Props {
  cargando?: boolean;
  error?: string;
  reintentar?: () => void;
  filtrado?: boolean;
  recurso?: string;
}

export function EstadoListado({ cargando, error, reintentar, filtrado, recurso = "obligaciones" }: Props) {
  if (error) {
    return (
      <div className="grid min-h-[150px] content-center justify-items-center gap-3 border-t border-slate-200 p-6 text-center text-erp-muted first:border-t-0">
        <p role="alert" className="m-0">{error}</p>
        {reintentar && <button type="button" className="boton" onClick={reintentar}>Reintentar</button>}
      </div>
    );
  }
  return (
    <div className="grid min-h-[150px] content-center justify-items-center gap-3 border-t border-slate-200 p-6 text-center text-erp-muted first:border-t-0" role="status" aria-busy={cargando}>
      {cargando ? `Cargando ${recurso}…` : filtrado ? `No se encontraron ${recurso} con los filtros aplicados.` : `No hay ${recurso} para mostrar.`}
    </div>
  );
}
