"use client";

import { LayoutDashboard } from "lucide-react";

import { cn } from "@/lib/utils";

/**
 * Chips de sugestões da interação.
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
 *
 * `linkDoPainel` acrescenta, antes das perguntas, um destino em vez de uma
 * pergunta: o painel do perfil ativo. Só a conversa passa esse item — dentro do
 * painel, um atalho para a própria tela não teria para onde levar.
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
  linkDoPainel,
}: {
  aoPerguntar: (pergunta: string) => void;
  desabilitado: boolean;
  /** Só aparece quando o perfil ativo tem comissão própria no painel. */
  mostrarComissao: boolean;
  /** Destino do painel do perfil ativo; ausente onde não faz sentido. */
  linkDoPainel?: { href: string; rotulo: string };
}) {
  const perguntas = mostrarComissao
    ? [PERGUNTA_DE_COMISSAO, ...PERGUNTAS_RAPIDAS]
    : [...PERGUNTAS_RAPIDAS];

  return (
    <div
      className="flex gap-1.5 overflow-x-auto pb-0.5"
      role="group"
      aria-label="Sugestões rápidas"
    >
      {linkDoPainel && (
        // Continua ativo enquanto as perguntas esperam dados: a outra tela não
        // depende do resumo desta conversa.
        <a
          href={linkDoPainel.href}
          className={cn(
            "inline-flex shrink-0 items-center gap-1 rounded-full border border-primary/30 bg-primary/5 px-2.5 py-1 text-[11px] font-medium text-primary transition-colors",
            "hover:bg-primary/10",
          )}
        >
          <LayoutDashboard className="size-3" aria-hidden="true" />
          {linkDoPainel.rotulo}
        </a>
      )}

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
