import type { ReactNode } from "react";

interface Props {
  proveedores: boolean;
  vista?: string;
  children: ReactNode;
}

function IconoDocumentos() {
  return (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.7" className="h-4 w-4 shrink-0" aria-hidden="true">
      <path d="M5 3.5h7l3 3V16a1.5 1.5 0 0 1-1.5 1.5h-8A1.5 1.5 0 0 1 4 16V5A1.5 1.5 0 0 1 5.5 3.5Z" />
      <path d="M12 3.5V7h3M7 10h6M7 13h4" strokeLinecap="round" />
    </svg>
  );
}

function IconoProveedores() {
  return (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.7" className="h-4 w-4 shrink-0" aria-hidden="true">
      <path d="M3.5 16.5V5.5A1.5 1.5 0 0 1 5 4h5a1.5 1.5 0 0 1 1.5 1.5v11M11.5 8.5H15A1.5 1.5 0 0 1 16.5 10v6.5" />
      <path d="M2.5 16.5h15M6.5 7.5h2M6.5 10.5h2M13 11.5h1.5" strokeLinecap="round" />
    </svg>
  );
}

function IconoRegistro() {
  return (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" className="h-4 w-4 shrink-0" aria-hidden="true">
      <circle cx="10" cy="10" r="7" />
      <path d="M10 7v6M7 10h6" strokeLinecap="round" />
    </svg>
  );
}

export function LayoutErp({ proveedores, vista, children }: Props) {
  const esNueva = vista === "nueva";
  const claseNav = (activa: boolean) =>
    `flex items-center gap-2.5 rounded-md px-2.5 py-2 text-[13px] transition-colors duration-150 ${
      activa
        ? "bg-erp-accent/25 font-semibold text-white shadow-[inset_3px_0_0_#0d5bd7] max-md:shadow-[inset_0_-2px_0_#0d5bd7]"
        : "font-medium text-slate-300 hover:bg-slate-800 hover:text-white"
    }`;

  return (
    <>
      <a
        className="fixed -top-12 left-3 z-50 rounded-md bg-erp-accent px-3.5 py-2 text-xs font-semibold text-white transition-[top] duration-150 focus:top-2.5"
        href="#contenido-principal"
      >
        Ir al contenido
      </a>
      <div className="grid min-h-dvh grid-cols-[236px_minmax(0,1fr)] max-md:block">
        <aside className="flex flex-col justify-between border-r border-slate-800 bg-erp-sidebar px-3.5 py-4.5 text-slate-300 max-md:gap-2.5 max-md:border-r-0 max-md:border-b max-md:px-3.5 max-md:py-3">
          <div>
            <a className="mb-4 flex items-center gap-2.5 border-b border-slate-400/15 px-2 pb-4 pt-1.5 max-md:mb-2.5 max-md:pb-2.5" href="#/obligaciones">
              <span className="inline-flex h-8.5 w-8.5 shrink-0 items-center justify-center rounded-lg bg-erp-accent text-[13px] font-extrabold tracking-wider text-white" aria-hidden="true">
                CxP
              </span>
              <div className="grid min-w-0 gap-0.5">
                <strong className="text-sm font-bold tracking-tight text-slate-50">UNSA · ERP</strong>
                <span className="text-[11px] text-slate-400">Gestión Financiera</span>
              </div>
            </a>
            <p className="mb-2 ml-2.5 text-[10px] font-semibold tracking-[0.08em] text-slate-400">CUENTAS POR PAGAR</p>
            <nav className="grid gap-1 max-md:flex max-md:flex-wrap max-md:gap-1.5" aria-label="Cuentas por Pagar">
              <a href="#/obligaciones" className={claseNav(!proveedores && !esNueva)} aria-current={!proveedores && !esNueva ? "page" : undefined}>
                <IconoDocumentos />
                <span>Obligaciones</span>
              </a>
              <a href="#/obligaciones/registrar" className={claseNav(esNueva)} aria-current={esNueva ? "page" : undefined}>
                <IconoRegistro />
                <span>Nueva obligación</span>
              </a>
              <a href="#/proveedores" className={claseNav(proveedores)} aria-current={proveedores ? "page" : undefined}>
                <IconoProveedores />
                <span>Proveedores</span>
              </a>
            </nav>
          </div>
          <div className="grid gap-0.5 border-t border-slate-400/15 px-2.5 pb-1 pt-3 text-[11px] text-slate-400 max-md:hidden">
            <strong className="text-[11px] font-semibold text-slate-200">Tribu de Egresos · HU-01</strong>
            <span>Módulo operativo local</span>
          </div>
        </aside>

        <div className="flex min-w-0 flex-col">
          <header className="flex min-h-[56px] items-center justify-between gap-4 border-b border-slate-200 bg-white px-4 sm:px-6 lg:px-8">
            <div className="flex items-center gap-2 overflow-hidden whitespace-nowrap text-xs text-erp-muted">
              <span>Gestión Financiera</span>
              <span className="text-slate-400" aria-hidden="true">/</span>
              <span>Cuentas por Pagar</span>
              <span className="text-slate-400" aria-hidden="true">/</span>
              <strong className="font-semibold text-erp-ink">{proveedores ? "Proveedores" : "Obligaciones"}</strong>
            </div>
            <span className="text-right text-[11px] text-erp-muted max-[480px]:hidden">
              Universidad Nacional de San Agustín de Arequipa
            </span>
          </header>

          <main id="contenido-principal" className="mx-auto w-full max-w-[1440px] flex-1 min-w-0 px-4 py-5 sm:px-6 lg:px-8 lg:py-6">
            <header className="mb-5 flex flex-wrap items-end justify-between gap-3 border-b border-slate-200 pb-4">
              <div>
                <p className="mb-1 text-[10px] font-bold tracking-[0.09em] text-erp-accent">MÓDULO DE EGRESOS</p>
                <h1 className="m-0 text-[clamp(20px,1.45vw,24px)] font-bold tracking-tight text-erp-ink">
                  Cuentas por Pagar – {proveedores ? "Proveedores" : "Gestión de Obligaciones"}
                </h1>
                <div className="mt-1 text-xs text-erp-muted">
                  {proveedores
                    ? "Maestro referencial de proveedores y control de documentos de identidad."
                    : "Control operativo de comprobantes, vencimientos y saldos por pagar a proveedores."}
                </div>
              </div>
            </header>
            {children}
            <footer className="mt-7 flex flex-wrap justify-between gap-2 border-t border-slate-200 pt-3.5 text-[11px] text-erp-muted">
              <span>UNSA · ERP Financiero</span>
              <span>Cuentas por Pagar · HU-01</span>
            </footer>
          </main>
        </div>
      </div>
    </>
  );
}
