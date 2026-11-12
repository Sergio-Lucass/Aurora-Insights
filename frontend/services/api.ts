import type {
  DashboardResposta,
  InsightsResposta,
  ListaPerfisResposta,
  PedidoInsights,
  RespostaErro,
  SaudeResposta,
  ErroDeCampo,
} from "@/types/api";

/**
 * Cliente HTTP da API do Aurora Insights.
 *
 * Responsabilidades deste arquivo, e de nenhum outro no frontend:
 *
 * - montar a URL a partir de `NEXT_PUBLIC_API_URL` (padrão `localhost:8000`);
 * - impor tempo limite (o backend pode levar ~15 s esperando a DeepSeek);
 * - transformar qualquer falha em um dos três erros tipados abaixo, para a
 *   interface não precisar inspecionar `TypeError` nem `DOMException`;
 * - devolver o contrato de `types/api.ts` já tipado.
 *
 * A chave da DeepSeek nunca passa por aqui: ela existe só no backend.
 */

/** URL base, sem barra final (evita `//api/health`). */
export const URL_DA_API = (
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"
).replace(/\/+$/, "");

/**
 * O backend espera até 15 s na DeepSeek antes de cair no fallback; o cliente
 * precisa esperar mais do que isso, senão desiste antes da resposta chegar.
 */
export const TEMPO_LIMITE_PADRAO_MS = 20_000;

/** Falha de transporte (API fora do ar, DNS, CORS). */
export class ErroDeRede extends Error {
  constructor(mensagem = "Não foi possível falar com a API. Ela está no ar?") {
    super(mensagem);
    this.name = "ErroDeRede";
  }
}

/** A API não respondeu dentro do tempo limite do cliente. */
export class ErroDeTempoLimite extends Error {
  constructor(mensagem = "A API demorou demais para responder.") {
    super(mensagem);
    this.name = "ErroDeTempoLimite";
  }
}

/** A API respondeu com erro previsto (400, 404, 422, 500…). */
export class ErroDaApi extends Error {
  readonly status: number;
  /** Código estável do backend (`PERFIL_DESCONHECIDO`, `MES_FORA_DA_BASE`…). */
  readonly codigo: string;
  readonly requisicaoId: string | null;
  /** Problemas por campo, quando for 422. */
  readonly campos: ErroDeCampo[] | null;

  constructor(
    status: number,
    codigo: string,
    mensagem: string,
    requisicaoId: string | null,
    campos: ErroDeCampo[] | null,
  ) {
    super(mensagem);
    this.name = "ErroDaApi";
    this.status = status;
    this.codigo = codigo;
    this.requisicaoId = requisicaoId;
    this.campos = campos;
  }
}

/** Mensagem pronta para exibir ao usuário, com o id da requisição quando houver. */
export function mensagemDeErro(erro: unknown): string {
  if (erro instanceof ErroDaApi) {
    const base = erro.message;
    return erro.requisicaoId ? `${base} (requisição ${erro.requisicaoId})` : base;
  }
  if (erro instanceof ErroDeTempoLimite || erro instanceof ErroDeRede) {
    return erro.message;
  }
  if (erro instanceof Error && erro.message) {
    return erro.message;
  }
  return "Erro inesperado.";
}

interface OpcoesDeRequisicao {
  metodo?: "GET" | "POST";
  corpo?: unknown;
  tempoLimiteMs?: number;
}

async function requisitar<T>(
  caminho: string,
  opcoes: OpcoesDeRequisicao = {},
): Promise<T> {
  const { metodo = "GET", corpo, tempoLimiteMs = TEMPO_LIMITE_PADRAO_MS } = opcoes;
  const controlador = new AbortController();
  const temporizador = setTimeout(() => controlador.abort(), tempoLimiteMs);

  try {
    let resposta: Response;

    try {
      resposta = await fetch(`${URL_DA_API}${caminho}`, {
        method: metodo,
        headers: corpo === undefined ? undefined : { "Content-Type": "application/json" },
        body: corpo === undefined ? undefined : JSON.stringify(corpo),
        signal: controlador.signal,
        // A base é fixa por execução, mas o hash e a validação precisam ser
        // sempre os do processo atual: nada de cache do navegador.
        cache: "no-store",
      });
    } catch (erro) {
      if (erro instanceof DOMException && erro.name === "AbortError") {
        throw new ErroDeTempoLimite(
          `A API não respondeu em ${Math.round(tempoLimiteMs / 1000)} s.`,
        );
      }
      // `fetch` só rejeita por falha de transporte; status de erro vira resposta.
      throw new ErroDeRede();
    }

    if (!resposta.ok) {
      throw await _erroDaResposta(resposta);
    }

    if (resposta.status === 204) {
      return undefined as T;
    }
    return (await resposta.json()) as T;
  } finally {
    // Sempre limpa: um timer pendente manteria o AbortController vivo.
    clearTimeout(temporizador);
  }
}

async function _erroDaResposta(resposta: Response): Promise<ErroDaApi> {
  const identificador = resposta.headers.get("X-Request-ID");
  let corpo: Partial<RespostaErro> = {};

  try {
    corpo = (await resposta.json()) as Partial<RespostaErro>;
  } catch {
    // Resposta de erro sem JSON (proxy, 502 do host): o status já basta.
  }

  const detail = corpo.detail;
  const campos = Array.isArray(detail) ? (detail as ErroDeCampo[]) : null;
  const mensagem =
    typeof detail === "string" && detail.trim()
      ? detail
      : campos && campos.length > 0
        ? `Pedido inválido: ${campos.map((campo) => campo.msg).join("; ")}`
        : `A API respondeu HTTP ${resposta.status}.`;

  return new ErroDaApi(
    resposta.status,
    corpo.codigo ?? "ERRO_HTTP",
    mensagem,
    corpo.requisicao_id ?? identificador,
    campos,
  );
}

/** `GET /api/health` — estado do processo, hash da base e resumo da validação. */
export function consultarSaude(): Promise<SaudeResposta> {
  return requisitar<SaudeResposta>("/api/health");
}

/** `GET /api/profiles` — os quatro perfis da demo, com escopo resolvido. */
export function listarPerfis(): Promise<ListaPerfisResposta> {
  return requisitar<ListaPerfisResposta>("/api/profiles");
}

/**
 * `GET /api/dashboard/{perfil}`.
 *
 * Sem `mes`, o backend responde com o último mês completo (outubro). Novembro
 * vem sempre com `periodo.parcial = true`.
 */
export function obterDashboard(
  perfil: string,
  mes?: string,
): Promise<DashboardResposta> {
  const parametros = new URLSearchParams();
  if (mes) parametros.set("mes", mes);
  const consulta = parametros.toString();

  return requisitar<DashboardResposta>(
    `/api/dashboard/${encodeURIComponent(perfil)}${consulta ? `?${consulta}` : ""}`,
  );
}

/**
 * `POST /api/insights` — resumo do perfil em linguagem natural.
 *
 * O tempo limite padrão vale aqui mais do que nas outras rotas: é a única que
 * pode esperar a DeepSeek.
 */
export function pedirInsights(pedido: PedidoInsights): Promise<InsightsResposta> {
  return requisitar<InsightsResposta>("/api/insights", {
    metodo: "POST",
    corpo: pedido,
  });
}
