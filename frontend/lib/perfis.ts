import { normalizarTexto } from "./texto";

import type { EscopoResposta, PerfilResposta } from "@/types/api";

/**
 * Regras de apresentação dos perfis.
 *
 * Ficam fora dos componentes porque são puras e testáveis: filtro da busca,
 * iniciais do avatar e o texto legível do escopo. Nenhuma delas decide acesso —
 * quem autoriza o recorte é o backend. Aqui só se escreve, em português, o que
 * o servidor já respondeu.
 */

/** Rótulo do papel, para a lista de perfis. */
const ROTULOS_DE_PAPEL: Record<string, string> = {
  diretoria: "Diretoria",
  regional: "Gerência regional",
  gerente: "Gerência de loja",
  vendedor: "Vendedor(a)",
};

/**
 * Descrição do recorte que a pessoa enxerga.
 *
 * `escopo` cru só é legível para rede, regional e loja. Na visão do vendedor o
 * CSV guarda o código da pessoa (`C0031`), que não diz nada a quem lê a tela:
 * ali o texto diz o que importa — os números são só os dela.
 */
export function descreverEscopo(perfil: PerfilResposta): string {
  switch (perfil.escopo_tipo) {
    case "rede":
      return "rede inteira";
    case "regional":
      return `regional ${perfil.escopo}`;
    case "lojas":
      return `lojas ${perfil.escopo}`;
    case "loja":
      return `loja ${perfil.escopo}`;
    case "vendedor":
      return "só a própria carteira";
  }
}

/**
 * Rótulo curto do recorte no topo do painel.
 *
 * Usa o tipo e o valor que o backend resolveu; não deduz escopo a partir do
 * identificador do perfil.
 */
export function rotuloDoRecorte(escopo: EscopoResposta): string {
  switch (escopo.tipo) {
    case "rede":
      return "Rede inteira";
    case "regional":
      return `Regional ${escopo.valor}`;
    case "lojas":
      return `Lojas ${escopo.valor}`;
    case "loja":
      return `Loja ${escopo.valor}`;
    case "vendedor":
      return "Sua carteira";
    default:
      return escopo.valor;
  }
}

/** Título da visão, adequado à responsabilidade de quem está olhando. */
export function tituloDaVisao(escopo: EscopoResposta): string {
  switch (escopo.tipo) {
    case "rede":
      return "Visão executiva da rede";
    case "regional":
      return `Visão regional ${escopo.valor}`;
    case "lojas":
      return `Visão das lojas ${escopo.valor}`;
    case "loja":
      return `Visão da loja ${escopo.valor}`;
    case "vendedor":
      return "Minha visão";
    default:
      return "Painel";
  }
}

/**
 * Descrição da visão com as contagens que o backend mandou.
 *
 * Para a loja, o número de vendedores vem do ranking (só quem tem meta
 * individual). Em uma loja sem vendedor no ranking, a frase não inventa "0
 * vendedores"; apenas descreve a loja.
 */
export function descricaoDaVisao(
  escopo: EscopoResposta,
  totalNoRanking: number,
): string {
  switch (escopo.tipo) {
    case "rede":
      return `Consolidado das ${escopo.quantidade_lojas} lojas da rede.`;
    case "regional":
      return `As ${escopo.quantidade_lojas} lojas da regional ${escopo.valor}.`;
    case "lojas":
      return `As ${escopo.quantidade_lojas} lojas do recorte.`;
    case "loja":
      return totalNoRanking > 0
        ? `A loja ${escopo.valor} e os ${totalNoRanking} vendedores com meta individual.`
        : `A loja ${escopo.valor}.`;
    case "vendedor":
      return "Seus números, sua meta e sua comissão.";
    default:
      return "";
  }
}

/** Título da lista de lojas ou de vendedores do recorte. */
export function tituloDoRanking(escopo: EscopoResposta): string {
  switch (escopo.tipo) {
    case "rede":
      return "Desempenho das lojas";
    case "regional":
      return `Lojas da regional ${escopo.valor}`;
    case "lojas":
      return `Lojas ${escopo.valor}`;
    case "loja":
      return "Time da loja";
    case "vendedor":
      return "Sem ranking de colegas";
    default:
      return "Ranking";
  }
}

/** Legenda da lista, com a contagem real do payload. */
export function descricaoDoRanking(
  escopo: EscopoResposta,
  total: number,
): string {
  if (escopo.tipo === "loja") {
    return `${total} vendedores com meta individual, ordenados por atingimento.`;
  }
  if (escopo.tipo === "vendedor") {
    return "Esta visão não compara pessoas.";
  }
  return `${total} lojas ordenadas por atingimento da meta.`;
}

export function rotuloDoPapel(papel: string): string {
  const rotulo = ROTULOS_DE_PAPEL[papel];
  if (rotulo) return rotulo;
  // Papel novo no CSV não deve sumir da tela: capitaliza o valor cru.
  return papel.charAt(0).toUpperCase() + papel.slice(1);
}

/** Iniciais para o avatar: "Marcos Albuquerque" -> "MA", "Bianca" -> "B". */
export function iniciais(nome: string): string {
  const partes = nome.trim().split(/\s+/).filter(Boolean);
  if (partes.length === 0) return "?";
  if (partes.length === 1) return partes[0].charAt(0).toUpperCase();
  return (partes[0].charAt(0) + partes[partes.length - 1].charAt(0)).toUpperCase();
}

/** Primeiro nome, para rótulos curtos em espaço estreito. */
export function primeiroNome(nome: string): string {
  return nome.trim().split(/\s+/).filter(Boolean)[0] ?? "";
}

/**
 * Perfil que o painel abre ao carregar.
 *
 * `pedido` é o identificador vindo da URL (`/?perfil=patricia`), usado pelo
 * chip de navegação da conversa. Só vale se existir na lista que o servidor
 * autorizou; qualquer outro valor — inclusive ausente — cai no primeiro perfil,
 * que é o comportamento anterior. O escopo continua sendo resolvido no backend.
 */
export function perfilInicial(
  perfis: PerfilResposta[],
  pedido: string | null,
): string | null {
  const encontrado = perfis.find((perfil) => perfil.identificador === pedido);
  return encontrado?.identificador ?? perfis[0]?.identificador ?? null;
}

/**
 * Filtro da busca rápida.
 *
 * Casa nome, papel e recorte, sem acento e sem diferenciar maiúsculas — quem
 * digita "patricia" na demo não deve precisar acertar o acento de "Patrícia".
 * Termo vazio devolve a lista inteira, na ordem original.
 */
export function filtrarPerfis(
  perfis: PerfilResposta[],
  termo: string,
): PerfilResposta[] {
  const busca = normalizarTexto(termo);
  if (!busca) return perfis;

  return perfis.filter((perfil) =>
    [perfil.nome, perfil.papel, perfil.escopo, descreverEscopo(perfil)]
      .map(normalizarTexto)
      .some((campo) => campo.includes(busca)),
  );
}
