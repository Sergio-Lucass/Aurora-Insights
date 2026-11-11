import { consultarSaude, listarPerfis, obterDashboard, pedirInsights } from "./api";
import { baseDaDemo } from "@/lib/mocks";
import type { DashboardResposta, InsightsResposta, ListaPerfisResposta } from "@/types/api";
import type { EstadoDaBase } from "@/types/chat";

/**
 * Fonte de dados do simulador — um único lugar decide de onde vem o número.
 *
 * Existem dois modos:
 *
 * - `exemplo` (padrão): lê `lib/mocks/base-da-demo.json`, capturado da API real.
 *   É o modo da T7: a interface pode ser revisada no VS Code sem backend no ar e
 *   sem gastar cota da DeepSeek.
 * - `api`: chama a API de verdade (`/api/profiles`, `/api/dashboard/{perfil}`,
 *   `/api/insights` e `/api/health`). É o modo da T8, ligado por
 *   `NEXT_PUBLIC_USAR_MOCKS=false`.
 *
 * Por que essa camada existe: a T8 não deve reescrever componente nenhum. Ela
 * troca a variável de ambiente e a interface passa a falar com o servidor, com o
 * mesmo contrato (`DashboardResposta` / `InsightsResposta`) e os mesmos estados
 * de carregamento e erro.
 */

const USAR_DADOS_DE_EXEMPLO = process.env.NEXT_PUBLIC_USAR_MOCKS !== "false";

export const MODO_DE_DADOS: "exemplo" | "api" = USAR_DADOS_DE_EXEMPLO
  ? "exemplo"
  : "api";

/**
 * Aviso que acompanha toda resposta de exemplo com pergunta livre.
 *
 * Sem isso, o balão responderia "como foi ontem?" com o fechamento de outubro e
 * a tela estaria mentindo sobre o que sabe. O aviso é visível no balão.
 */
const AVISO_DE_EXEMPLO =
  "Resposta de exemplo: nesta etapa a interface usa dados capturados da API. " +
  "A pergunta livre será enviada ao endpoint de insights na T8.";

export interface ResumoDoPerfil {
  painel: DashboardResposta;
  insights: InsightsResposta;
}

/** Perfis disponíveis na demo (lista fechada, resolvida pelo servidor). */
export async function listarPerfisDisponiveis(): Promise<ListaPerfisResposta> {
  if (USAR_DADOS_DE_EXEMPLO) {
    return { perfis: baseDaDemo.perfis };
  }
  return listarPerfis();
}

/**
 * Resumo do perfil: o painel calculado + o texto que explica os números.
 *
 * Nos dois modos a interface recebe a mesma dupla. O que muda é apenas quem
 * calculou e quem escreveu.
 */
export async function gerarResumoDoPerfil(
  perfil: string,
  pergunta?: string | null,
): Promise<ResumoDoPerfil> {
  if (USAR_DADOS_DE_EXEMPLO) {
    return resumoDeExemplo(perfil, pergunta);
  }

  const painel = await obterDashboard(perfil);
  const insights = await pedirInsights({ perfil, pergunta: pergunta ?? null });
  return { painel, insights };
}

/** Estado da base para o rodapé: modo, hash e resumo da validação. */
export async function obterEstadoDaBase(): Promise<EstadoDaBase> {
  if (USAR_DADOS_DE_EXEMPLO) {
    return {
      modo: "exemplo",
      hashBase: baseDaDemo.hash_base,
      dataReferencia: baseDaDemo.data_referencia,
      validacao: baseDaDemo.validacao,
    };
  }

  const saude = await consultarSaude();
  return {
    modo: "api",
    hashBase: saude.hash_base,
    dataReferencia: saude.data_referencia,
    validacao: saude.validacao,
  };
}

/**
 * Espera curta no modo de exemplo.
 *
 * Serve para o estado de carregamento ser visível na revisão — com o fixture em
 * memória, a resposta seria instantânea e o balão de digitação nunca apareceria.
 * Não existe no modo `api`, onde a latência é real (a IA pode levar segundos).
 */
function esperar(ms: number): Promise<void> {
  return new Promise((resolver) => setTimeout(resolver, ms));
}

async function resumoDeExemplo(
  perfil: string,
  pergunta?: string | null,
): Promise<ResumoDoPerfil> {
  await esperar(350);

  const painel = baseDaDemo.paineis[perfil];
  const insights = baseDaDemo.insights[perfil];

  if (!painel || !insights) {
    throw new Error(`Sem dados de exemplo para o perfil "${perfil}".`);
  }

  // Pergunta livre: o fixture não tem resposta para cada pergunta possível, e
  // inventar uma seria pior do que declarar a limitação.
  if (pergunta) {
    return {
      painel,
      insights: { ...insights, aviso: AVISO_DE_EXEMPLO },
    };
  }

  return { painel, insights };
}
