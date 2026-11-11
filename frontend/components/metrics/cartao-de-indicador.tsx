import {
  Gauge,
  Layers,
  Package,
  Percent,
  Receipt,
  Shirt,
  ShoppingCart,
  Tag,
  Users,
  Wallet,
  type LucideIcon,
} from "lucide-react";

import { formatarValor } from "@/lib/formatacao";
import type { IndicadorResposta } from "@/types/api";

/**
 * Micro-cartão de um indicador.
 *
 * O valor chega do payload e é formatado por `lib/formatacao.ts`; o cartão não
 * soma nem divide nada. A fórmula do dicionário de dados vai no `title` do
 * elemento — é o que permite à banca (e a quem usa) conferir de onde veio o
 * número sem abrir outro sistema.
 *
 * O ícone é escolha visual por chave. Chave nova no backend não quebra a tela:
 * cai no `Gauge`.
 */

const ICONES: Record<string, LucideIcon> = {
  valor_vendido: Wallet,
  vendas: ShoppingCart,
  pecas: Shirt,
  atendimentos: Users,
  ticket_medio: Receipt,
  pa: Layers,
  pecas_por_atendimento: Package,
  preco_medio: Tag,
  conversao: Percent,
};

/** Etiqueta curta da unidade, para o cartão não depender só da cor. */
const ETIQUETAS_DE_UNIDADE: Record<string, string> = {
  BRL: "reais",
  unidade: "contagem",
  razao: "razão",
  fracao: "percentual",
};

export function CartaoDeIndicador({
  indicador,
}: {
  indicador: IndicadorResposta;
}) {
  const Icone = ICONES[indicador.chave] ?? Gauge;

  return (
    <div
      className="rounded-xl border border-slate-200/60 bg-slate-50/80 p-3"
      title={indicador.formula}
      data-indicador={indicador.chave}
    >
      <div className="flex items-start justify-between gap-2">
        <p className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
          {indicador.rotulo}
        </p>
        <Icone className="size-4 shrink-0 text-slate-400" aria-hidden="true" />
      </div>

      <p className="mt-1 text-base font-semibold tabular-nums">
        {formatarValor(indicador.unidade, indicador.valor)}
      </p>

      <span className="mt-1 inline-block rounded-full bg-white px-1.5 py-0.5 text-[10px] text-slate-500 ring-1 ring-slate-200">
        {ETIQUETAS_DE_UNIDADE[indicador.unidade] ?? indicador.unidade}
      </span>
    </div>
  );
}
