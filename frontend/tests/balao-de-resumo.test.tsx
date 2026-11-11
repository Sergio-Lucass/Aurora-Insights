import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { BalaoDeResumo } from "@/components/chat/balao-de-resumo";
import { baseDaDemo } from "@/lib/mocks";

/**
 * Testes de renderização do resumo dentro do balão.
 *
 * Usam `renderToStaticMarkup` em vez de um DOM: o componente é puro (sem hook),
 * então o HTML gerado já prova o que interessa — os valores formatados, os
 * rótulos e as regras de exibição (comissão só do próprio perfil, mês parcial,
 * aviso de degradação).
 */

const painelDiego = baseDaDemo.paineis.diego;
const insightsDiego = baseDaDemo.insights.diego;

describe("balao de resumo", () => {
  it("mostra período, meta, indicadores e a comissão do próprio perfil", () => {
    const html = renderToStaticMarkup(
      <BalaoDeResumo painel={painelDiego} insights={insightsDiego} />,
    );

    expect(html).toContain("Resumo de segunda-feira");
    expect(html).toContain("outubro de 2026");
    expect(html).toContain("R$ 317.200,00"); // meta
    expect(html).toContain("103,0%"); // atingimento
    expect(html).toContain("R$ 326.697,48"); // valor vendido
    expect(html).toContain("Sua comissão");
    expect(html).toContain("R$ 327,47");
    expect(html).not.toContain("NaN");
    expect(html).not.toContain("undefined");
  });

  it("não mostra comissão para perfil que não vende", () => {
    const html = renderToStaticMarkup(
      <BalaoDeResumo
        painel={baseDaDemo.paineis.marcos}
        insights={baseDaDemo.insights.marcos}
      />,
    );

    expect(html).not.toContain("Sua comissão");
    expect(html).toContain("R$ 33.866.189,59");
    expect(html).toContain("96,4%");
  });

  it("marca mês parcial e exibe o aviso de degradação", () => {
    const painelParcial = {
      ...painelDiego,
      periodo: { ...painelDiego.periodo, parcial: true, dias_com_dados: 1 },
    };

    const html = renderToStaticMarkup(
      <BalaoDeResumo
        painel={painelParcial}
        insights={{
          ...insightsDiego,
          aviso: "IA indisponível: timeout. Usando resumo determinístico.",
        }}
      />,
    );

    expect(html).toContain("mês parcial");
    expect(html).toContain("IA indisponível");
  });

  it("sinaliza quando o texto veio do template, sem IA", () => {
    const html = renderToStaticMarkup(
      <BalaoDeResumo painel={painelDiego} insights={insightsDiego} />,
    );

    expect(insightsDiego.origem).toBe("fallback");
    expect(html).toContain("resumo determinístico");
  });

  it("desenha o medidor de atingimento com Recharts", () => {
    const html = renderToStaticMarkup(
      <BalaoDeResumo painel={painelDiego} insights={insightsDiego} />,
    );

    expect(html).toContain("<svg");
    expect(html).toContain('aria-hidden="true"');
  });
});
