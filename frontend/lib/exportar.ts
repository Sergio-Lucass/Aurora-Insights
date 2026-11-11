import {
  formatarData,
  formatarMes,
  formatarMoeda,
  formatarPercentual,
  formatarValor,
  formatarVariacao,
} from "./formatacao";

import type { DashboardResposta, InsightsResposta } from "@/types/api";

/**
 * Exportação do resumo em texto puro.
 *
 * O arquivo é montado com os mesmos formatadores da tela: exportar não pode
 * criar uma segunda versão do número. Nada é recalculado aqui — só copiado do
 * payload, com rótulo.
 *
 * Texto puro (`text/plain`) de propósito: abre em qualquer editor, não executa
 * nada e não depende de biblioteca de planilha na demo.
 */

export function textoDoResumo(
  painel: DashboardResposta,
  insights: InsightsResposta,
): string {
  const { periodo, meta, indicadores, comparacoes, destaques, alertas } = painel;
  const valorVendido =
    indicadores.find((indicador) => indicador.chave === "valor_vendido") ?? null;

  const linhas: string[] = [
    "Aurora Insights — resumo do período",
    "",
    `Perfil: ${painel.perfil.nome} (${painel.perfil.papel} · ${descricaoDoEscopo(painel)})`,
    `Período: ${formatarMes(periodo.mes)}${
      periodo.parcial
        ? ` — parcial, ${periodo.dias_com_dados} de ${periodo.dias_no_mes} dias`
        : " — mês fechado"
    }`,
    `Base: referência ${formatarData(painel.data_referencia)}, dados até ${formatarData(painel.data_limite)}`,
    `Texto do resumo: ${insights.origem === "ia" ? "IA" : "template determinístico"}`,
    "",
    "Resumo",
    insights.resumo,
    "",
    "Meta",
    `Meta do período: ${formatarMoeda(meta.valor)}`,
    `Realizado (valor vendido): ${valorVendido ? formatarValor(valorVendido.unidade, valorVendido.valor) : "—"}`,
    `Atingimento: ${formatarPercentual(meta.atingimento)}`,
    meta.observacao ? `Estado: ${meta.observacao}` : "",
    painel.comissao_propria !== null
      ? `Sua comissão: ${formatarMoeda(painel.comissao_propria)}`
      : "",
    "",
    "Indicadores",
    ...indicadores.map(
      (indicador) =>
        `- ${indicador.rotulo}: ${formatarValor(indicador.unidade, indicador.valor)}`,
    ),
  ];

  if (comparacoes.length > 0) {
    linhas.push(
      "",
      "Comparações",
      ...comparacoes.map(
        (comparacao) =>
          `- ${comparacao.nome}: ${formatarVariacao(comparacao.variacao)} (${comparacao.periodo_atual} contra ${comparacao.periodo_anterior})`,
      ),
    );
  }

  if (destaques.length > 0) {
    linhas.push(
      "",
      "Destaques e atenção",
      ...destaques.map(
        (destaque) =>
          `- [${destaque.tipo === "positivo" ? "positivo" : "atenção"}] ${destaque.descricao}`,
      ),
    );
  }

  if (alertas.length > 0) {
    linhas.push("", "Alertas", ...alertas.map((alerta) => `- ${alerta.mensagem}`));
  }

  if (insights.recomendacoes.length > 0) {
    linhas.push(
      "",
      "Recomendações",
      ...insights.recomendacoes.map((item) => `- ${item}`),
    );
  }

  if (painel.meta_info.length > 0) {
    linhas.push("", "O que este recorte não mostra", ...painel.meta_info);
  }

  if (insights.aviso) {
    linhas.push("", `Aviso: ${insights.aviso}`);
  }

  // Remove linhas vazias criadas pelos campos condicionais, preservando as
  // separações entre seções.
  return linhas.join("\n").replace(/\n{3,}/g, "\n\n").trimEnd() + "\n";
}

/**
 * Nome do arquivo.
 *
 * Só letras, números e hífen: o identificador vem do servidor, mas um nome de
 * arquivo nunca deve carregar barra, dois-pontos ou `..`. A data entra para
 * dois resumos diferentes não se sobrescreverem na pasta de downloads.
 */
export function nomeDoArquivo(painel: DashboardResposta): string {
  const identificador = painel.perfil.identificador
    .toLowerCase()
    .replace(/[^a-z0-9-]/g, "");
  return `aurora-resumo-${identificador || "perfil"}-${painel.periodo.mes}.txt`;
}

/** Dispara o download no navegador. Não roda no servidor. */
export function baixarTexto(nome: string, conteudo: string): void {
  if (typeof document === "undefined") return;

  const arquivo = new Blob([conteudo], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(arquivo);
  const link = document.createElement("a");
  link.href = url;
  link.download = nome;
  link.rel = "noopener";
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export function baixarResumo(
  painel: DashboardResposta,
  insights: InsightsResposta,
): void {
  baixarTexto(nomeDoArquivo(painel), textoDoResumo(painel, insights));
}

function descricaoDoEscopo(painel: DashboardResposta): string {
  const { tipo, valor } = painel.escopo;
  if (tipo === "rede") return "rede inteira";
  if (tipo === "vendedor") return "só a própria carteira";
  return `${tipo} ${valor}`;
}
