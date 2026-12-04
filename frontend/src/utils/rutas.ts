export function urlObligacion(codigo: string, editar = false): string {
  return `#/obligaciones/${encodeURIComponent(codigo)}${editar ? "/editar" : ""}`;
}

export type Ruta =
  | { vista: "listado"; diagnostico: string | null }
  | { vista: "nueva" | "proveedores" | "desconocida" }
  | { vista: "detalle" | "editar"; codigo: string };

export function resolverRuta(hash: string, busqueda: string): Ruta {
  const [fragmento, consulta] = hash.slice(1).split("?", 2);
  const ruta = fragmento.replace(/\/+$/, "");
  if (!ruta || ruta === "/obligaciones") {
    const diagnostico = new URLSearchParams(consulta).get("estado") ?? new URLSearchParams(busqueda).get("estado");
    return { vista: "listado", diagnostico };
  }
  if (ruta === "/obligaciones/registrar") return { vista: "nueva" };
  if (ruta === "/proveedores") return { vista: "proveedores" };
  const detalle = /^\/obligaciones\/([^/]+)(\/editar)?$/.exec(ruta);
  if (detalle) {
    try {
      return { vista: detalle[2] ? "editar" : "detalle", codigo: decodeURIComponent(detalle[1]) };
    } catch {
      return { vista: "desconocida" };
    }
  }
  return { vista: "desconocida" };
}
