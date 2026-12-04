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
      <div className="estado-listado">
        <p role="alert">{error}</p>
        {reintentar && <button type="button" className="boton" onClick={reintentar}>Reintentar</button>}
      </div>
    );
  }
  return (
    <div className="estado-listado" role="status" aria-busy={cargando}>
      {cargando ? `Cargando ${recurso}…` : filtrado ? `No se encontraron ${recurso} con los filtros aplicados.` : `No hay ${recurso} para mostrar.`}
    </div>
  );
}
