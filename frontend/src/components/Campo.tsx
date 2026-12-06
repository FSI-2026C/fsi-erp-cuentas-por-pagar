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
    <div className={clase ? `campo flex min-w-0 flex-col gap-1.5 text-xs font-medium text-erp-text ${clase}` : "campo flex min-w-0 flex-col gap-1.5 text-xs font-medium text-erp-text"}>
      <label htmlFor={id} className="flex flex-wrap items-center gap-1">
        {etiqueta}{obligatorio && <span className="text-red-700" aria-hidden="true"> *</span>}
        {opcional && <span className="font-normal text-erp-muted"> (opcional)</span>}
      </label>
      {cloneElement(children, { id, "aria-invalid": Boolean(error), "aria-describedby": descripcion || undefined })}
      {ayuda && <p className="m-0 text-[11px] font-normal text-erp-muted" id={`${id}-ayuda`}>{ayuda}</p>}
      {error && <p className="m-0 text-[11px] font-normal text-red-700" id={`${id}-error`}>{error}</p>}
    </div>
  );
}

export function Dato({ etiqueta, children, ancho }: { etiqueta: string; children: ReactNode; ancho?: boolean }) {
  return (
    <div className={ancho ? "col-span-full" : undefined}>
      <dt className="mb-1 text-[11px] font-semibold text-erp-muted">{etiqueta}</dt>
      <dd className="m-0 whitespace-pre-wrap break-words text-erp-text">{children}</dd>
    </div>
  );
}
