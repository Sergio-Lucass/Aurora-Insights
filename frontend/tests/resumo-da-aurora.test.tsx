import type { ComponentProps } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { ResumoDaAurora } from "@/components/dashboard/resumo-da-aurora";
import { baseDaDemo } from "@/lib/mocks";

const diego = baseDaDemo.paineis.diego;
const marcos = baseDaDemo.paineis.marcos;
const insightsDiego = baseDaDemo.insights.diego;

type Props = ComponentProps<typeof ResumoDaAurora>;

function props(overrides: Partial<Props> = {}): Props {
  return {
    painel: diego,
    insights: insightsDiego,
    carregando: false,
    erro: null,
    pergunta: null,
    enviando: false,
    aoPerguntar: () => {},
    aoTentarNovamente: () => {},
    ...overrides,
  };
}

describe("resumo da aurora", () => {
  it("mostra o texto, a origem e as recomendações", () => {
    const html = renderToStaticMarkup(<ResumoDaAurora {...props()} />);

    expect(html).toContain("Resumo da Aurora");
    expect(html).toContain("resumo determinístico");
    expect(html).toContain("R$");
    expect(html).toContain("Recomendações");
    expect(html).toContain("Pergunte alguma coisa");
  });

  it("mostra a pergunta de comissão só de quem vende", () => {
    const comComissao = renderToStaticMarkup(<ResumoDaAurora {...props()} />);
    expect(comComissao).toContain("Minha comissão");

    const semComissao = renderToStaticMarkup(
      <ResumoDaAurora {...props({ painel: marcos })} />,
    );
    expect(semComissao).not.toContain("Minha comissão");
  });

  it("tem estado de carregamento e de erro", () => {
    const carregando = renderToStaticMarkup(
      <ResumoDaAurora {...props({ insights: null, carregando: true })} />,
    );
    expect(carregando).toContain("Lendo os números");

    const erro = renderToStaticMarkup(
      <ResumoDaAurora {...props({ insights: null, erro: "falha de rede" })} />,
    );
    expect(erro).toContain("falha de rede");
    expect(erro).toContain("Tentar novamente");
  });

  it("mostra o aviso de degradação", () => {
    const html = renderToStaticMarkup(
      <ResumoDaAurora
        {...props({
          insights: { ...insightsDiego, aviso: "IA indisponível." },
        })}
      />,
    );

    expect(html).toContain("IA indisponível");
  });
});
