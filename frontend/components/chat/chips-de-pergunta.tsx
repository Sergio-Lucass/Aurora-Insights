"use client";

import { cn } from "@/lib/utils";

/**
 * Chips de perguntas rápidas.
 *
 * Por que estas quatro e não as do exemplo do prompt: a base do desafio não tem
 * dimensão de produto (`vendas_diarias_vendedor.csv` não guarda SKU), então
 * "Top 3 produtos mais vendidos" não tem resposta possível — a IA inventaria ou
 * o fallback diria "não há dado". "Quais lojas atingiram a meta?" também não é
 * respondida pelo caminho determinístico: a palavra "meta" cai no recorte do
 * próprio perfil, não na lista de lojas.
 *
 * As perguntas abaixo têm intenção explícita no fallback do backend (`meta`,
 * `semana`, `abaixo`, `ano passado`, `comissão`) e são respondidas com o mesmo
 * número do painel, com IA ou sem ela.
 */

export const PERGUNTAS_RAPIDAS = [
  "Quanto falta para a meta?",
  "Como foi a semana?",
  "Quem está abaixo da meta?",
  "Estamos melhor que o ano passado?",
] as const;

export const PERGUNTA_DE_COMISSAO = "Minha comissão";

export function ChipsDePergunta({
  aoPerguntar,
  desabilitado,
  mostrarComissao,
}: {
  aoPerguntar: (pergunta: string) => void;
  desabilitado: boolean;
  /** Só aparece quando o perfil ativo tem comissão própria no painel. */
  mostrarComissao: boolean;
}) {
  const perguntas = mostrarComissao
    ? [PERGUNTA_DE_COMISSAO, ...PERGUNTAS_RAPIDAS]
    : [...PERGUNTAS_RAPIDAS];

  return (
    <div
      className="flex gap-1.5 overflow-x-auto pb-0.5"
      role="group"
      aria-label="Perguntas rápidas"
    >
      {perguntas.map((pergunta) => (
        <button
          key={pergunta}
          type="button"
          disabled={desabilitado}
          onClick={() => aoPerguntar(pergunta)}
          className={cn(
            "shrink-0 rounded-full border bg-white px-2.5 py-1 text-[11px] text-slate-700 transition-colors",
            "hover:border-primary/40 hover:bg-primary/5 hover:text-primary",
            "disabled:pointer-events-none disabled:opacity-50",
          )}
        >
          {pergunta}
        </button>
      ))}
    </div>
  );
}
