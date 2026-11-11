import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { BalaoDeResposta } from "@/components/chat/balao-de-resposta";
import { baseDaDemo } from "@/lib/mocks";

/**
 * Testes da resposta a uma pergunta na conversa.
 *
 * A resposta é texto — o mesmo conteúdo do card "Resumo da Aurora" do painel.
 * O teste prova também a ausência do painel gráfico: ele aparece uma vez, na
 * mensagem de resumo do período, e não a cada pergunta.
 */

const insightsDiego = baseDaDemo.insights.diego;

describe("balao de resposta", () => {
  it("mostra o texto da IA e a origem do texto", () => {
    const html = renderToStaticMarkup(<BalaoDeResposta insights={insightsDiego} />);

    expect(html).toContain("Resposta da Aurora");
    expect(html).toContain("resumo determinístico");
    expect(html).toContain("R$ 326.697,48");
    expect(html).toContain("103,0% da meta");
    expect(html).not.toContain("NaN");
    expect(html).not.toContain("undefined");
  });

  it("lista recomendações e não repete o gráfico", () => {
    const html = renderToStaticMarkup(<BalaoDeResposta insights={insightsDiego} />);

    expect(html).toContain("Recomendações");
    expect(html).toContain("Priorizar o acompanhamento");

    expect(html).not.toContain("stroke-dasharray");
    expect(html).not.toContain("Atingimento da meta:");
    expect(html).not.toContain("Indicadores do período");
    expect(html).not.toContain("Meta do período");
  });

  it("exibe o aviso quando a IA degradou", () => {
    const html = renderToStaticMarkup(
      <BalaoDeResposta
        insights={{
          ...insightsDiego,
          aviso: "IA indisponível: timeout. Usando resumo determinístico.",
        }}
      />,
    );

    expect(html).toContain("IA indisponível");
  });

  it("marca a resposta gerada por IA", () => {
    const html = renderToStaticMarkup(
      <BalaoDeResposta insights={{ ...insightsDiego, origem: "ia" }} />,
    );

    expect(html).toContain("texto por IA");
    expect(html).not.toContain("resumo determinístico");
  });
});
