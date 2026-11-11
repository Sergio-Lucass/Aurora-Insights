import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

/**
 * Testes da camada que escolhe a fonte de dados (`services/chat.ts`).
 *
 * São os testes da integração da T8, sem rede:
 *
 * - modo `exemplo`: lê o fixture capturado da API;
 * - modo `api`: chama `/api/dashboard/{perfil}` e `/api/insights` e compõe a
 *   mesma dupla que os componentes consomem;
 * - erro da API: vira `ErroDaApi` com código estável, que é o que a interface
 *   usa para mostrar o balão de erro.
 *
 * O `fetch` é substituído por um dublê — nenhuma chamada sai da máquina.
 */

function resposta(corpo: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: {
      get: (nome: string) =>
        nome.toLowerCase() === "x-request-id" ? "req-teste" : null,
    },
    json: async () => corpo,
  } as unknown as Response;
}

beforeEach(() => {
  vi.resetModules();
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe("fonte de dados: modo de exemplo", () => {
  it("lista os quatro perfis da captura", async () => {
    vi.stubEnv("NEXT_PUBLIC_USAR_MOCKS", "true");
    const { listarPerfisDisponiveis, MODO_DE_DADOS } = await import("@/services/chat");

    const { perfis } = await listarPerfisDisponiveis();

    expect(MODO_DE_DADOS).toBe("exemplo");
    expect(perfis.map((perfil) => perfil.identificador)).toEqual([
      "marcos",
      "patricia",
      "diego",
      "bianca",
    ]);
    expect(perfis.map((perfil) => perfil.escopo)).toEqual([
      "rede",
      "R1",
      "L004",
      "C0031",
    ]);
    // O seletor precisa do tipo do escopo: `C0031` sozinho não é legível.
    expect(perfis.map((perfil) => perfil.escopo_tipo)).toEqual([
      "rede",
      "regional",
      "loja",
      "vendedor",
    ]);
  });

  it("a vendedora recebe só os próprios números no exemplo", async () => {
    vi.stubEnv("NEXT_PUBLIC_USAR_MOCKS", "true");
    const { gerarResumoDoPerfil } = await import("@/services/chat");
    vi.useFakeTimers();

    const promessa = gerarResumoDoPerfil("bianca");
    await vi.advanceTimersByTimeAsync(500);
    const { painel } = await promessa;

    expect(painel.escopo.tipo).toBe("vendedor");
    expect(painel.ranking).toHaveLength(0);
    expect(painel.comissao_propria).toBeCloseTo(1675.71, 2);
    expect(painel.data_limite).toBe("2026-11-01");

    const valorVendido = painel.indicadores.find((item) => item.chave === "valor_vendido");
    expect(valorVendido?.valor).toBeCloseTo(45856.89, 2);
    expect(JSON.stringify(painel)).not.toContain("C0034");
  });

  it("devolve painel e resumo do período com os números da base", async () => {
    vi.stubEnv("NEXT_PUBLIC_USAR_MOCKS", "true");
    const { gerarResumoDoPerfil } = await import("@/services/chat");
    vi.useFakeTimers();

    const promessa = gerarResumoDoPerfil("diego");
    await vi.advanceTimersByTimeAsync(500);
    const { painel, insights } = await promessa;

    expect(painel.escopo.tipo).toBe("loja");
    expect(painel.indicadores).toHaveLength(9);

    const valorVendido = painel.indicadores.find((item) => item.chave === "valor_vendido");
    expect(valorVendido?.valor).toBeCloseTo(326697.48, 2);
    expect(insights.perfil).toBe("diego");
    expect(insights.resumo.length).toBeGreaterThan(20);
    expect(painel.data_limite).toBe("2026-11-01");
  });

  it("separa painel e resumo no modo de exemplo", async () => {
    vi.stubEnv("NEXT_PUBLIC_USAR_MOCKS", "true");
    const { obterPainelDoPerfil, obterResumoDoPerfil } = await import(
      "@/services/chat"
    );
    vi.useFakeTimers();

    const painelPromessa = obterPainelDoPerfil("patricia");
    const resumoPromessa = obterResumoDoPerfil("patricia");
    await vi.advanceTimersByTimeAsync(500);

    const painel = await painelPromessa;
    const resumo = await resumoPromessa;

    expect(painel.escopo.tipo).toBe("regional");
    expect(painel.ranking).toHaveLength(20);
    expect(resumo.perfil).toBe("patricia");
  });

  it("avisa que a resposta de pergunta livre é de exemplo", async () => {
    vi.stubEnv("NEXT_PUBLIC_USAR_MOCKS", "true");
    const { gerarResumoDoPerfil } = await import("@/services/chat");
    vi.useFakeTimers();

    const promessa = gerarResumoDoPerfil("marcos", "como foi ontem?");
    await vi.advanceTimersByTimeAsync(500);
    const { insights } = await promessa;

    expect(insights.aviso).toMatch(/exemplo/i);
  });

  it("informa a procedência da base para o rodapé", async () => {
    vi.stubEnv("NEXT_PUBLIC_USAR_MOCKS", "true");
    const { obterEstadoDaBase } = await import("@/services/chat");

    const estado = await obterEstadoDaBase();

    expect(estado.modo).toBe("exemplo");
    expect(estado.hashBase).toBe("764cecbb43850f1e");
    expect(estado.validacao?.erros).toBe(0);
  });
});

describe("fonte de dados: modo api", () => {
  it("compõe painel e insights das duas rotas", async () => {
    vi.stubEnv("NEXT_PUBLIC_USAR_MOCKS", "false");
    const { baseDaDemo } = await import("@/lib/mocks");
    const urls: string[] = [];

    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        urls.push(String(url));
        if (String(url).includes("/api/dashboard/diego")) {
          return resposta(baseDaDemo.paineis.diego);
        }
        if (String(url).includes("/api/insights")) {
          return resposta(baseDaDemo.insights.diego);
        }
        return resposta({ detail: "não encontrado" }, 404);
      }),
    );

    const { gerarResumoDoPerfil, MODO_DE_DADOS } = await import("@/services/chat");
    const { painel, insights } = await gerarResumoDoPerfil("diego", "e a comissão?");

    expect(MODO_DE_DADOS).toBe("api");
    expect(urls.some((url) => url.includes("/api/dashboard/diego"))).toBe(true);
    expect(urls.some((url) => url.includes("/api/insights"))).toBe(true);
    expect(painel.escopo.valor).toBe("L004");
    expect(insights.perfil).toBe("diego");
  });

  it("passa mês e pergunta para as rotas separadas", async () => {
    vi.stubEnv("NEXT_PUBLIC_USAR_MOCKS", "false");
    const { baseDaDemo } = await import("@/lib/mocks");
    const urls: string[] = [];
    const corpos: (string | undefined)[] = [];

    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        urls.push(String(url));
        corpos.push(init?.body as string | undefined);
        if (String(url).includes("/api/dashboard/diego")) {
          return resposta(baseDaDemo.paineis.diego);
        }
        if (String(url).includes("/api/insights")) {
          return resposta(baseDaDemo.insights.diego);
        }
        return resposta({ detail: "não encontrado" }, 404);
      }),
    );

    const { obterPainelDoPerfil, obterResumoDoPerfil } = await import(
      "@/services/chat"
    );
    const painel = await obterPainelDoPerfil("diego", "2026-11");
    const resumo = await obterResumoDoPerfil(
      "diego",
      "minha comissão",
      "2026-11",
    );

    expect(painel.escopo.valor).toBe("L004");
    expect(resumo.perfil).toBe("diego");
    expect(
      urls.some((url) =>
        url.includes("/api/dashboard/diego?mes=2026-11"),
      ),
    ).toBe(true);

    const corpo =
      corpos.find((item) => item?.includes('"perfil":"diego"')) ?? "";
    expect(corpo).toContain('"pergunta":"minha comissão"');
    expect(corpo).toContain('"mes":"2026-11"');
  });

  it("lê o estado da base do /api/health", async () => {
    vi.stubEnv("NEXT_PUBLIC_USAR_MOCKS", "false");
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        resposta({
          situacao: "ok",
          data_referencia: "2026-11-02",
          data_limite: "2026-11-01",
          diretorio_encontrado: true,
          dados_carregados: true,
          hash_base: "764cecbb43850f1e",
          contagens: { lojas: 120 },
          validacao: { erros: 0, avisos: 0, observacoes: 7 },
        }),
      ),
    );

    const { obterEstadoDaBase } = await import("@/services/chat");
    const estado = await obterEstadoDaBase();

    expect(estado.modo).toBe("api");
    expect(estado.dataReferencia).toBe("2026-11-02");
    expect(estado.validacao).toEqual({ erros: 0, avisos: 0, observacoes: 7 });
  });

  it("transforma erro da API em ErroDaApi com código estável", async () => {
    vi.stubEnv("NEXT_PUBLIC_USAR_MOCKS", "false");
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        resposta(
          {
            detail: "perfil desconhecido: 'bianca'.",
            codigo: "PERFIL_DESCONHECIDO",
            requisicao_id: "abc123",
          },
          404,
        ),
      ),
    );

    const { gerarResumoDoPerfil } = await import("@/services/chat");

    // `matchObject` compara o formato do erro, não a identidade da classe: os
    // módulos são recarregados a cada teste.
    await expect(gerarResumoDoPerfil("bianca")).rejects.toMatchObject({
      name: "ErroDaApi",
      status: 404,
      codigo: "PERFIL_DESCONHECIDO",
      requisicaoId: "abc123",
    });
  });
});
