import { describe, expect, it } from "vitest";

import {
  formatarData,
  formatarInteiro,
  formatarMes,
  formatarMoeda,
  formatarPercentual,
  formatarRazao,
  formatarValor,
  formatarVariacao,
} from "@/lib/formatacao";

/**
 * A formatação do frontend espelha `backend/app/services/formatacao.py`.
 *
 * Estes testes travam a regra: se alguém mudar uma casa decimal aqui, o mesmo
 * número passaria a aparecer diferente do texto que a IA copia do contexto — e a
 * tela teria duas versões do mesmo número.
 */
describe("formatacao", () => {
  it("formata moeda com duas casas e espaço comum depois do R$", () => {
    expect(formatarMoeda(326697.48)).toBe("R$ 326.697,48");
    // `toContain(" ")` prova que não sobrou espaço não separável do Intl.
    expect(formatarMoeda(33866189.59)).toContain(" ");
    expect(formatarMoeda(33866189.59)).toBe("R$ 33.866.189,59");
  });

  it("formata percentual como fração com uma casa", () => {
    expect(formatarPercentual(0.9638)).toBe("96,4%");
    expect(formatarPercentual(1)).toBe("100,0%");
    expect(formatarPercentual(0.0223)).toBe("2,2%");
  });

  it("formata variação com sinal explícito", () => {
    expect(formatarVariacao(0.0291)).toBe("+2,9%");
    expect(formatarVariacao(-0.031)).toBe("-3,1%");
  });

  it("formata razão com duas casas e inteiro com milhar", () => {
    expect(formatarRazao(1.8845)).toBe("1,88");
    expect(formatarInteiro(108492)).toBe("108.492");
  });

  it("usa a unidade do contrato para escolher o formato", () => {
    expect(formatarValor("BRL", 312.1538)).toBe("R$ 312,15");
    expect(formatarValor("fracao", 0.3571)).toBe("35,7%");
    // P.A. é razão: nunca vira percentual.
    expect(formatarValor("razao", 1.8845)).toBe("1,88");
    expect(formatarValor("unidade", 108492)).toBe("108.492");
  });

  it("devolve travessão para valor ausente, nunca zero", () => {
    for (const unidade of ["BRL", "fracao", "razao", "unidade"] as const) {
      expect(formatarValor(unidade, null)).toBe("—");
    }
  });

  it("formata mês e data sem depender do fuso", () => {
    expect(formatarMes("2026-10")).toBe("outubro de 2026");
    expect(formatarMes("2026-11")).toBe("novembro de 2026");
    expect(formatarData("2026-11-02")).toBe("02/11/2026");
  });
});
