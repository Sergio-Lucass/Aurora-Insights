import { Info, Lightbulb, Sparkles } from "lucide-react";

import type { InsightsResposta } from "@/types/api";

/**
 * Resposta da Aurora a uma pergunta.
 *
 * Mesmo desenho do card "Resumo da Aurora" do painel: a IA (ou o template
 * determinístico) já devolveu o texto pronto, e a conversa mostra só ele —
 * resumo em linguagem natural, aviso de degradação quando existe e
 * recomendações. O painel gráfico aparece uma vez, na mensagem de resumo; aqui
 * ele voltaria a repetir meta, indicadores e comparações a cada pergunta.
 *
 * A pergunta não é repetida: o balão da pessoa está imediatamente acima.
 */
export function BalaoDeResposta({ insights }: { insights: InsightsResposta }) {
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-1.5">
        <p className="flex items-center gap-1.5 text-xs font-semibold">
          <Sparkles className="size-4 text-primary" aria-hidden="true" />
          Resposta da Aurora
        </p>

        <span className="shrink-0 rounded-full bg-muted px-2 py-0.5 text-[10px] text-muted-foreground">
          {insights.origem === "ia" ? "texto por IA" : "resumo determinístico"}
        </span>
      </div>

      <p className="text-sm leading-snug">{insights.resumo}</p>

      {insights.aviso && (
        <p className="flex items-start gap-1.5 rounded-md bg-amber-50 px-2 py-1.5 text-[11px] leading-snug text-amber-900">
          <Info className="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
          <span>{insights.aviso}</span>
        </p>
      )}

      {insights.recomendacoes.length > 0 && (
        <div>
          <p className="flex items-center gap-1.5 text-[11px] font-medium text-muted-foreground">
            <Lightbulb className="size-3.5" aria-hidden="true" />
            Recomendações
          </p>
          <ul className="mt-0.5 list-disc space-y-0.5 pl-4 text-[13px] leading-snug">
            {insights.recomendacoes.slice(0, 3).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
