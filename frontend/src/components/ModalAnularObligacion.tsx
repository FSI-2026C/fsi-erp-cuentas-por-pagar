import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import type { AnularObligacionPayload, Obligacion } from "../types/obligacion";
import { extraerErroresCampo } from "../utils/errores";
import { formatearComprobante, formatearImporte } from "../utils/formato";
import { validarMotivoAnulacion } from "../utils/validacion";
import { Campo, Dato } from "./Campo";

interface Props {
  obligacion: Obligacion;
  confirmar: (payload: AnularObligacionPayload) => Promise<void>;
  cerrar: () => void;
}

export function ModalAnularObligacion({ obligacion, confirmar, cerrar }: Props) {
  const dialogo = useRef<HTMLDialogElement>(null);
  const [motivo, setMotivo] = useState("");
  const [pendiente, setPendiente] = useState(false);
  const [errorMotivo, setErrorMotivo] = useState<string>();
  const [errorGeneral, setErrorGeneral] = useState<string>();

  useEffect(() => {
    const elemento = dialogo.current;
    elemento?.showModal();
    return () => elemento?.close();
  }, []);

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (pendiente) return;
    setErrorGeneral(undefined);
    const error = validarMotivoAnulacion(motivo);
    setErrorMotivo(error);
    if (error) return;

    setPendiente(true);
    try {
      await confirmar({ motivo: motivo.trim() });
      cerrar();
    } catch (error) {
      const { campos, mensajeGeneral } = extraerErroresCampo(error);
      setErrorMotivo(campos.motivo);
      setErrorGeneral(mensajeGeneral);
      setPendiente(false);
    }
  }

  const longitudMotivo = [...motivo.trim()].length;
  const porcentajeMotivo = Math.min(100, Math.round((longitudMotivo / 10) * 100));
  const motivoValido = longitudMotivo >= 10;

  return (
    <dialog
      className="fixed inset-0 m-auto max-h-[calc(100dvh-28px)] w-[min(500px,calc(100%-28px))] overflow-auto rounded-[10px] border border-slate-200 bg-white p-6 text-erp-text shadow-lg max-[480px]:p-4"
      ref={dialogo}
      aria-labelledby="titulo-anulacion"
      onCancel={(evento) => { evento.preventDefault(); if (!pendiente) cerrar(); }}
    >
      <h2 id="titulo-anulacion" className="m-0 text-[17px] font-bold text-erp-ink">Confirmar anulación</h2>
      <p className="mt-1.5 text-xs text-erp-muted">Verifique la obligación antes de confirmar el cambio de estado.</p>
      <dl className="my-4 grid grid-cols-2 gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3.5">
        <Dato etiqueta="Proveedor" ancho>{obligacion.proveedor_detalle.prv_nom}</Dato>
        <Dato etiqueta="Comprobante">{obligacion.tipo_comprobante_detalle.doc_tip_des} · {formatearComprobante(obligacion.obl_doc_ser, obligacion.obl_doc_num)}</Dato>
        <Dato etiqueta="Importe">{formatearImporte(obligacion.moneda, obligacion.obl_imp)}</Dato>
        <Dato etiqueta="Cambio de estado" ancho>Registrada → <strong>Anulada</strong></Dato>
      </dl>
      <p className="mb-3.5 rounded-md border border-amber-200 bg-amber-50 px-3 py-2.5 text-xs text-amber-800">
        <strong>El registro no se eliminará.</strong> Solo cambiará su estado a «Anulada» y seguirá disponible para consulta. No podrá editarse ni revertirse desde esta opción.
      </p>
      <form noValidate onSubmit={enviar}>
        <Campo etiqueta="Motivo de anulación" obligatorio error={errorMotivo} ayuda={`${longitudMotivo}/500 caracteres · Mínimo 10`}>
          <textarea required maxLength={500} rows={3} value={motivo} disabled={pendiente} placeholder="Indique el motivo de la anulación"
            onChange={(evento) => { setMotivo(evento.target.value); setErrorMotivo(undefined); }} />
        </Campo>
        <svg viewBox="0 0 100 4" preserveAspectRatio="none" className="mt-1.5 h-1 w-full overflow-hidden rounded-full bg-slate-200" aria-hidden="true">
          <rect x="0" y="0" width={porcentajeMotivo} height="4" rx="2" className={motivoValido ? "fill-emerald-700" : "fill-amber-600"} />
        </svg>
        {errorGeneral && <p role="alert" className="mt-3 rounded-md border border-red-200 bg-red-50 px-3 py-2.5 text-xs text-red-700">{errorGeneral}</p>}
        <div className="mt-4 flex flex-wrap items-center justify-end gap-2 border-t border-slate-200 pt-4">
          <button type="button" className="boton" onClick={cerrar} disabled={pendiente}>Cancelar</button>
          <button type="submit" className="boton boton-peligro" disabled={pendiente}>{pendiente ? "Anulando…" : "Confirmar anulación"}</button>
        </div>
      </form>
    </dialog>
  );
}
