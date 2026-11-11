import { CalendarClock, CheckCircle2, TriangleAlert } from "lucide-react";

import { cn } from "@/lib/utils";
import type { AlertaResposta } from "@/types/api";

/**
 * Alertas de meta do recorte.
 *
 * Os alertas vêm do backend: `abaixo_da_meta` para quem está abaixo de 90% da
 * meta e `mes_parcial` quando o mês ainda não fechou. A lista não recalcula
 * nada; quando não há alerta, o painel diz isso de forma explícita — um espaço
 * vazio seria lido como "não carregou".
 *
 * O título "Alertas de meta" é deliberadamente diferente do "Ponto de atenção"
 * dos destaques: o alerta é o corte de 90%; o destaque de atenção é apenas a
 * parte de baixo do ranking.
 */
export function ListaDeAlertas({ alertas }: { alertas: AlertaResposta[] }) {
  if (alertas.length === 0) {
    return (
      <section
        aria-label="Alertas de meta"
        className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-3"
      >
        <p className="flex items-center gap-1.5 text-xs font-semibold text-emerald-800">
          <CheckCircle2 className="size-4" aria-hidden="true" />
          Nenhum alerta de meta
        </p>
        <p className="mt-1 text-[13px] leading-snug text-emerald-900/80">
          Nenhum item do recorte está abaixo de 90% da meta. O atingimento de
          cada loja ou vendedor continua na lista abaixo.
        </p>
      </section>
    );
  }

  return (
    <section aria-label="Alertas de meta">
      <p className="text-xs font-semibold text-slate-700">Alertas de meta</p>

      <ul className="mt-2 space-y-1.5">
        {alertas.map((alerta, indice) => {
          const parcial = alerta.tipo === "mes_parcial";
          const Icone = parcial ? CalendarClock : TriangleAlert;

          return (
            <li
              key={`${alerta.tipo}-${alerta.referencia ?? indice}`}
              data-alerta={alerta.tipo}
              className={cn(
                "rounded-lg border px-2.5 py-2 text-[13px] leading-snug",
                parcial
                  ? "border-amber-200 bg-amber-50/70 text-amber-900"
                  : "border-red-200 bg-red-50/60 text-red-900",
              )}
            >
              <p className="flex items-start gap-1.5">
                <Icone
                  className="mt-0.5 size-3.5 shrink-0"
                  aria-hidden="true"
                />
                <span>{alerta.mensagem}</span>
              </p>

              {alerta.referencia && (
                <span className="ml-5 mt-1 inline-block rounded bg-white/70 px-1 text-[10px] font-medium text-slate-600 ring-1 ring-slate-200">
                  {alerta.referencia}
                </span>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
