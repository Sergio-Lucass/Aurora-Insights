import { describe, expect, it } from "vitest";

import { nomeDoArquivo, textoDoResumo } from "@/lib/exportar";
import { baseDaDemo } from "@/lib/mocks";

const painel = baseDaDemo.paineis.diego;
const insights = baseDaDemo.insights.diego;

describe("exportação do resumo", () => {
  it("copia os números já formatados do painel", () => {
    const texto = textoDoResumo(painel, insights);

    expect(texto).toContain("Aurora Insights");
    expect(texto).toContain("Diego Furtado");
    expect(texto).toContain("outubro de 2026");
    expect(texto).toContain("R$ 317.200,00"); // meta
    expect(texto).toContain("R$ 326.697,48"); // realizado
    expect(texto).toContain("103,0%"); // atingimento
    expect(texto).toContain("Sua comissão: R$ 327,47");
    expect(texto).toContain("Indicadores");
    expect(texto).toContain("Comparações");
    expect(texto).not.toContain("NaN");
    expect(texto).not.toContain("undefined");
  });

  it("gera um nome de arquivo seguro, sem caminho", () => {
    expect(nomeDoArquivo(painel)).toBe("aurora-resumo-diego-2026-10.txt");

    const malicioso = {
      ...painel,
      perfil: { ...painel.perfil, identificador: "../../etc/passwd" },
    };

    expect(nomeDoArquivo(malicioso)).toBe("aurora-resumo-etcpasswd-2026-10.txt");
    expect(nomeDoArquivo(malicioso)).not.toContain("..");
    expect(nomeDoArquivo(malicioso)).not.toContain("/");
  });
});
