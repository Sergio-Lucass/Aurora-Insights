import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { BarraLateral } from "@/components/layout/barra-lateral";
import { baseDaDemo } from "@/lib/mocks";
import type { EstadoDaBase } from "@/types/chat";

/**
 * Testes de renderização da barra lateral.
 *
 * Provam o que o servidor entrega no primeiro HTML: os quatro perfis com papel
 * e recorte legíveis, o perfil ativo marcado, a data da base e o alternador de
 * modo. A busca é testada em `perfis.test.ts`, na função pura que ela usa.
 */

const base: EstadoDaBase = {
  modo: "exemplo",
  hashBase: baseDaDemo.hash_base,
  dataReferencia: baseDaDemo.data_referencia,
  dataLimite: baseDaDemo.data_limite,
  validacao: baseDaDemo.validacao,
};

const props = {
  perfis: baseDaDemo.perfis,
  ativo: "marcos",
  aoSelecionar: () => {},
  modoApresentacao: false,
  aoAlternarModo: () => {},
  base,
};

describe("barra lateral", () => {
  it("lista os quatro perfis com papel, recorte e data da base", () => {
    const html = renderToStaticMarkup(<BarraLateral {...props} />);

    expect(html).toContain("Aurora Insights");
    expect(html).toContain("Painel de gestão");
    expect(html).toContain("Buscar perfil ou recorte");
    expect(html).toContain("Modo conversa");

    const naConversa = renderToStaticMarkup(
      <BarraLateral
        {...props}
        hrefDoModo="/"
        rotuloDoModo="Modo painel"
      />,
    );
    expect(naConversa).toContain("Modo painel");

    expect(html).toContain("Marcos Albuquerque");
    expect(html).toContain("Patrícia Lemos");
    expect(html).toContain("Diego Furtado");
    expect(html).toContain("Bianca Rocha");

    expect(html).toContain("Diretoria · rede inteira");
    expect(html).toContain("Gerência regional · regional R1");
    expect(html).toContain("Gerência de loja · loja L004");
    expect(html).toContain("Vendedor(a) · só a própria carteira");

    // O código cru do vendedor não aparece na tela.
    expect(html).not.toContain("C0031");

    expect(html).toContain("dados até 01/11/2026");
  });

  it("marca o perfil ativo com aria-current e badge", () => {
    const html = renderToStaticMarkup(<BarraLateral {...props} />);

    expect(html).toContain('aria-current="true"');
    expect(html).toContain("ativo");

    const outro = renderToStaticMarkup(<BarraLateral {...props} ativo="bianca" />);
    expect(outro).toContain('aria-current="true"');
  });

  it("mostra o alternador no modo atual", () => {
    const dev = renderToStaticMarkup(<BarraLateral {...props} />);
    expect(dev).toContain('aria-pressed="true"');
    expect(dev).toContain("Dev");
    expect(dev).toContain("Apresentação");

    const apresentacao = renderToStaticMarkup(
      <BarraLateral {...props} modoApresentacao />,
    );
    expect(apresentacao).toContain('aria-pressed="true"');
  });

  it("só mostra o botão de fechar quando está no drawer", () => {
    const semFechar = renderToStaticMarkup(<BarraLateral {...props} />);
    expect(semFechar).not.toContain("Fechar lista de perfis");

    const comFechar = renderToStaticMarkup(
      <BarraLateral {...props} aoFechar={() => {}} />,
    );
    expect(comFechar).toContain("Fechar lista de perfis");
  });
});
