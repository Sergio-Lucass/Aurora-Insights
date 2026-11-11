import { consultarSaude, listarPerfis, obterDashboard, pedirInsights } from "./api";
import type { DashboardResposta, InsightsResposta, ListaPerfisResposta } from "@/types/api";
import type { EstadoDaBase } from "@/types/chat";

/**
 * Fonte de dados do simulador — um único lugar decide de onde vem o número.
 *
 * Existem dois modos:
 *
 * - `api` (padrão a partir da T8): chama a API de verdade (`/api/profiles`,
 *   `/api/dashboard/{perfil}`, `/api/insights` e `/api/health`). É o modo da
 *   demonstração: número calculado no backend, texto da IA.
 * - `exemplo`: lê `lib/mocks/base-da-demo.json`, capturado da API real. Serve
 *   para revisar a interface sem backend no ar e sem gastar cota da DeepSeek,
 *   ligado por `NEXT_PUBLIC_USAR_MOCKS=true`.
 *
 * A troca é uma variável de ambiente porque os dois modos expõem exatamente o
 * mesmo contrato (`DashboardResposta` / `InsightsResposta`). Componente nenhum
 * sabe qual está ativo.
 */

const USAR_DADOS_DE_EXEMPLO = process.env.NEXT_PUBLIC_USAR_MOCKS === "true";

export const MODO_DE_DADOS: "exemplo" | "api" = USAR_DADOS_DE_EXEMPLO
  ? "exemplo"
  : "api";

/**
 * Carrega o fixture só quando o modo de exemplo está ligado.
 *
 * O `import()` dinâmico é deliberado: o arquivo tem ~72 KB e, num `import`
 * estático, ele entraria no bundle de quem usa a API de verdade — peso morto na
 * demo. Assim ele vira um chunk carregado sob demanda.
 */
async function carregarFixture() {
  const { baseDaDemo } = await import("@/lib/mocks");
  return baseDaDemo;
}

/**
 * Aviso que acompanha toda resposta de exemplo com pergunta livre.
 *
 * Sem isso, o balão responderia "como foi ontem?" com o fechamento de outubro e
 * a tela estaria mentindo sobre o que sabe. O aviso é visível no balão.
 */
const AVISO_DE_EXEMPLO =
  "Resposta de exemplo: nesta etapa a interface usa dados capturados da API. " +
  "Perguntas livres são respondidas pela IA quando o modo é `api`.";

export interface ResumoDoPerfil {
  painel: DashboardResposta;
  insights: InsightsResposta;
}

/** Perfis disponíveis na demo (lista fechada, resolvida pelo servidor). */
export async function listarPerfisDisponiveis(): Promise<ListaPerfisResposta> {
  if (USAR_DADOS_DE_EXEMPLO) {
    const base = await carregarFixture();
    return { perfis: base.perfis };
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

  // As duas chamadas são independentes. Em paralelo, a espera é a da mais lenta
  // (a IA pode levar segundos), e não a soma do painel com o resumo.
  const [painel, insights] = await Promise.all([
    obterDashboard(perfil),
    pedirInsights({ perfil, pergunta: pergunta ?? null }),
  ]);
  return { painel, insights };
}

/** Estado da base para o rodapé: modo, hash e resumo da validação. */
export async function obterEstadoDaBase(): Promise<EstadoDaBase> {
  if (USAR_DADOS_DE_EXEMPLO) {
    const base = await carregarFixture();
    return {
      modo: "exemplo",
      hashBase: base.hash_base,
      dataReferencia: base.data_referencia,
      validacao: base.validacao,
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

  const base = await carregarFixture();
  const painel = base.paineis[perfil];
  const insights = base.insights[perfil];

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
