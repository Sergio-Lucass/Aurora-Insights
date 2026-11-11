import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { FaixaDeIndicadores } from "@/components/dashboard/faixa-de-indicadores";
import { baseDaDemo } from "@/lib/mocks";

const html = renderToStaticMarkup(
  <FaixaDeIndicadores indicadores={baseDaDemo.paineis.marcos.indicadores} />,
);

describe("faixa de indicadores", () => {
  it("mostra seis indicadores do payload", () => {
    expect(html.match(/data-indicador=/g)?.length).toBe(6);
    expect(html).toContain('data-indicador="valor_vendido"');
    expect(html).toContain('data-indicador="vendas"');
    expect(html).toContain('data-indicador="atendimentos"');
    expect(html).toContain('data-indicador="ticket_medio"');
    expect(html).toContain('data-indicador="pa"');
    expect(html).toContain('data-indicador="conversao"');
  });

  it("não inventa indicador fora do payload", () => {
    expect(html).not.toContain('data-indicador="pecas"');
    expect(html).not.toContain("NaN");
    expect(html).not.toContain("undefined");
  });
});
