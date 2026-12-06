import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { extraerErroresCampo } from "../utils/errores";
import type { AnularObligacionPayload, Obligacion } from "../types/obligacion";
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
    <dialog className="modal" ref={dialogo} aria-labelledby="titulo-anulacion"
      onCancel={(evento) => { evento.preventDefault(); if (!pendiente) cerrar(); }}>
      <h2 id="titulo-anulacion">Confirmar anulación</h2>
      <p className="texto-secundario">Verifique la obligación antes de confirmar el cambio de estado.</p>
      <dl className="resumen-modal">
        <Dato etiqueta="Proveedor" ancho>{obligacion.proveedor_detalle.prv_nom}</Dato>
        <Dato etiqueta="Comprobante">{obligacion.tipo_comprobante_detalle.doc_tip_des} · {formatearComprobante(obligacion.obl_doc_ser, obligacion.obl_doc_num)}</Dato>
        <Dato etiqueta="Importe">{formatearImporte(obligacion.moneda, obligacion.obl_imp)}</Dato>
        <Dato etiqueta="Cambio de estado" ancho>Registrada → <strong>Anulada</strong></Dato>
      </dl>
      <p className="aviso-ambar"><strong>El registro no se eliminará.</strong> Solo cambiará su estado a «Anulada» y seguirá disponible para consulta. No podrá editarse ni revertirse desde esta opción.</p>
      <form noValidate onSubmit={enviar}>
        <Campo etiqueta="Motivo de anulación" obligatorio error={errorMotivo} ayuda={`${longitudMotivo}/500 caracteres · Mínimo 10`}>
          <textarea required maxLength={500} rows={3} value={motivo} disabled={pendiente} placeholder="Indique el motivo de la anulación"
            onChange={(evento) => { setMotivo(evento.target.value); setErrorMotivo(undefined); }} />
        </Campo>
        <div className="barra-motivo" aria-hidden="true">
          <div
            className="barra-motivo-relleno"
            style={{
              width: `${porcentajeMotivo}%`,
              background: motivoValido ? "var(--verde-texto)" : "var(--ambar-texto)",
            }}
          />
        </div>
        {errorGeneral && <p role="alert" className="aviso-error">{errorGeneral}</p>}
        <div className="acciones-formulario">
          <button type="button" className="boton" onClick={cerrar} disabled={pendiente}>Cancelar</button>
          <button type="submit" className="boton boton-peligro" disabled={pendiente}>{pendiente ? "Anulando…" : "Confirmar anulación"}</button>
        </div>
      </form>
    </dialog>
  );
}
