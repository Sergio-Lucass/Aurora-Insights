import { describe, expect, it } from "vitest";

/**
 * Teste de integração com a API rodando de verdade.
 *
 * Fica **desligado** no `npm test` normal: sem `AURORA_API_URL` o bloco é
 * pulado, então a suíte não depende de backend no ar nem gasta cota da DeepSeek.
 *
 * Para rodar (com o backend em execução):
 *
 * ```bash
 * cd backend && ./.venv/Scripts/python -m uvicorn app.main:app --port 8000
 * cd frontend && AURORA_API_URL=http://127.0.0.1:8000 npx vitest run tests/integracao-api.test.ts
 * ```
 *
 * O que ele prova é o que a interface consome na T8: a lista de perfis, o
 * contrato do dashboard, o resumo gerado (IA ou fallback) e as recusas de
 * escopo. Não substitui abrir a tela no navegador; prova o contrato por baixo
 * dela.
 */

const URL_BASE = process.env.AURORA_API_URL?.replace(/\/+$/, "");
const descrever = URL_BASE ? describe : describe.skip;

async function obter<T>(caminho: string): Promise<T> {
  const resposta = await fetch(`${URL_BASE}${caminho}`);
  expect(resposta.ok).toBe(true);
  return (await resposta.json()) as T;
}

descrever("API real", () => {
  it("lista os três perfis com escopo resolvido", async () => {
    const corpo = await obter<{
      perfis: { identificador: string; escopo: string; papel: string }[];
    }>("/api/profiles");

    expect(corpo.perfis.map((perfil) => perfil.identificador)).toEqual([
      "marcos",
      "patricia",
      "diego",
    ]);
    expect(corpo.perfis.map((perfil) => perfil.escopo)).toEqual(["rede", "R1", "L004"]);
  }, 30_000);

  it("serve o dashboard do mês fechado com o contrato completo", async () => {
    for (const perfil of ["marcos", "patricia", "diego"]) {
      const painel = await obter<{
        periodo: { mes: string; parcial: boolean };
        escopo: { tipo: string; quantidade_lojas: number };
        indicadores: { chave: string; unidade: string; valor: number | null }[];
        meta: { valor: number | null; atingimento: number | null };
        ranking: unknown[];
        meta_info: string[];
      }>(`/api/dashboard/${perfil}`);

      expect(painel.periodo.mes).toBe("2026-10");
      expect(painel.periodo.parcial).toBe(false);
      expect(painel.indicadores).toHaveLength(9);
      expect(painel.meta.valor).toBeGreaterThan(0);
      expect(painel.ranking.length).toBeGreaterThan(0);
      expect(painel.meta_info.length).toBeGreaterThan(0);
    }
  }, 30_000);

  it("gera o resumo dos três perfis (IA ou fallback, sempre com contrato)", async () => {
    for (const perfil of ["marcos", "patricia", "diego"]) {
      const resposta = await fetch(`${URL_BASE}/api/insights`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ perfil }),
      });

      expect(resposta.status).toBe(200);
      const corpo = (await resposta.json()) as {
        perfil: string;
        origem: "ia" | "fallback";
        resumo: string;
        destaques_positivos: string[];
        pontos_de_atencao: string[];
        recomendacoes: string[];
        numeros_citados: string[];
        aviso: string | null;
      };

      expect(corpo.perfil).toBe(perfil);
      expect(["ia", "fallback"]).toContain(corpo.origem);
      expect(corpo.resumo.length).toBeGreaterThan(20);
      expect(corpo.resumo).not.toContain("undefined");
      // Quando a origem é `fallback`, o payload diz por que degradou.
      if (corpo.origem === "fallback") {
        expect(corpo.aviso).toBeTruthy();
      }
    }
  }, 120_000);

  it("recusa perfil fora do mapa com código estável", async () => {
    const resposta = await fetch(`${URL_BASE}/api/dashboard/bianca`);
    expect(resposta.status).toBe(404);

    const corpo = (await resposta.json()) as { codigo: string; requisicao_id: string | null };
    expect(corpo.codigo).toBe("PERFIL_DESCONHECIDO");
    expect(corpo.requisicao_id).toBeTruthy();
  }, 30_000);

  it("recusa mês fora da base", async () => {
    const resposta = await fetch(`${URL_BASE}/api/dashboard/diego?mes=2026-12`);
    expect(resposta.status).toBe(400);

    const corpo = (await resposta.json()) as { codigo: string };
    expect(corpo.codigo).toBe("MES_FORA_DA_BASE");
  }, 30_000);

  it("libera CORS para a origem do frontend", async () => {
    const resposta = await fetch(`${URL_BASE}/api/health`, {
      headers: { Origin: "http://localhost:3000" },
    });

    expect(resposta.status).toBe(200);
    expect(resposta.headers.get("access-control-allow-origin")).toBe(
      "http://localhost:3000",
    );
    expect(resposta.headers.get("x-request-id")).toBeTruthy();
  }, 30_000);
});
