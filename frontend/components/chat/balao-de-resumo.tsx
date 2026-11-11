import {
  CalendarClock,
  Info,
  Lightbulb,
  TrendingUp,
  TriangleAlert,
} from "lucide-react";
import type { ReactNode } from "react";

import { formatarMes } from "@/lib/formatacao";
import { BlocoDeMeta } from "@/components/metrics/bloco-de-meta";
import { BlocoDeComparacoes } from "@/components/metrics/bloco-de-comparacoes";
import { CartaoDeDestaque } from "@/components/metrics/cartao-de-destaque";
import { CartaoDeIndicador } from "@/components/metrics/cartao-de-indicador";
import type { DashboardResposta, InsightsResposta } from "@/types/api";

/**
 * Conteúdo do "resumo de segunda-feira" dentro do balão.
 *
 * É a única mensagem com o painel gráfico: anel de meta, indicadores,
 * comparações e cartões de destaque. Ela abre a conversa e responde "como está o
 * recorte". As perguntas seguintes recebem texto (`BalaoDeResposta`), como o
 * card "Resumo da Aurora" do painel — repetir o gráfico a cada pergunta faria o
 * mesmo desenho aparecer várias vezes na mesma tela.
 *
 * O texto (`resumo`, destaques, recomendações) vem do serviço de insights — IA
 * quando disponível, template determinístico quando não. A tela não soma, não
 * divide e não projeta nada: mostra o `valor_vendido` uma vez só, como
 * "Realizado" ao lado do anel.
 */

/** Quantos itens de cada lista mostrar: o resto é sinalizado, não escondido. */
const LIMITE_DE_ITENS = 3;

export function BalaoDeResumo({
  painel,
  insights,
}: {
  painel: DashboardResposta;
  insights: InsightsResposta;
}) {
  const { periodo, indicadores, comparacoes, destaques } = painel;

  const demaisIndicadores = indicadores.filter(
    (indicador) => indicador.chave !== "valor_vendido",
  );

  const positivos = destaques
    .filter((destaque) => destaque.tipo === "positivo")
    .slice(0, LIMITE_DE_ITENS);
  const atencao = destaques
    .filter((destaque) => destaque.tipo === "atencao")
    .slice(0, LIMITE_DE_ITENS);

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="flex items-center gap-1.5 text-xs font-semibold">
          <CalendarClock className="size-4" aria-hidden="true" />
          Resumo de segunda-feira · {formatarMes(periodo.mes)}
        </span>
        {insights.origem === "fallback" && (
          <span
            className="rounded-full bg-muted px-2 py-0.5 text-[11px] text-muted-foreground"
            title="Texto gerado por template, sem IA"
          >
            resumo determinístico
          </span>
        )}
      </div>

      {insights.aviso && (
        <p className="flex items-start gap-1.5 rounded-md bg-amber-50 px-2 py-1.5 text-[11px] leading-snug text-amber-900">
          <Info className="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
          <span>{insights.aviso}</span>
        </p>
      )}

      <p className="text-sm leading-snug">{insights.resumo}</p>

      {/* O bloco de meta é o mesmo do painel web: uma única leitura do anel,
          da meta, do realizado e da comissão. */}
      <BlocoDeMeta painel={painel} />

      {demaisIndicadores.length > 0 && (
        <section aria-label="Indicadores do período">
          <p className="text-[11px] font-medium text-muted-foreground">
            Indicadores do período
          </p>
          <div className="mt-1.5 grid grid-cols-2 gap-1.5">
            {demaisIndicadores.map((indicador) => (
              <CartaoDeIndicador key={indicador.chave} indicador={indicador} />
            ))}
          </div>
        </section>
      )}

      <BlocoDeComparacoes comparacoes={comparacoes} />

      {/* Destaques estruturados. Se o recorte não tem nenhum (a visão do
          vendedor, por privacidade), cai nas listas narrativas da IA. */}
      {positivos.length > 0 || atencao.length > 0 ? (
        <div className="grid gap-1.5">
          <CartaoDeDestaque tom="positivo" itens={positivos} />
          <CartaoDeDestaque tom="atencao" itens={atencao} />
        </div>
      ) : (
        <>
          <SecaoDeTexto
            titulo="Destaques"
            icone={<TrendingUp className="size-3.5" aria-hidden="true" />}
            itens={insights.destaques_positivos}
            tom="positivo"
          />
          <SecaoDeTexto
            titulo="Pontos de atenção"
            icone={<TriangleAlert className="size-3.5" aria-hidden="true" />}
            itens={insights.pontos_de_atencao}
            tom="atencao"
          />
        </>
      )}

      <SecaoDeTexto
        titulo="Recomendações"
        icone={<Lightbulb className="size-3.5" aria-hidden="true" />}
        itens={insights.recomendacoes}
        tom="neutro"
      />

      {painel.meta_info.length > 0 && (
        <details className="rounded-md bg-muted/50 px-2 py-1.5 text-[11px] text-muted-foreground">
          <summary className="cursor-pointer font-medium">
            O que este recorte não mostra
          </summary>
          <ul className="mt-1 list-disc space-y-0.5 pl-4 leading-snug">
            {painel.meta_info.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

function SecaoDeTexto({
  titulo,
  icone,
  itens,
  tom,
}: {
  titulo: string;
  icone: ReactNode;
  itens: string[];
  tom: "positivo" | "atencao" | "neutro";
}) {
  if (itens.length === 0) return null;

  const cor =
    tom === "positivo"
      ? "text-emerald-700"
      : tom === "atencao"
        ? "text-amber-800"
        : "text-muted-foreground";

  const visiveis = itens.slice(0, LIMITE_DE_ITENS);
  const restantes = itens.length - visiveis.length;

  return (
    <div>
      <p className={`flex items-center gap-1.5 text-[11px] font-medium ${cor}`}>
        {icone}
        {titulo}
      </p>
      <ul className="mt-0.5 list-disc space-y-0.5 pl-4 text-[13px] leading-snug">
        {visiveis.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      {restantes > 0 && (
        <p className="pl-4 text-[11px] text-muted-foreground">
          e mais {restantes} item(ns) no retorno completo
        </p>
      )}
    </div>
  );
}
