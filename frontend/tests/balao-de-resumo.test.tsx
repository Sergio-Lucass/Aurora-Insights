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
 * aviso de degradação, destaque estruturado).
 */

const painelDiego = baseDaDemo.paineis.diego;
const insightsDiego = baseDaDemo.insights.diego;
const painelMarcos = baseDaDemo.paineis.marcos;
const insightsMarcos = baseDaDemo.insights.marcos;

describe("balao de resumo", () => {
  it("mostra período, meta, realizado e a comissão do próprio perfil", () => {
    const html = renderToStaticMarkup(
      <BalaoDeResumo painel={painelDiego} insights={insightsDiego} />,
    );

    expect(html).toContain("Resumo de segunda-feira");
    expect(html).toContain("outubro de 2026");
    expect(html).toContain("Meta do período");
    expect(html).toContain("R$ 317.200,00"); // meta
    expect(html).toContain("103,0%"); // atingimento no centro do anel
    expect(html).toContain("Realizado (valor vendido)");
    expect(html).toContain("R$ 326.697,48"); // valor vendido
    expect(html).toContain("Sua comissão");
    expect(html).toContain("R$ 327,47");
    expect(html).toContain("acima da meta");
    expect(html).not.toContain("NaN");
    expect(html).not.toContain("undefined");
  });

  it("não mostra comissão para perfil que não vende", () => {
    const html = renderToStaticMarkup(
      <BalaoDeResumo painel={painelMarcos} insights={insightsMarcos} />,
    );

    expect(html).not.toContain("Sua comissão");
    expect(html).toContain("R$ 33.866.189,59");
    expect(html).toContain("96,4%");
  });

  it("desenha o anel semântico com dasharray, não com biblioteca de gráfico", () => {
    const html = renderToStaticMarkup(
      <BalaoDeResumo painel={painelDiego} insights={insightsDiego} />,
    );

    expect(html).toContain("<svg");
    expect(html).toContain('role="img"');
    expect(html).toContain("Atingimento da meta: 103,0%");
    expect(html).toContain("stroke-dasharray");
    expect(html).toContain("stroke-dashoffset");
  });

  it("organiza os indicadores em micro-cartões, sem repetir o valor vendido", () => {
    const html = renderToStaticMarkup(
      <BalaoDeResumo painel={painelMarcos} insights={insightsMarcos} />,
    );

    expect(html).toContain("Indicadores do período");
    expect(html).toContain("Ticket médio");
    expect(html).toContain("P.A.");
    expect(html).toContain("Taxa de conversão");
    expect(html).toContain("pecas ÷ vendas"); // fórmula no title
    // `valor_vendido` já está no bloco de meta como "Realizado"; no grid ele
    // apareceria duas vezes com o mesmo número.
    expect(html).not.toContain(">Valor vendido<");
  });

  it("mostra comparações reais e destaques estruturados", () => {
    const html = renderToStaticMarkup(
      <BalaoDeResumo painel={painelMarcos} insights={insightsMarcos} />,
    );

    expect(html).toContain("Comparações");
    expect(html).toContain("Semana");
    expect(html).toContain("Domingo");
    expect(html).toContain("Ano anterior");
    expect(html).toContain("-3,1%"); // semana de Marcos
    expect(html).toContain("Destaque positivo");
    expect(html).toContain("Ponto de atenção");
    expect(html).toContain("L043"); // loja no destaque estruturado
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
    expect(html).toContain("Mês em curso");
    expect(html).toContain("IA indisponível");
  });

  it("sinaliza quando o texto veio do template, sem IA", () => {
    const html = renderToStaticMarkup(
      <BalaoDeResumo painel={painelDiego} insights={insightsDiego} />,
    );

    expect(insightsDiego.origem).toBe("fallback");
    expect(html).toContain("resumo determinístico");
  });
});
