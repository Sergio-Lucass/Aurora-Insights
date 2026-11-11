import { normalizarTexto } from "./texto";

import type { RankingResposta } from "@/types/api";

/**
 * Funções puras da tabela de ranking.
 *
 * Elas não calculam indicador: apenas filtram e recortam a lista que o backend
 * já posicionou. A posição exibida é sempre a do payload — quando a busca
 * esconde linhas, a posição original continua visível, o que evita a leitura
 * errada de "primeiro da busca" como "primeiro da rede".
 */

/** Filtra por nome ou referência, sem acento e sem diferenciar maiúsculas. */
export function filtrarRanking(
  ranking: RankingResposta[],
  termo: string,
): RankingResposta[] {
  const busca = normalizarTexto(termo);
  if (!busca) return ranking;

  return ranking.filter((item) =>
    normalizarTexto(`${item.nome} ${item.referencia}`).includes(busca),
  );
}

/**
 * Recorta a lista para exibição.
 *
 * Com busca ativa, devolve todos os resultados (o recorte por limite esconderia
 * justamente o item procurado). Sem busca, respeita o limite até o usuário pedir
 * a lista completa.
 */
export function recortarRanking(
  ranking: RankingResposta[],
  termo: string,
  limite: number,
  mostrarTodos: boolean,
): RankingResposta[] {
  const filtrado = filtrarRanking(ranking, termo);
  if (mostrarTodos || termo.trim()) return filtrado;
  return filtrado.slice(0, limite);
}
