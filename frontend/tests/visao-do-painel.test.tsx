import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { VisaoDoPainel } from "@/components/dashboard/visao-do-painel";
import { baseDaDemo } from "@/lib/mocks";
import type { DashboardResposta, InsightsResposta } from "@/types/api";

const marcos = baseDaDemo.paineis.marcos;
const patricia = baseDaDemo.paineis.patricia;
const diego = baseDaDemo.paineis.diego;
const bianca = baseDaDemo.paineis.bianca;

function linhas(html: string): number {
  return html.match(/data-linha-ranking="true"/g)?.length ?? 0;
}

function render(
  painel: DashboardResposta,
  resumo: InsightsResposta | null = baseDaDemo.insights[
    painel.perfil.identificador
  ] ?? null,
): string {
  return renderToStaticMarkup(
    <VisaoDoPainel
      painel={painel}
      resumo={resumo}
      carregandoResumo={false}
      erroResumo={null}
      pergunta={null}
      enviandoResumo={false}
      aoPerguntar={() => {}}
      aoTentarNovamente={() => {}}
    />,
  );
}

describe("visão do painel", () => {
  it("Marcos: visão executiva com as 120 lojas e os alertas da rede", () => {
    const html = render(marcos);

    expect(html).toContain("Visão executiva da rede");
    expect(html).toContain("Rede inteira");
    expect(html).toContain("Desempenho das lojas");
    expect(html).toContain("Ver todas as 120");
    expect(linhas(html)).toBe(10);
    expect(html).toContain("Alertas de meta");
    expect(html).toContain("resumo determinístico");
    expect(html).toContain("O que este recorte não mostra");
    expect(html).not.toContain("NaN");
    expect(html).not.toContain("undefined");
  });

  it("Patrícia: visão regional com 20 lojas e sem alerta", () => {
    const html = render(patricia);

    expect(html).toContain("Visão regional R1");
    expect(html).toContain("Lojas da regional R1");
    expect(html).toContain("Nenhum alerta de meta");
    expect(linhas(html)).toBe(20);
    expect(html).not.toContain("Ver todas as 20");
  });

  it("Diego: visão da loja com 8 vendedores, comissão e alertas", () => {
    const html = render(diego);

    expect(html).toContain("Visão da loja L004");
    expect(html).toContain("Time da loja");
    expect(html).toContain("Sua comissão");
    expect(html).toContain("8 vendedores no total");
    expect(html).toContain("Minha comissão");
    expect(linhas(html)).toBe(8);
    expect(html.match(/data-alerta="abaixo_da_meta"/g)?.length).toBe(3);
  });

  it("Bianca: visão individual sem ranking de colegas", () => {
    const html = render(bianca);

    expect(html).toContain("Minha visão");
    expect(html).toContain("Sua carteira");
    expect(html).toContain("Sua comissão");
    expect(html).not.toContain("Time da loja");
    expect(linhas(html)).toBe(0);
  });
});
