/**
 * Contrato da API, espelhado do backend.
 *
 * Esta é a duplicação explícita prevista no planejamento: `app/schemas/*.py` é a
 * fonte, e estes tipos são a cópia tipada para o cliente. Preferimos isso a
 * gerar código a partir do OpenAPI agora — o contrato tem 10 estruturas e muda
 * pouco; um gerador adicionaria build, versão e um passo a mais para a demo.
 *
 * Regras que vêm do backend e valem aqui:
 *
 * - dinheiro em reais com 2 casas; proporção como fração (`0.9638` = 96,38%);
 * - `null` significa "não existe para este recorte", nunca zero;
 * - `unidade` diz como formatar: `BRL`, `unidade`, `razao` ou `fracao`.
 */

/** Como interpretar `IndicadorResposta.valor` na hora de exibir. */
export type UnidadeIndicador = "BRL" | "unidade" | "razao" | "fracao";

/** Recorte autorizado pelo servidor para um perfil. */
export type TipoEscopo = "rede" | "regional" | "lojas" | "loja" | "vendedor";

/** De onde veio o texto do resumo. */
export type OrigemDoResumo = "ia" | "fallback";

export interface ResumoValidacao {
  erros: number;
  avisos: number;
  observacoes: number;
}

/** `GET /api/health` */
export interface SaudeResposta {
  situacao: "ok" | "degradada";
  data_referencia: string;
  data_limite: string;
  diretorio_encontrado: boolean;
  dados_carregados: boolean;
  hash_base: string | null;
  contagens: Record<string, number>;
  validacao: ResumoValidacao | null;
}

export interface PerfilResposta {
  identificador: string;
  usuario_id: string;
  nome: string;
  papel: string;
  escopo: string;
  /** Tipo do escopo: o valor cru de `escopo` é `C0031` na visão do vendedor. */
  escopo_tipo: TipoEscopo;
  vendedor_id: string | null;
}

/** `GET /api/profiles` */
export interface ListaPerfisResposta {
  perfis: PerfilResposta[];
}

export interface EscopoResposta {
  tipo: TipoEscopo;
  valor: string;
  quantidade_lojas: number;
}

export interface PeriodoResposta {
  mes: string;
  inicio: string;
  fim: string;
  dias_com_dados: number;
  dias_no_mes: number;
  /** `true` = mês aberto na base; não ler o atingimento como fechado. */
  parcial: boolean;
}

export interface IndicadorResposta {
  chave: string;
  rotulo: string;
  valor: number | null;
  unidade: UnidadeIndicador;
  /** Fórmula do dicionário de dados, para exibir a origem do número. */
  formula: string;
}

export interface MetaResposta {
  valor: number | null;
  atingimento: number | null;
  observacao: string;
}

export interface ComparacaoResposta {
  /** `semana`, `domingo` ou `ano_anterior`. */
  nome: string;
  periodo_atual: string;
  periodo_anterior: string;
  valor_atual: number | null;
  valor_anterior: number | null;
  variacao: number | null;
  observacao: string;
}

export interface RankingResposta {
  posicao: number;
  tipo: "loja" | "vendedor";
  referencia: string;
  nome: string;
  valor_vendido: number;
  meta_valor: number | null;
  atingimento: number | null;
  dias_com_dados: number;
  dias_escalados: number | null;
}

export interface DestaqueResposta {
  tipo: "positivo" | "atencao";
  titulo: string;
  descricao: string;
  referencia: string;
}

export interface AlertaResposta {
  /** `mes_parcial` ou `abaixo_da_meta`. */
  tipo: string;
  mensagem: string;
  referencia: string | null;
  falta_para_meta: number | null;
}

/** `GET /api/dashboard/{perfil}` */
export interface DashboardResposta {
  perfil: PerfilResposta;
  escopo: EscopoResposta;
  data_referencia: string;
  /** Último dia com venda na base ("hoje" é a data de referência). */
  data_limite: string;
  periodo: PeriodoResposta;
  indicadores: IndicadorResposta[];
  meta: MetaResposta;
  /** Comissão do próprio perfil; `null` para quem não vende. */
  comissao_propria: number | null;
  comparacoes: ComparacaoResposta[];
  ranking: RankingResposta[];
  destaques: DestaqueResposta[];
  alertas: AlertaResposta[];
  /** O que não está disponível ou não é exibido neste perfil. */
  meta_info: string[];
}

/** `POST /api/insights` — o backend recusa qualquer campo além destes. */
export interface PedidoInsights {
  perfil: string;
  pergunta?: string | null;
  mes?: string | null;
}

/** `POST /api/insights` */
export interface InsightsResposta {
  perfil: string;
  origem: OrigemDoResumo;
  resumo: string;
  destaques_positivos: string[];
  pontos_de_atencao: string[];
  recomendacoes: string[];
  /** Números que aparecem no texto, para destacar no balão. */
  numeros_citados: string[];
  /** Presente quando o texto é determinístico. */
  aviso: string | null;
}

/** Item de erro de validação do FastAPI (422). */
export interface ErroDeCampo {
  loc: (string | number)[];
  msg: string;
  type: string;
}

/** Corpo padrão de qualquer erro da API. */
export interface RespostaErro {
  detail: string | ErroDeCampo[];
  /** Código estável; é o que deve ser testado no cliente. */
  codigo: string;
  requisicao_id: string | null;
}
