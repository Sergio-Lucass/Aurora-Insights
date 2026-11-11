import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { BlocoDeMeta } from "@/components/metrics/bloco-de-meta";
import { baseDaDemo } from "@/lib/mocks";

const diego = baseDaDemo.paineis.diego;
const marcos = baseDaDemo.paineis.marcos;

describe("bloco de meta", () => {
  it("mostra meta, realizado, atingimento e comissão própria", () => {
    const html = renderToStaticMarkup(<BlocoDeMeta painel={diego} />);

    expect(html).toContain("Meta do período");
    expect(html).toContain("R$ 317.200,00");
    expect(html).toContain("103,0%");
    expect(html).toContain("R$ 326.697,48");
    expect(html).toContain("Sua comissão");
    expect(html).toContain("R$ 327,47");
    expect(html).toContain("acima da meta");
    expect(html).not.toContain("NaN");
    expect(html).not.toContain("undefined");
  });

  it("não mostra comissão de quem não vende", () => {
    const html = renderToStaticMarkup(<BlocoDeMeta painel={marcos} />);

    expect(html).not.toContain("Sua comissão");
    expect(html).toContain("96,4%");
  });

  it("marca mês parcial", () => {
    const parcial = {
      ...diego,
      periodo: {
        ...diego.periodo,
        parcial: true,
        dias_com_dados: 1,
      },
    };

    const html = renderToStaticMarkup(<BlocoDeMeta painel={parcial} />);

    expect(html).toContain("Mês em curso");
    expect(html).toContain("mês parcial");
    expect(html).toContain("1 de");
  });
});
