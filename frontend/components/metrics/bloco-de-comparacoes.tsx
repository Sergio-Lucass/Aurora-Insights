import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";

import { formatarVariacao } from "@/lib/formatacao";
import { cn } from "@/lib/utils";
import type { ComparacaoResposta } from "@/types/api";

/**
 * Variações de período que o painel já entrega.
 *
 * São a única "tendência" que o contrato autoriza: a semana contra a semana
 * anterior, o domingo contra o domingo anterior e o mês contra a mesma janela
 * de 364 dias atrás. Não existe série temporal no payload, então nenhum gráfico
 * de linha é desenhado aqui — seria inventar dado.
 *
 * A seta comunica a direção; a cor reforça. Em `null` (sem base de comparação,
 * como o ano anterior de um vendedor) aparece travessão, nunca zero.
 */

const ROTULOS: Record<string, string> = {
  semana: "Semana",
  domingo: "Domingo",
  ano_anterior: "Ano anterior",
};

export function BlocoDeComparacoes({
  comparacoes,
}: {
  comparacoes: ComparacaoResposta[];
}) {
  if (comparacoes.length === 0) return null;

  return (
    <section aria-label="Comparações de período">
      <p className="text-[11px] font-medium text-muted-foreground">
        Comparações
      </p>

      <div className="mt-1.5 grid gap-1.5 sm:grid-cols-3">
        {comparacoes.map((comparacao) => {
          const subiu = comparacao.variacao !== null && comparacao.variacao > 0;
          const caiu = comparacao.variacao !== null && comparacao.variacao < 0;
          const Icone = subiu ? ArrowUpRight : caiu ? ArrowDownRight : Minus;

          return (
            <div
              key={comparacao.nome}
              className="rounded-lg border border-slate-200/60 bg-white/70 px-2 py-1.5"
              title={`${comparacao.periodo_atual} contra ${comparacao.periodo_anterior}. ${comparacao.observacao}`.trim()}
            >
              <p className="text-[10px] font-medium uppercase tracking-wide text-muted-foreground">
                {ROTULOS[comparacao.nome] ?? comparacao.nome}
              </p>
              <p
                className={cn(
                  "flex items-center gap-1 text-sm font-semibold tabular-nums",
                  subiu
                    ? "text-emerald-700"
                    : caiu
                      ? "text-red-700"
                      : "text-muted-foreground",
                )}
              >
                <Icone className="size-3.5" aria-hidden="true" />
                {formatarVariacao(comparacao.variacao)}
              </p>
            </div>
          );
        })}
      </div>
    </section>
  );
}
