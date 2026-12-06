import { useState } from "react";
import type { FormEvent } from "react";
import { Campo } from "../components/Campo";
import { EstadoListado } from "../components/EstadoListado";
import { useProveedores } from "../hooks/useProveedores";
import type { EstadoRegistro, Proveedor, ProveedorPayload } from "../types/proveedor";
import { extraerErroresCampo } from "../utils/errores";
import { nombreDocumentoIdentidad } from "../utils/formato";
import { validarProveedor } from "../utils/validacion";

const estados: Record<EstadoRegistro, string> = { A: "Activo", I: "Inactivo", "*": "Reservado" };
const inicial: ProveedorPayload = { prv_doc_tip: "6", prv_doc_num: "", prv_nom: "", prv_est_reg: "A" };

function FormularioProveedor({ proveedor, guardar, cerrar }: {
  proveedor?: Proveedor; guardar: (datos: ProveedorPayload) => Promise<Proveedor>; cerrar: () => void;
}) {
  const [datos, setDatos] = useState(proveedor ?? inicial);
  const [errores, setErrores] = useState<Partial<Record<string, string>>>({});
  const [mensaje, setMensaje] = useState<string>();
  const [pendiente, setPendiente] = useState(false);

  function cambiar<K extends keyof ProveedorPayload>(clave: K, valor: ProveedorPayload[K]) {
    setDatos((actuales) => ({ ...actuales, [clave]: valor }));
    setErrores((actuales) => ({ ...actuales, [clave]: undefined }));
  }

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (pendiente) return;
    setMensaje(undefined);
    const validacion = validarProveedor(datos);
    setErrores(validacion);
    if (Object.keys(validacion).length) return;
    setPendiente(true);
    try {
      await guardar({ ...datos, prv_doc_num: datos.prv_doc_num.trim(), prv_nom: datos.prv_nom.trim() });
      cerrar();
    } catch (error) {
      const resultado = extraerErroresCampo(error);
      setErrores(resultado.campos);
      setMensaje([resultado.mensajeGeneral, resultado.campos.prv_cod].filter(Boolean).join(" "));
      setPendiente(false);
    }
  }

  return (
    <form className="mb-4.5 min-w-0 rounded-[10px] border border-slate-200 bg-white p-6 shadow-xs max-md:p-4" onSubmit={enviar} noValidate>
      <h3 className="mb-4 text-sm font-bold text-erp-ink">{proveedor ? `Editar proveedor · ${proveedor.prv_cod}` : "Registrar proveedor"}</h3>
      {mensaje && <p role="alert" className="mb-3.5 rounded-md border border-red-200 bg-red-50 px-3 py-2.5 text-xs text-red-700">{mensaje}</p>}
      <fieldset disabled={pendiente} className="m-0 min-w-0 border-0 p-0">
        <div className="grid grid-cols-4 items-start gap-4 max-[950px]:grid-cols-2 max-[480px]:grid-cols-1">
          <Campo etiqueta="Tipo de documento" obligatorio error={errores.prv_doc_tip}>
            <select required value={datos.prv_doc_tip} onChange={(evento) => cambiar("prv_doc_tip", evento.target.value)}>
              <option value="6">RUC</option><option value="1">DNI</option>
              {proveedor && !["6", "1"].includes(proveedor.prv_doc_tip) &&
                <option value={proveedor.prv_doc_tip}>{nombreDocumentoIdentidad(proveedor.prv_doc_tip)}</option>}
            </select>
          </Campo>
          <Campo etiqueta="Número de documento" obligatorio error={errores.prv_doc_num}>
            <input required inputMode={datos.prv_doc_tip === "6" || datos.prv_doc_tip === "1" ? "numeric" : "text"} maxLength={64}
              value={datos.prv_doc_num} onChange={(evento) => cambiar("prv_doc_num", evento.target.value)} />
          </Campo>
          <Campo etiqueta="Razón social o nombre" obligatorio clase="col-span-2 max-[480px]:col-span-1" error={errores.prv_nom}>
            <input required maxLength={200} value={datos.prv_nom} onChange={(evento) => cambiar("prv_nom", evento.target.value)} />
          </Campo>
          <Campo etiqueta="Estado" obligatorio error={errores.prv_est_reg}>
            <select required value={datos.prv_est_reg} onChange={(evento) => cambiar("prv_est_reg", evento.target.value as EstadoRegistro)}>
              <option value="A">Activo</option><option value="I">Inactivo</option>
              {proveedor?.prv_est_reg === "*" && <option value="*">Reservado</option>}
            </select>
          </Campo>
        </div>
        <div className="mt-5 flex flex-wrap items-center justify-end gap-2 border-t border-slate-200 pt-4">
          <button type="button" className="boton" onClick={cerrar}>Cancelar</button>
          <button type="submit" className="boton boton-primario">{pendiente ? "Guardando…" : "Guardar proveedor"}</button>
        </div>
      </fieldset>
    </form>
  );
}

