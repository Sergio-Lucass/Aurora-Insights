import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { ChipsDePergunta } from "@/components/chat/chips-de-pergunta";

/**
 * O chip de navegação é o único item da linha que não é uma pergunta: ele leva
 * ao painel do perfil ativo, com o identificador na URL. O teste prova o destino
 * e o rótulo com o nome da pessoa, e garante que o painel — que usa o mesmo
 * componente — não ganhe um atalho para a própria tela.
 */
describe("chips de sugestão", () => {
  it("leva ao painel do perfil ativo quando recebe o destino", () => {
    const html = renderToStaticMarkup(
      <ChipsDePergunta
        aoPerguntar={() => {}}
        desabilitado={false}
        mostrarComissao={false}
        linkDoPainel={{
          href: "/?perfil=patricia",
          rotulo: "Ver painel de Patrícia",
        }}
      />,
    );

    expect(html).toContain('href="/?perfil=patricia"');
    expect(html).toContain("Ver painel de Patrícia");
    expect(html).toContain("Quanto falta para a meta?");
  });

  it("não acrescenta navegação quando o destino não é passado", () => {
    const html = renderToStaticMarkup(
      <ChipsDePergunta
        aoPerguntar={() => {}}
        desabilitado={false}
        mostrarComissao={false}
      />,
    );

    expect(html).not.toContain("Ver painel");
    expect(html).not.toContain("href=");
  });

  it("oferece a pergunta de comissão só para quem tem comissão própria", () => {
    const comComissao = renderToStaticMarkup(
      <ChipsDePergunta aoPerguntar={() => {}} desabilitado={false} mostrarComissao />,
    );
    expect(comComissao).toContain("Minha comissão");

    const semComissao = renderToStaticMarkup(
      <ChipsDePergunta
        aoPerguntar={() => {}}
        desabilitado={false}
        mostrarComissao={false}
      />,
    );
    expect(semComissao).not.toContain("Minha comissão");
  });
});
