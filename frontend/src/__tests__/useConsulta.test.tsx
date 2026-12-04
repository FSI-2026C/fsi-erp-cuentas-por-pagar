// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/http";
import { useConsulta } from "../hooks/useConsulta";

afterEach(() => {
  cleanup();
});

interface PruebaProps {
  cargar: (signal: AbortSignal) => Promise<string>;
  habilitada?: boolean;
}

function VisorConsulta({ cargar, habilitada = true }: PruebaProps) {
  const { datos, error, cargando, recargar } = useConsulta(cargar, habilitada);

  return (
    <div>
      <span data-testid="estado">{cargando ? "cargando" : "listo"}</span>
      {datos !== undefined && <p data-testid="datos">{datos}</p>}
      {error !== undefined && <p role="alert">{error}</p>}
      <button type="button" onClick={recargar}>
        Recargar
      </button>
    </div>
  );
}

describe("Hook useConsulta (P-07)", () => {
  it("inicia en carga y resuelve con los datos recibidos", async () => {
    let resolver!: (valor: string) => void;
    const cargar = vi.fn(
      () => new Promise<string>((resolve) => {
        resolver = resolve;
      }),
    );

    render(<VisorConsulta cargar={cargar} />);

    expect(screen.getByTestId("estado")).toHaveTextContent("cargando");
    expect(screen.queryByTestId("datos")).not.toBeInTheDocument();
    expect(cargar).toHaveBeenCalledTimes(1);

    resolver("Obligación cargada");

    expect(await screen.findByTestId("datos")).toHaveTextContent("Obligación cargada");
    expect(screen.getByTestId("estado")).toHaveTextContent("listo");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("expone el mensaje de ApiError cuando la consulta falla y permite recargar", async () => {
    const cargar = vi
      .fn<(signal: AbortSignal) => Promise<string>>()
      .mockRejectedValueOnce(new ApiError(500, "ERROR_INTERNO", "Fallo temporal del servicio."))
      .mockResolvedValueOnce("Datos recuperados");

    render(<VisorConsulta cargar={cargar} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Fallo temporal del servicio.");
    expect(screen.getByTestId("estado")).toHaveTextContent("listo");

    fireEvent.click(screen.getByRole("button", { name: "Recargar" }));

    expect(await screen.findByTestId("datos")).toHaveTextContent("Datos recuperados");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(cargar).toHaveBeenCalledTimes(2);
  });

  it("normaliza errores no tipados y no consulta cuando está deshabilitado", async () => {
    const cargarDeshabilitado = vi.fn(async () => "nunca");
    const { rerender } = render(<VisorConsulta cargar={cargarDeshabilitado} habilitada={false} />);

    expect(screen.getByTestId("estado")).toHaveTextContent("listo");
    expect(cargarDeshabilitado).not.toHaveBeenCalled();

    const cargarErrorRed = vi.fn(async () => {
      throw new TypeError("Failed to fetch");
    });
    rerender(<VisorConsulta cargar={cargarErrorRed} habilitada />);

    expect(await screen.findByRole("alert")).toHaveTextContent("No se pudo completar la operación.");
  });

  it("aborta el AbortSignal pendiente al desmontar el componente", async () => {
    let senalRecibida: AbortSignal | undefined;
    const cargar = vi.fn(
      (signal: AbortSignal) => new Promise<string>(() => {
        senalRecibida = signal;
      }),
    );

    const { unmount } = render(<VisorConsulta cargar={cargar} />);
    await waitFor(() => expect(senalRecibida).toBeDefined());
    expect(senalRecibida?.aborted).toBe(false);

    unmount();
    expect(senalRecibida?.aborted).toBe(true);
  });
});
