import type { UnidadeIndicador } from "@/types/api";

/**
 * Formatação de números no padrão brasileiro.
 *
 * Espelha `backend/app/services/formatacao.py` de propósito: se o balão
 * formatasse diferente do texto que a IA copia do contexto, o mesmo número
 * apareceria com duas caras na mesma tela. As regras são as mesmas:
 *
 * - moeda: 2 casas, com separador de milhar (`R$ 326.697,48`);
 * - percentual: 1 casa, proporção como fração (`0,9638` -> `96,4%`);
 * - variação: 1 casa, com sinal explícito (`+2,9%`, `-3,1%`);
 * - razão: 2 casas (`1,88` para P.A.);
 * - inteiro: sem casas, com milhar (`108.492`).
 *
 * Nada aqui recalcula indicador: só transforma em texto o número que o backend
 * já mandou. `null` vira travessão, nunca zero — é a convenção do contrato.
 */

const TRAVESSO = "—";

const MOEDA = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const PERCENTUAL = new Intl.NumberFormat("pt-BR", {
  style: "percent",
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

const VARIACAO = new Intl.NumberFormat("pt-BR", {
  style: "percent",
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
  // O backend escreve `+2,9%` / `-3,1%`; sem `always` o positivo perderia o sinal.
  signDisplay: "always",
});

const RAZAO = new Intl.NumberFormat("pt-BR", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const INTEIRO = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });

const MES_E_ANO = new Intl.DateTimeFormat("pt-BR", {
  month: "long",
  year: "numeric",
  // A data é montada em UTC só para virar texto: sem isso, um fuso a oeste
  // mostraria setembro para o mês 10.
  timeZone: "UTC",
});

export function formatarMoeda(valor: number | null): string {
  if (valor === null) return TRAVESSO;
  // O Intl separa "R$" do número com espaço não separável; o backend usa espaço
  // comum. Normalizar agora evita duas representações do mesmo valor na tela.
  return MOEDA.format(valor).replace(/\u00a0/g, " ");
}

export function formatarPercentual(valor: number | null): string {
  if (valor === null) return TRAVESSO;
  return PERCENTUAL.format(valor);
}

export function formatarVariacao(valor: number | null): string {
  if (valor === null) return TRAVESSO;
  return VARIACAO.format(valor);
}

export function formatarRazao(valor: number | null): string {
  if (valor === null) return TRAVESSO;
  return RAZAO.format(valor);
}

export function formatarInteiro(valor: number | null): string {
  if (valor === null) return TRAVESSO;
  return INTEIRO.format(Math.round(valor));
}

/**
 * Escolhe o formato a partir de `unidade` — o contrato diz como ler o número.
 *
 * `razao` (P.A.) nunca vira percentual, mesmo sendo um número pequeno: é essa
 * confusão que faz 1,88 parecer 188%.
 */
export function formatarValor(
  unidade: UnidadeIndicador,
  valor: number | null,
): string {
  switch (unidade) {
    case "BRL":
      return formatarMoeda(valor);
    case "fracao":
      return formatarPercentual(valor);
    case "razao":
      return formatarRazao(valor);
    case "unidade":
      return formatarInteiro(valor);
  }
}

/** `2026-10` -> `outubro de 2026`. */
export function formatarMes(mes: string): string {
  const [ano, numeroDoMes] = mes.split("-").map(Number);
  if (!ano || !numeroDoMes) return mes;
  return MES_E_ANO.format(new Date(Date.UTC(ano, numeroDoMes - 1, 1)));
}

/** `2026-11-02` -> `02/11/2026`. Feito à mão para não depender do fuso. */
export function formatarData(iso: string): string {
  const [ano, mes, dia] = iso.split("-");
  if (!ano || !mes || !dia) return iso;
  return `${dia}/${mes}/${ano}`;
}
