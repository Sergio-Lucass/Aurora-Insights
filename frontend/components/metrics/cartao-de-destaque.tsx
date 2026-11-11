import { AlertTriangle, CheckCircle2 } from "lucide-react";

import { cn } from "@/lib/utils";
import type { DestaqueResposta } from "@/types/api";

/**
 * Bloco visual de destaque ou de atenção.
 *
 * Usa os `destaques` estruturados do painel — loja/região, percentual e valor já
 * calculados pelo backend. O texto da IA não é reaproveitado aqui: ele aparece
 * no resumo narrativo. Assim o mesmo número não é dito duas vezes com palavras
 * diferentes.
 *
 * Verde para superação de meta, âmbar para oportunidade. A cor não é a única
 * informação: o ícone e o título também distinguem os dois blocos.
 */
export function CartaoDeDestaque({
  tom,
  itens,
}: {
  tom: "positivo" | "atencao";
  itens: DestaqueResposta[];
}) {
  if (itens.length === 0) return null;

  const positivo = tom === "positivo";
  const Icone = positivo ? CheckCircle2 : AlertTriangle;

  return (
    <section
      className={cn(
        "rounded-xl border p-3",
        positivo
          ? "border-emerald-200 bg-emerald-50/70"
          : "border-amber-200 bg-amber-50/70",
      )}
      aria-label={positivo ? "Destaques positivos" : "Pontos de atenção"}
    >
      <p
        className={cn(
          "flex items-center gap-1.5 text-xs font-semibold",
          positivo ? "text-emerald-800" : "text-amber-900",
        )}
      >
        <Icone className="size-4" aria-hidden="true" />
        {positivo ? "Destaque positivo" : "Ponto de atenção"}
      </p>

      <ul className="mt-1.5 space-y-1">
        {itens.map((item, indice) => (
          <li
            key={`${item.referencia}-${indice}`}
            className="text-[13px] leading-snug"
          >
            {item.descricao}
            <span className="ml-1 whitespace-nowrap rounded bg-white/70 px-1 text-[10px] font-medium text-slate-600 ring-1 ring-slate-200">
              {item.referencia}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
