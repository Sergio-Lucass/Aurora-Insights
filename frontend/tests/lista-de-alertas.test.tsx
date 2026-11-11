import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { ListaDeAlertas } from "@/components/dashboard/lista-de-alertas";
import { baseDaDemo } from "@/lib/mocks";

describe("lista de alertas", () => {
  it("mostra os alertas de meta do recorte", () => {
    const html = renderToStaticMarkup(
      <ListaDeAlertas alertas={baseDaDemo.paineis.diego.alertas} />,
    );

    expect(html).toContain("Alertas de meta");
    expect(html.match(/data-alerta="abaixo_da_meta"/g)?.length).toBe(3);
    expect(html).toContain("faltam");
  });

  it("declara explicitamente quando não há alerta", () => {
    const html = renderToStaticMarkup(
      <ListaDeAlertas alertas={baseDaDemo.paineis.patricia.alertas} />,
    );

    expect(html).toContain("Nenhum alerta de meta");
    expect(html).not.toContain('data-alerta="abaixo_da_meta"');
  });

  it("distingue o alerta de mês parcial", () => {
    const html = renderToStaticMarkup(
      <ListaDeAlertas
        alertas={[
          {
            tipo: "mes_parcial",
            mensagem: "Mês parcial: 1 de 30 dias com dados.",
            referencia: null,
            falta_para_meta: null,
          },
        ]}
      />,
    );

    expect(html).toContain('data-alerta="mes_parcial"');
    expect(html).toContain("Mês parcial");
  });
});
