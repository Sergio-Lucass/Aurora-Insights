import { describe, expect, it } from "vitest";

import { baseDaDemo } from "@/lib/mocks";
import {
  descricaoDaVisao,
  descricaoDoRanking,
  descreverEscopo,
  filtrarPerfis,
  iniciais,
  perfilInicial,
  primeiroNome,
  rotuloDoPapel,
  rotuloDoRecorte,
  tituloDaVisao,
  tituloDoRanking,
} from "@/lib/perfis";

const perfis = baseDaDemo.perfis;

describe("perfis", () => {
  it("filtra por nome e por recorte, sem diferenciar acento nem caixa", () => {
    expect(filtrarPerfis(perfis, "patricia").map((p) => p.identificador)).toEqual([
      "patricia",
    ]);
    expect(filtrarPerfis(perfis, "R1").map((p) => p.identificador)).toEqual([
      "patricia",
    ]);
    expect(filtrarPerfis(perfis, "L004").map((p) => p.identificador)).toEqual([
      "diego",
    ]);
    expect(filtrarPerfis(perfis, "bianca").map((p) => p.identificador)).toEqual([
      "bianca",
    ]);
  });

  it("termo vazio devolve a lista inteira e termo sem match devolve vazio", () => {
    expect(filtrarPerfis(perfis, "   ")).toHaveLength(perfis.length);
    expect(filtrarPerfis(perfis, "inexistente")).toEqual([]);
  });

  it("descreve o escopo do vendedor sem expor o código cru", () => {
    const bianca = perfis.find((perfil) => perfil.identificador === "bianca");
    expect(bianca).toBeDefined();
    expect(descreverEscopo(bianca!)).toBe("só a própria carteira");
    expect(descreverEscopo(bianca!)).not.toContain("C0031");
  });

  it("monta iniciais para o avatar", () => {
    expect(iniciais("Marcos Albuquerque")).toBe("MA");
    expect(iniciais("Patrícia Lemos")).toBe("PL");
    expect(iniciais("Bianca")).toBe("B");
    expect(iniciais("  ")).toBe("?");
  });

  it("abre o painel no perfil pedido pela URL, quando ele existe", () => {
    expect(perfilInicial(perfis, "patricia")).toBe("patricia");
    expect(perfilInicial(perfis, "bianca")).toBe("bianca");

    // Sem pedido, ou com identificador que o servidor não autorizou, vale o
    // primeiro perfil — nunca um recorte inventado pela tela.
    expect(perfilInicial(perfis, null)).toBe(perfis[0]?.identificador);
    expect(perfilInicial(perfis, "inexistente")).toBe(perfis[0]?.identificador);
    expect(perfilInicial([], "patricia")).toBeNull();
  });

  it("encurta o nome para o rótulo de navegação", () => {
    expect(primeiroNome("Marcos Albuquerque")).toBe("Marcos");
    expect(primeiroNome("Patrícia Lemos")).toBe("Patrícia");
    expect(primeiroNome("Bianca")).toBe("Bianca");
  });

  it("traduz o papel e capitaliza papel desconhecido", () => {
    expect(rotuloDoPapel("diretoria")).toBe("Diretoria");
    expect(rotuloDoPapel("regional")).toBe("Gerência regional");
    expect(rotuloDoPapel("gerente")).toBe("Gerência de loja");
    expect(rotuloDoPapel("vendedor")).toBe("Vendedor(a)");
    expect(rotuloDoPapel("auditor")).toBe("Auditor");
  });

  it("descreve a visão e o ranking a partir do escopo do payload", () => {
    const marcos = baseDaDemo.paineis.marcos.escopo;
    expect(rotuloDoRecorte(marcos)).toBe("Rede inteira");
    expect(tituloDaVisao(marcos)).toBe("Visão executiva da rede");
    expect(descricaoDaVisao(marcos, 120)).toBe(
      "Consolidado das 120 lojas da rede.",
    );
    expect(tituloDoRanking(marcos)).toBe("Desempenho das lojas");
    expect(descricaoDoRanking(marcos, 120)).toBe(
      "120 lojas ordenadas por atingimento da meta.",
    );

    const patricia = baseDaDemo.paineis.patricia.escopo;
    expect(rotuloDoRecorte(patricia)).toBe("Regional R1");
    expect(tituloDaVisao(patricia)).toBe("Visão regional R1");
    expect(tituloDoRanking(patricia)).toBe("Lojas da regional R1");

    const diego = baseDaDemo.paineis.diego.escopo;
    expect(rotuloDoRecorte(diego)).toBe("Loja L004");
    expect(tituloDaVisao(diego)).toBe("Visão da loja L004");
    expect(descricaoDaVisao(diego, 8)).toBe(
      "A loja L004 e os 8 vendedores com meta individual.",
    );
    expect(tituloDoRanking(diego)).toBe("Time da loja");
    expect(descricaoDoRanking(diego, 8)).toBe(
      "8 vendedores com meta individual, ordenados por atingimento.",
    );

    const bianca = baseDaDemo.paineis.bianca.escopo;
    expect(rotuloDoRecorte(bianca)).toBe("Sua carteira");
    expect(tituloDaVisao(bianca)).toBe("Minha visão");
    expect(tituloDoRanking(bianca)).toBe("Sem ranking de colegas");
    expect(descricaoDoRanking(bianca, 0)).toBe(
      "Esta visão não compara pessoas.",
    );
  });
});
