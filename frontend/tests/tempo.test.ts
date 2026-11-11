import { afterEach, describe, expect, it, vi } from "vitest";

import { formatarHorario, horarioDaMensagem, inicioDaDemo } from "@/lib/tempo";

/**
 * O relógio da demo é fixo de propósito: a mesma cena precisa mostrar 09:00 em
 * qualquer máquina, e a data vem do backend (`data_referencia`), não do
 * navegador.
 */
describe("tempo da demo", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("começa às 09:00 da data de referência", () => {
    const inicio = inicioDaDemo("2026-11-02");
    expect(inicio.getFullYear()).toBe(2026);
    expect(inicio.getMonth()).toBe(10); // novembro, base zero
    expect(inicio.getDate()).toBe(2);
    expect(inicio.getHours()).toBe(9);
    expect(inicio.getMinutes()).toBe(0);
  });

  it("avança um minuto por mensagem", () => {
    const inicio = inicioDaDemo("2026-11-02");
    expect(formatarHorario(horarioDaMensagem(inicio, 0))).toBe("09:00");
    expect(formatarHorario(horarioDaMensagem(inicio, 3))).toBe("09:03");
  });

  it("não usa o relógio da máquina", () => {
    // 2030 é muito depois do cenário: se o código lesse `new Date()`, o teste
    // pegaria o ano errado.
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2030, 0, 1, 15, 30));

    const inicio = inicioDaDemo("2026-11-02");
    expect(inicio.getFullYear()).toBe(2026);
    expect(formatarHorario(horarioDaMensagem(inicio, 0))).toBe("09:00");
  });
});
