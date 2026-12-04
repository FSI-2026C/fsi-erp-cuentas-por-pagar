import type { ReactNode } from "react";

export function LayoutErp({ proveedores, children }: { proveedores: boolean; children: ReactNode }) {
  return (
    <>
      <header className="barra-superior">
        <a className="marca" href="#/obligaciones"><strong>UNSA</strong><span>ERP Financiero</span></a>
        <span className="universidad">Universidad Nacional de San Agustín de Arequipa</span>
      </header>
      <div className="distribucion-erp">
        <aside className="barra-lateral">
          <p>CUENTAS POR PAGAR</p>
          <nav aria-label="Cuentas por Pagar">
            <a href="#/obligaciones" aria-current={proveedores ? undefined : "page"}>Obligaciones</a>
            <a href="#/proveedores" aria-current={proveedores ? "page" : undefined}>Proveedores</a>
          </nav>
        </aside>
        <main className="contenido-erp">
          <header className="cabecera-modulo">
            <p>GESTIÓN FINANCIERA</p>
            <h1>Cuentas por Pagar – {proveedores ? "Proveedores" : "Gestión de Obligaciones"}</h1>
            <div>{proveedores ? "Maestro referencial de proveedores." : "Administración de comprobantes y obligaciones con proveedores."}</div>
          </header>
          {children}
          <footer className="pie-erp"><span>UNSA · ERP Financiero</span><span>Cuentas por Pagar</span></footer>
        </main>
      </div>
    </>
  );
}
