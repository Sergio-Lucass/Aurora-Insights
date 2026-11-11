import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { PainelDoPerfil } from "@/components/dashboard/painel-do-perfil";

/**
 * O painel é um Client Component: no HTML estático os efeitos ainda não
 * rodaram. O teste prova o casco e os estados iniciais — a barra de perfis, o
 * cabeçalho e o esqueleto — sem depender de rede.
 */
describe("painel do perfil", () => {
  it("renderiza o casco e os estados iniciais", () => {
    const html = renderToStaticMarkup(<PainelDoPerfil />);

    expect(html).toContain("Aurora Insights");
    expect(html).toContain("Painel de gestão");
    expect(html).toContain("Carregando perfis");
    expect(html).toContain('aria-label="Carregando o painel"');
    expect(html).toContain("carregando a base");
    expect(html).not.toContain("Apresentação");
    expect(html).not.toContain("NaN");
    expect(html).not.toContain("undefined");
  });
});
