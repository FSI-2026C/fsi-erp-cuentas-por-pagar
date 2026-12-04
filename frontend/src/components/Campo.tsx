import { cloneElement, useId } from "react";
import type { AriaAttributes, ReactElement, ReactNode } from "react";

interface Props {
  etiqueta: string;
  obligatorio?: boolean;
  opcional?: boolean;
  ayuda?: string;
  error?: string;
  clase?: string;
  children: ReactElement<AriaAttributes & { id?: string }>;
}

export function Campo({ etiqueta, obligatorio, opcional, ayuda, error, clase, children }: Props) {
  const id = useId();
  const descripcion = [ayuda && `${id}-ayuda`, error && `${id}-error`].filter(Boolean).join(" ");
  return (
    <div className={clase ? `campo ${clase}` : "campo"}>
      <label htmlFor={id}>
        {etiqueta}{obligatorio && <span className="asterisco" aria-hidden="true"> *</span>}
        {opcional && <span className="texto-secundario"> (opcional)</span>}
      </label>
      {cloneElement(children, { id, "aria-invalid": Boolean(error), "aria-describedby": descripcion || undefined })}
      {ayuda && <p className="nota" id={`${id}-ayuda`}>{ayuda}</p>}
      {error && <p className="error-campo" id={`${id}-error`}>{error}</p>}
    </div>
  );
}

export function Dato({ etiqueta, children, ancho }: { etiqueta: string; children: ReactNode; ancho?: boolean }) {
  return (
    <div className={ancho ? "dato-ancho" : undefined}>
      <dt>{etiqueta}</dt>
      <dd>{children}</dd>
    </div>
  );
}
