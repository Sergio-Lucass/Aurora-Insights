import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { TabelaDeRanking } from "@/components/dashboard/tabela-de-ranking";
import { baseDaDemo } from "@/lib/mocks";

const marcos = baseDaDemo.paineis.marcos;
const patricia = baseDaDemo.paineis.patricia;
const diego = baseDaDemo.paineis.diego;

function linhas(html: string): number {
  return html.match(/data-linha-ranking="true"/g)?.length ?? 0;
}

describe("tabela de ranking", () => {
  it("mostra o recorte inicial e oferece a lista completa", () => {
    const html = renderToStaticMarkup(
      <TabelaDeRanking
        ranking={marcos.ranking}
        titulo="Desempenho das lojas"
        descricao="120 lojas ordenadas por atingimento da meta."
        limiteInicial={10}
      />,
    );

    expect(html).toContain("Desempenho das lojas");
    expect(linhas(html)).toBe(10);
    expect(html).toContain("Ver todas as 120");
    expect(html).toContain("120 lojas no total");
    expect(html).not.toContain("NaN");
    expect(html).not.toContain("undefined");
  });

  it("mostra todas as 120 lojas quando a lista está expandida", () => {
    const html = renderToStaticMarkup(
      <TabelaDeRanking
        ranking={marcos.ranking}
        titulo="Desempenho das lojas"
        descricao="120 lojas ordenadas por atingimento da meta."
        limiteInicial={120}
      />,
    );

    expect(linhas(html)).toBe(120);
  });

  it("mostra as 20 lojas da regional e os 8 vendedores da loja", () => {
    const regional = renderToStaticMarkup(
      <TabelaDeRanking
        ranking={patricia.ranking}
        titulo="Lojas da regional R1"
        descricao="20 lojas ordenadas por atingimento da meta."
        limiteInicial={20}
      />,
    );

    expect(linhas(regional)).toBe(20);
    expect(regional).toContain("20 lojas no total");

    const loja = renderToStaticMarkup(
      <TabelaDeRanking
        ranking={diego.ranking}
        titulo="Time da loja"
        descricao="8 vendedores com meta individual, ordenados por atingimento."
        limiteInicial={8}
      />,
    );

    expect(linhas(loja)).toBe(8);
    expect(loja).toContain("Vendedor");
    expect(loja).toContain("8 vendedores no total");
  });

  it("não renderiza tabela sem ranking", () => {
    const html = renderToStaticMarkup(
      <TabelaDeRanking ranking={[]} titulo="Sem ranking" descricao="—" />,
    );

    expect(html).toBe("");
  });
});
