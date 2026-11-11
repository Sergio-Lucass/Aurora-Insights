import { CalendarClock, Info, Lightbulb, TrendingUp, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";

import {
  formatarMes,
  formatarMoeda,
  formatarPercentual,
  formatarValor,
} from "@/lib/formatacao";
import { MedidorDeAtingimento } from "@/components/metrics/medidor-de-atingimento";
import { MetricCard } from "@/components/metrics/metric-card";
import type { DashboardResposta, InsightsResposta } from "@/types/api";

/**
 * Conteúdo do "resumo de segunda-feira" dentro do balão.
 *
 * O que aparece aqui é exatamente o que o backend mandou:
 *
 * - o texto (`resumo`, `destaques`, `atenção`, `recomendações`) vem do serviço
 *   de insights — IA quando disponível, template determinístico quando não;
 * - meta, período e indicadores vêm do painel calculado, com a mesma unidade e
 *   o mesmo valor do payload.
 *
 * A tela não soma, não divide e não projeta nada. Isso é o que sustenta a frase
 * do briefing de que "a IA explica, o backend calcula".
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
  const { periodo, meta, indicadores } = painel;

  // A comissão só vem preenchida para quem também vende (o gerente Diego e a
  // vendedora Bianca). `null` significa "não existe para este perfil" — não é zero.
  const comissaoPropria = painel.comissao_propria;

  return (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-center gap-2">
        <span className="flex items-center gap-1.5 text-xs font-semibold">
          <CalendarClock className="size-4" />
          Resumo de segunda-feira · {formatarMes(periodo.mes)}
        </span>
        {periodo.parcial && (
          <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-medium text-amber-900">
            mês parcial: {periodo.dias_com_dados} de {periodo.dias_no_mes} dias
          </span>
        )}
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
          <Info className="mt-0.5 size-3.5 shrink-0" />
          <span>{insights.aviso}</span>
        </p>
      )}

      <p className="text-sm leading-snug">{insights.resumo}</p>

      <div className="space-y-1.5">
        <MetricCard
          rotulo="Meta do período"
          valor={formatarMoeda(meta.valor)}
          detalhe={
            meta.observacao
              ? `${formatarPercentual(meta.atingimento)} da meta · ${meta.observacao}`
              : `${formatarPercentual(meta.atingimento)} da meta`
          }
        >
          <MedidorDeAtingimento atingimento={meta.atingimento} />
        </MetricCard>

        {comissaoPropria !== null && (
          <MetricCard
            rotulo="Sua comissão"
            valor={formatarMoeda(comissaoPropria)}
            detalhe="só o seu perfil vê este valor"
          />
        )}
      </div>

      {/* Todos os indicadores, sem seleção: escolher "os quatro principais"
          seria uma decisão de produto que o dicionário de dados não autoriza. */}
      <dl className="grid grid-cols-2 gap-x-3 gap-y-1.5">
        {indicadores.map((indicador) => (
          <div key={indicador.chave} className="min-w-0">
            <dt
              className="truncate text-[11px] text-muted-foreground"
              title={indicador.formula}
            >
              {indicador.rotulo}
            </dt>
            <dd className="text-sm font-medium tabular-nums">
              {formatarValor(indicador.unidade, indicador.valor)}
            </dd>
          </div>
        ))}
      </dl>

      <SecaoDeTexto
        titulo="Destaques"
        icone={<TrendingUp className="size-3.5" />}
        itens={insights.destaques_positivos}
        tom="positivo"
      />
      <SecaoDeTexto
        titulo="Pontos de atenção"
        icone={<TriangleAlert className="size-3.5" />}
        itens={insights.pontos_de_atencao}
        tom="atencao"
      />
      <SecaoDeTexto
        titulo="Recomendações"
        icone={<Lightbulb className="size-3.5" />}
        itens={insights.recomendacoes}
        tom="neutro"
      />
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
