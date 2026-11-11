import type { DashboardResposta, InsightsResposta } from "./api";

/**
 * Tipos do próprio simulador (não são contrato da API).
 *
 * O contrato HTTP vive em `types/api.ts` e é espelho do backend. Aqui ficam as
 * estruturas que só existem na tela: uma mensagem da conversa e o estado de
 * origem da base que aparece no rodapé.
 */

/** Quem assina o balão. */
export type Autor = "pessoa" | "aurora";

/**
 * O que um balão pode conter.
 *
 * `resumo` carrega o painel inteiro, e não texto pré-formatado, porque o balão
 * mostra indicador, meta e alerta com o mesmo valor que o backend calculou — se
 * a mensagem trouxesse só frases, a tela perderia a rastreabilidade do número.
 *
 * `resposta` é a réplica a uma pergunta: só o texto do serviço de insights, sem
 * o painel, para o gráfico não se repetir a cada pergunta.
 */
export type Conteudo =
  | { tipo: "texto"; texto: string }
  | { tipo: "resumo"; painel: DashboardResposta; insights: InsightsResposta }
  | { tipo: "resposta"; insights: InsightsResposta };

export interface Mensagem {
  id: string;
  autor: Autor;
  horario: Date;
  conteudo: Conteudo;
}

/** De onde vieram os dados desta sessão da interface. */
export interface EstadoDaBase {
  /** `exemplo` = fixture capturado da API; `api` = API rodando de verdade. */
  modo: "exemplo" | "api";
  hashBase: string | null;
  dataReferencia: string;
  /** Último dia com venda na base; a referência é o dia seguinte. */
  dataLimite: string;
  validacao: { erros: number; avisos: number; observacoes: number } | null;
}
