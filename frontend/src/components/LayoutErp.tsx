import type { ReactNode } from "react";

interface Props {
  proveedores: boolean;
  vista?: string;
  children: ReactNode;
}

function IconoDocumentos() {
  return (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true">
      <path d="M5 3.5h7l3 3V16a1.5 1.5 0 0 1-1.5 1.5h-8A1.5 1.5 0 0 1 4 16V5A1.5 1.5 0 0 1 5.5 3.5Z" />
      <path d="M12 3.5V7h3M7 10h6M7 13h4" strokeLinecap="round" />
    </svg>
  );
}

function IconoProveedores() {
  return (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true">
      <path d="M3.5 16.5V5.5A1.5 1.5 0 0 1 5 4h5a1.5 1.5 0 0 1 1.5 1.5v11M11.5 8.5H15A1.5 1.5 0 0 1 16.5 10v6.5" />
      <path d="M2.5 16.5h15M6.5 7.5h2M6.5 10.5h2M13 11.5h1.5" strokeLinecap="round" />
    </svg>
  );
}

function IconoRegistro() {
  return (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <circle cx="10" cy="10" r="7" />
      <path d="M10 7v6M7 10h6" strokeLinecap="round" />
    </svg>
  );
}

export function LayoutErp({ proveedores, vista, children }: Props) {
  const esNueva = vista === "nueva";
  return (
    <>
      <a className="skip-link" href="#contenido-principal">Ir al contenido</a>
      <div className="distribucion-erp">
        <aside className="barra-lateral">
          <div>
            <a className="marca-sidebar" href="#/obligaciones">
              <span className="marca-logo" aria-hidden="true">CxP</span>
              <div className="marca-texto">
                <strong>UNSA · ERP</strong>
                <span>Gestión Financiera</span>
              </div>
            </a>
            <p className="grupo-label">CUENTAS POR PAGAR</p>
            <nav aria-label="Cuentas por Pagar">
              <a href="#/obligaciones" aria-current={!proveedores && !esNueva ? "page" : undefined}>
                <IconoDocumentos />
                <span>Obligaciones</span>
              </a>
              <a href="#/obligaciones/registrar" aria-current={esNueva ? "page" : undefined}>
                <IconoRegistro />
                <span>Nueva obligación</span>
              </a>
              <a href="#/proveedores" aria-current={proveedores ? "page" : undefined}>
                <IconoProveedores />
                <span>Proveedores</span>
              </a>
            </nav>
          </div>
          <div className="sidebar-pie">
            <strong>Tribu de Egresos · HU-01</strong>
            <span>Módulo operativo local</span>
          </div>
        </aside>

        <div className="area-principal">
          <header className="barra-superior">
            <div className="ruta-superior">
              <span>Gestión Financiera</span>
              <span className="ruta-separador" aria-hidden="true">/</span>
              <span>Cuentas por Pagar</span>
              <span className="ruta-separador" aria-hidden="true">/</span>
              <strong>{proveedores ? "Proveedores" : "Obligaciones"}</strong>
            </div>
            <span className="universidad">Universidad Nacional de San Agustín de Arequipa</span>
          </header>

          <main id="contenido-principal" className="contenido-erp">
            <header className="cabecera-modulo">
              <div>
                <p className="etiqueta-modulo">MÓDULO DE EGRESOS</p>
                <h1>Cuentas por Pagar – {proveedores ? "Proveedores" : "Gestión de Obligaciones"}</h1>
                <div className="subtitulo-modulo">
                  {proveedores
                    ? "Maestro referencial de proveedores y control de documentos de identidad."
                    : "Control operativo de comprobantes, vencimientos y saldos por pagar a proveedores."}
                </div>
              </div>
            </header>
            {children}
            <footer className="pie-erp">
              <span>UNSA · ERP Financiero</span>
              <span>Cuentas por Pagar · HU-01</span>
            </footer>
          </main>
        </div>
      </div>
    </>
  );
}
