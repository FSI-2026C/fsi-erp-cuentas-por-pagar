import { useState } from "react";
import type { FormEvent } from "react";
import { extraerErroresCampo } from "../utils/errores";
import { Campo } from "../components/Campo";
import { EstadoListado } from "../components/EstadoListado";
import { useProveedores } from "../hooks/useProveedores";
import type { EstadoRegistro, Proveedor, ProveedorPayload } from "../types/proveedor";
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
    <form className="panel panel-interno formulario-proveedor" onSubmit={enviar} noValidate>
      <h3>{proveedor ? `Editar proveedor · ${proveedor.prv_cod}` : "Registrar proveedor"}</h3>
      {mensaje && <p role="alert" className="aviso-error">{mensaje}</p>}
      <fieldset disabled={pendiente}>
        <div className="cuadricula formulario-cuatro">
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
          <Campo etiqueta="Razón social o nombre" obligatorio clase="dos-columnas" error={errores.prv_nom}>
            <input required maxLength={200} value={datos.prv_nom} onChange={(evento) => cambiar("prv_nom", evento.target.value)} />
          </Campo>
          <Campo etiqueta="Estado" obligatorio error={errores.prv_est_reg}>
            <select required value={datos.prv_est_reg} onChange={(evento) => cambiar("prv_est_reg", evento.target.value as EstadoRegistro)}>
              <option value="A">Activo</option><option value="I">Inactivo</option>
              {proveedor?.prv_est_reg === "*" && <option value="*">Reservado</option>}
            </select>
          </Campo>
        </div>
        <div className="acciones-formulario">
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
      <div className="cabecera-pagina">
        <div>
          <h2>Listado de proveedores</h2>
          <p>Administre identidades RUC/DNI y habilitación operativa en obligaciones.</p>
        </div>
        <button type="button" className="boton boton-primario" disabled={Boolean(formulario) || actualizando} onClick={() => setFormulario("nuevo")}>Registrar proveedor</button>
      </div>
      {proveedores.datos && (
        <section className="resumen-proveedores" aria-label="Resumen de proveedores">
          <div className="kpi-card">
            <span className="kpi-titulo">Proveedores listados</span>
            <strong className="kpi-valor">{listaProveedores.length}</strong>
          </div>
          <div className="kpi-card">
            <span className="kpi-titulo">Activos habilitados</span>
            <strong className="kpi-valor">{totalActivos}</strong>
          </div>
          <div className="kpi-card">
            <span className="kpi-titulo">Inactivos o reservados</span>
            <strong className="kpi-valor">{totalInactivos}</strong>
          </div>
        </section>
      )}
      {formulario && <FormularioProveedor key={formulario === "nuevo" ? "nuevo" : formulario.prv_cod}
        proveedor={formulario === "nuevo" ? undefined : formulario}
        guardar={formulario === "nuevo" ? proveedores.crear : (datos) => proveedores.actualizar(formulario.prv_cod, datos)}
        cerrar={() => setFormulario(null)} />}
      <section className="panel" aria-label="Consulta de proveedores">
        <div className="filtros filtros-principales">
          <label className="campo">Buscar proveedor
            <input type="search" value={proveedores.q} placeholder="Nombre, RUC o DNI" onChange={(evento) => proveedores.setQ(evento.target.value)} />
          </label>
          <label className="campo">Estado
            <select value={proveedores.estado ?? ""} onChange={(evento) => proveedores.setEstado(evento.target.value as EstadoRegistro || undefined)}>
              <option value="">Todos los estados</option><option value="A">Activos</option>
              <option value="I">Inactivos</option><option value="*">Reservados</option>
            </select>
          </label>
          <button className="boton" type="button" onClick={() => { proveedores.setQ(""); proveedores.setEstado(undefined); }}>Limpiar filtros</button>
        </div>
        {errorEstado && <p className="aviso-error error-listado" role="alert">{errorEstado}</p>}
        {proveedores.datos?.length ? (
          <div className="desplazamiento-tabla" tabIndex={0} role="region" aria-label="Tabla de proveedores">
            <table className="tabla tabla-proveedores" aria-label="Proveedores">
              <thead><tr><th scope="col">Código</th><th scope="col">Proveedor</th><th scope="col">Documento</th><th scope="col">Estado</th><th scope="col">Acciones</th></tr></thead>
              <tbody>
                {proveedores.datos.map((proveedor) => (
                  <tr key={proveedor.prv_cod}>
                    <td>{proveedor.prv_cod}</td><td>{proveedor.prv_nom}</td>
                    <td>{nombreDocumentoIdentidad(proveedor.prv_doc_tip)} {proveedor.prv_doc_num}</td>
                    <td><span className={`estado-badge estado-${proveedor.prv_est_reg === "A" ? "verde" : "gris"}`}>{estados[proveedor.prv_est_reg]}</span></td>
                    <td><div className="acciones-fila" role="group" aria-label={`Acciones de ${proveedor.prv_nom}`}>
                      <button className="boton boton-pequeno" type="button" disabled={Boolean(formulario) || actualizando}
                        onClick={() => { setErrorEstado(undefined); setFormulario(proveedor); }}>Editar</button>
                      <button className="boton boton-pequeno" type="button" disabled={Boolean(formulario) || actualizando}
                        onClick={() => void alternarEstado(proveedor)}>{proveedor.prv_est_reg === "A" ? "Inactivar" : "Activar"}</button>
                    </div></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <EstadoListado cargando={proveedores.cargando} error={proveedores.error} reintentar={proveedores.recargar}
          recurso="proveedores" filtrado={Boolean(proveedores.q.trim() || proveedores.estado)} />}
      </section>
    </>
  );
}