export function ProveedoresPage() {
  const proveedores = useProveedores();
  const [formulario, setFormulario] = useState<Proveedor | "nuevo" | null>(null);
  const [actualizando, setActualizando] = useState(false);
  const [errorEstado, setErrorEstado] = useState<string>();

  async function alternarEstado(proveedor: Proveedor) {
    if (actualizando) return;
    setActualizando(true);
    setErrorEstado(undefined);
    try {
      await proveedores.actualizar(proveedor.prv_cod, { prv_est_reg: proveedor.prv_est_reg === "A" ? "I" : "A" });
    } catch (error) {
      setErrorEstado(extraerErroresCampo(error).mensajeGeneral);
    } finally {
      setActualizando(false);
    }
  }

  const listaProveedores = proveedores.datos ?? [];
  const totalActivos = listaProveedores.filter((item) => item.prv_est_reg === "A").length;
  const totalInactivos = listaProveedores.filter((item) => item.prv_est_reg !== "A").length;

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="m-0 text-[17px] font-bold text-erp-ink">Listado de proveedores</h2>
          <p className="mt-1 text-xs text-erp-muted">Administre identidades RUC/DNI y habilitación operativa en obligaciones.</p>
        </div>
        <button type="button" className="boton boton-primario" disabled={Boolean(formulario) || actualizando} onClick={() => setFormulario("nuevo")}>
          Registrar proveedor
        </button>
      </div>

      {proveedores.datos && (
        <section className="mb-4 grid grid-cols-3 gap-3 max-md:grid-cols-2 max-[480px]:grid-cols-1" aria-label="Resumen de proveedores">
          <div className="flex flex-col justify-between gap-2 rounded-[10px] border border-slate-200 bg-white px-4.5 py-4 shadow-xs">
            <span className="text-xs font-semibold text-erp-muted">Proveedores listados</span>
            <strong className="text-[clamp(21px,1.75vw,26px)] font-bold leading-tight text-erp-ink tabular-nums">{listaProveedores.length}</strong>
          </div>
          <div className="flex flex-col justify-between gap-2 rounded-[10px] border border-slate-200 bg-white px-4.5 py-4 shadow-xs">
            <span className="text-xs font-semibold text-erp-muted">Activos habilitados</span>
            <strong className="text-[clamp(21px,1.75vw,26px)] font-bold leading-tight text-erp-ink tabular-nums">{totalActivos}</strong>
          </div>
          <div className="flex flex-col justify-between gap-2 rounded-[10px] border border-slate-200 bg-white px-4.5 py-4 shadow-xs">
            <span className="text-xs font-semibold text-erp-muted">Inactivos o reservados</span>
            <strong className="text-[clamp(21px,1.75vw,26px)] font-bold leading-tight text-erp-ink tabular-nums">{totalInactivos}</strong>
          </div>
        </section>
      )}

      {formulario && (
        <FormularioProveedor
          key={formulario === "nuevo" ? "nuevo" : formulario.prv_cod}
          proveedor={formulario === "nuevo" ? undefined : formulario}
          guardar={formulario === "nuevo" ? proveedores.crear : (datos) => proveedores.actualizar(formulario.prv_cod, datos)}
          cerrar={() => setFormulario(null)}
        />
      )}

      <section className="min-w-0 rounded-[10px] border border-slate-200 bg-white shadow-xs" aria-label="Consulta de proveedores">
        <div className="grid grid-cols-[minmax(0,1fr)_minmax(168px,190px)_auto] items-end gap-3 px-4.5 py-4 max-md:grid-cols-[minmax(0,1fr)_auto] max-md:gap-2.5 max-md:px-3.5">
          <label className="campo flex min-w-0 flex-col gap-1.5 text-xs font-medium text-erp-text max-md:col-span-full">Buscar proveedor
            <input type="search" value={proveedores.q} placeholder="Nombre, RUC o DNI" onChange={(evento) => proveedores.setQ(evento.target.value)} />
          </label>
          <label className="campo flex min-w-0 flex-col gap-1.5 text-xs font-medium text-erp-text">Estado
            <select value={proveedores.estado ?? ""} onChange={(evento) => proveedores.setEstado(evento.target.value as EstadoRegistro || undefined)}>
              <option value="">Todos los estados</option><option value="A">Activos</option>
              <option value="I">Inactivos</option><option value="*">Reservados</option>
            </select>
          </label>
          <button className="boton" type="button" onClick={() => { proveedores.setQ(""); proveedores.setEstado(undefined); }}>Limpiar filtros</button>
        </div>

        {errorEstado && <p className="mx-4.5 mb-3 rounded-md border border-red-200 bg-red-50 px-3 py-2.5 text-xs text-red-700" role="alert">{errorEstado}</p>}

        {proveedores.datos?.length ? (
          <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Tabla de proveedores">
            <table className="w-full min-w-[640px] border-collapse text-xs text-erp-text" aria-label="Proveedores">
              <thead className="border-y border-slate-200 bg-slate-50">
                <tr>
                  <th scope="col" className="py-2.5 pr-2.5 pl-4.5 text-left text-[11px] font-bold tracking-wide text-erp-muted">Código</th>
                  <th scope="col" className="px-2.5 py-2.5 text-left text-[11px] font-bold tracking-wide text-erp-muted">Proveedor</th>
                  <th scope="col" className="px-2.5 py-2.5 text-left text-[11px] font-bold tracking-wide text-erp-muted">Documento</th>
                  <th scope="col" className="px-2.5 py-2.5 text-left text-[11px] font-bold tracking-wide text-erp-muted">Estado</th>
                  <th scope="col" className="py-2.5 pl-2.5 pr-4.5 text-left text-[11px] font-bold tracking-wide text-erp-muted">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {proveedores.datos.map((proveedor) => (
                  <tr key={proveedor.prv_cod} className="transition-colors duration-150 hover:bg-slate-50">
                    <td className="h-[60px] py-3 pr-2.5 pl-4.5 align-middle font-semibold text-erp-ink tabular-nums">{proveedor.prv_cod}</td>
                    <td className="h-[60px] px-2.5 py-3 align-middle font-medium text-erp-ink">{proveedor.prv_nom}</td>
                    <td className="h-[60px] px-2.5 py-3 align-middle tabular-nums">{nombreDocumentoIdentidad(proveedor.prv_doc_tip)} {proveedor.prv_doc_num}</td>
                    <td className="h-[60px] px-2.5 py-3 align-middle">
                      <span className={`estado-badge estado-${proveedor.prv_est_reg === "A" ? "verde" : "gris"}`}>{estados[proveedor.prv_est_reg]}</span>
                    </td>
                    <td className="h-[60px] py-3 pl-2.5 pr-4.5 align-middle">
                      <div className="flex items-center gap-1.5" role="group" aria-label={`Acciones de ${proveedor.prv_nom}`}>
                        <button className="boton boton-pequeno" type="button" disabled={Boolean(formulario) || actualizando}
                          onClick={() => { setErrorEstado(undefined); setFormulario(proveedor); }}>Editar</button>
                        <button className="boton boton-pequeno" type="button" disabled={Boolean(formulario) || actualizando}
                          onClick={() => void alternarEstado(proveedor)}>{proveedor.prv_est_reg === "A" ? "Inactivar" : "Activar"}</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EstadoListado
            cargando={proveedores.cargando}
            error={proveedores.error}
            reintentar={proveedores.recargar}
            recurso="proveedores"
            filtrado={Boolean(proveedores.q.trim() || proveedores.estado)}
          />
        )}
      </section>
    </>
  );
}
