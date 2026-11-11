import { consultarSaude, listarPerfis, obterDashboard, pedirInsights } from "./api";
import type {
  DashboardResposta,
  InsightsResposta,
  ListaPerfisResposta,
} from "@/types/api";
import type { EstadoDaBase } from "@/types/chat";

/**
 * Fonte de dados do Aurora Insights — um único lugar decide de onde vem o número.
 *
 * Existem dois modos:
 *
 * - `api` (padrão): chama a API de verdade (`/api/profiles`,
 *   `/api/dashboard/{perfil}`, `/api/insights` e `/api/health`). É o modo da
 *   demonstração: número calculado no backend, texto da IA.
 * - `exemplo`: lê `lib/mocks/base-da-demo.json`, capturado da API real. Serve
 *   para revisar a interface sem backend no ar e sem gastar cota da DeepSeek,
 *   ligado por `NEXT_PUBLIC_USAR_MOCKS=true`.
 *
 * A troca é uma variável de ambiente porque os dois modos expõem exatamente o
 * mesmo contrato (`DashboardResposta` / `InsightsResposta`). Componente nenhum
 * sabe qual está ativo.
 *
 * No painel web as duas chamadas são independentes:
 *
 * - `obterPainelDoPerfil` traz os números e libera a tela;
 * - `obterResumoDoPerfil` traz o texto e pode falhar sem derrubar o painel.
 *
 * `gerarResumoDoPerfil` continua existindo para a rota de conversa, onde a
 * resposta única faz sentido.
 */

const USAR_DADOS_DE_EXEMPLO = process.env.NEXT_PUBLIC_USAR_MOCKS === "true";

export const MODO_DE_DADOS: "exemplo" | "api" = USAR_DADOS_DE_EXEMPLO
  ? "exemplo"
  : "api";

/**
 * Carrega o fixture só quando o modo de exemplo está ligado.
 *
 * O `import()` dinâmico é deliberado: o arquivo tem ~79 KB e, num `import`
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
 * Sem isso, o card responderia "como foi ontem?" com o fechamento de outubro e
 * a tela estaria mentindo sobre o que sabe. O aviso é visível no card.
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
 * Espera curta no modo de exemplo.
 *
 * Serve para o estado de carregamento ser visível na revisão — com o fixture em
 * memória, a resposta seria instantânea e o esqueleto nunca apareceria. Não
 * existe no modo `api`, onde a latência é real.
 */
function esperar(ms: number): Promise<void> {
  return new Promise((resolver) => setTimeout(resolver, ms));
}

/**
 * Painel calculado do perfil. Não chama a IA.
 *
 * É a chamada que libera a tela: KPIs, meta, ranking, comparações e alertas
 * saem daqui. O texto é buscado separadamente por `obterResumoDoPerfil`.
 */
export async function obterPainelDoPerfil(
  perfil: string,
  mes?: string | null,
): Promise<DashboardResposta> {
  if (USAR_DADOS_DE_EXEMPLO) {
    await esperar(200);
    const base = await carregarFixture();
    const painel = base.paineis[perfil];
    if (!painel) {
      throw new Error(`Sem dados de exemplo para o perfil "${perfil}".`);
    }
    return painel;
  }

  return obterDashboard(perfil, mes ?? undefined);
}

/**
 * Texto que explica os números do perfil.
 *
 * Pode levar segundos (DeepSeek) e pode falhar sem afetar o painel. No modo de
 * exemplo, uma pergunta livre recebe o aviso de que a resposta é a captura.
 */
export async function obterResumoDoPerfil(
  perfil: string,
  pergunta?: string | null,
  mes?: string | null,
): Promise<InsightsResposta> {
  if (USAR_DADOS_DE_EXEMPLO) {
    await esperar(350);
    const base = await carregarFixture();
    const insights = base.insights[perfil];
    if (!insights) {
      throw new Error(`Sem resumo de exemplo para o perfil "${perfil}".`);
    }
    return pergunta ? { ...insights, aviso: AVISO_DE_EXEMPLO } : insights;
  }

  return pedirInsights({ perfil, pergunta: pergunta ?? null, mes: mes ?? null });
}

/**
 * Resumo completo usado pela rota de conversa.
 *
 * Mantém o contrato antigo (painel + insights) sem duplicar a lógica dos dois
 * carregamentos. No painel web, prefira as funções separadas.
 */
export async function gerarResumoDoPerfil(
  perfil: string,
  pergunta?: string | null,
): Promise<ResumoDoPerfil> {
  const [painel, insights] = await Promise.all([
    obterPainelDoPerfil(perfil),
    obterResumoDoPerfil(perfil, pergunta),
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
      dataLimite: base.data_limite,
      validacao: base.validacao,
    };
  }

  const saude = await consultarSaude();
  return {
    modo: "api",
    hashBase: saude.hash_base,
    dataReferencia: saude.data_referencia,
    dataLimite: saude.data_limite,
    validacao: saude.validacao,
  };
}
