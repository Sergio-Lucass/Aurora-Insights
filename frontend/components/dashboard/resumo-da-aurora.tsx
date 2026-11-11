import { Info, Lightbulb, Sparkles } from "lucide-react";

import { CampoDeMensagem } from "@/components/chat/campo-de-mensagem";
import { ChipsDePergunta } from "@/components/chat/chips-de-pergunta";
import type { DashboardResposta, InsightsResposta } from "@/types/api";

/**
 * Card de resumo do painel.
 *
 * Diferente do balão da rota de conversa, aqui o texto não repete meta,
 * indicadores, comparações e ranking: esses números já estão nos cartões ao
 * lado. O card mostra só o que a IA (ou o template) acrescenta — a leitura em
 * linguagem natural, as recomendações e o campo de pergunta.
 *
 * O carregamento é independente do painel: se a DeepSeek demorar ou falhar, os
 * números continuam na tela e o card tem o próprio estado de erro e de nova
 * tentativa.
 */
export function ResumoDaAurora({
  painel,
  insights,
  carregando,
  erro,
  pergunta,
  enviando,
  aoPerguntar,
  aoTentarNovamente,
}: {
  painel: DashboardResposta;
  insights: InsightsResposta | null;
  carregando: boolean;
  erro: string | null;
  pergunta: string | null;
  enviando: boolean;
  aoPerguntar: (pergunta: string) => void;
  aoTentarNovamente: () => void;
}) {
  return (
    <section
      aria-label="Resumo da Aurora"
      aria-busy={carregando || enviando}
      className="rounded-xl border bg-white p-3"
    >
      <header className="flex items-center justify-between gap-2">
        <p className="flex items-center gap-1.5 text-xs font-semibold">
          <Sparkles className="size-4 text-primary" aria-hidden="true" />
          Resumo da Aurora
        </p>

        {insights && (
          <span className="shrink-0 rounded-full bg-muted px-2 py-0.5 text-[10px] text-muted-foreground">
            {insights.origem === "ia" ? "texto por IA" : "resumo determinístico"}
          </span>
        )}
      </header>

      {carregando && !insights && (
        <p className="mt-2 animate-pulse text-[13px] text-muted-foreground">
          Lendo os números deste recorte…
        </p>
      )}

      {erro && !insights && (
        <div className="mt-2 rounded-md bg-red-50 px-2 py-1.5 text-[12px] text-red-800">
          <p>{erro}</p>
          <button
            type="button"
            onClick={aoTentarNovamente}
            className="mt-1 font-medium underline underline-offset-2"
          >
            Tentar novamente
          </button>
        </div>
      )}

      {insights && (
        <>
          {pergunta && (
            <p className="mt-1 text-[11px] text-muted-foreground">
              Pergunta: {pergunta}
            </p>
          )}

          <p className="mt-1.5 text-[13px] leading-snug">{insights.resumo}</p>

          {insights.aviso && (
            <p className="mt-1.5 flex items-start gap-1.5 rounded-md bg-amber-50 px-2 py-1.5 text-[11px] leading-snug text-amber-900">
              <Info className="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
              <span>{insights.aviso}</span>
            </p>
          )}

          {erro && (
            <p className="mt-1.5 rounded-md bg-red-50 px-2 py-1.5 text-[11px] text-red-800">
              {erro}
            </p>
          )}

          {insights.recomendacoes.length > 0 && (
            <div className="mt-2">
              <p className="flex items-center gap-1.5 text-[11px] font-medium text-muted-foreground">
                <Lightbulb className="size-3.5" aria-hidden="true" />
                Recomendações
              </p>
              <ul className="mt-0.5 list-disc space-y-0.5 pl-4 text-[12px] leading-snug">
                {insights.recomendacoes.slice(0, 3).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}

      <div className="mt-2 space-y-2 border-t pt-2">
        <ChipsDePergunta
          aoPerguntar={aoPerguntar}
          desabilitado={enviando || !insights}
          mostrarComissao={painel.comissao_propria !== null}
        />
        <CampoDeMensagem
          aoEnviar={aoPerguntar}
          desabilitado={enviando || !insights}
        />
      </div>
    </section>
  );
}
