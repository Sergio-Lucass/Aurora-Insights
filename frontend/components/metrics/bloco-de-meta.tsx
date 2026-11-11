import { AnelDeMeta } from "@/components/metrics/anel-de-meta";
import {
  formatarMoeda,
  formatarPercentual,
  formatarValor,
} from "@/lib/formatacao";
import type { DashboardResposta } from "@/types/api";

/**
 * Bloco de meta do painel.
 *
 * Extraído do balão de resumo para o painel web não recriar a mesma leitura:
 * anel de atingimento, meta, realizado, estado do mês e comissão do próprio
 * perfil. Nenhum número é recalculado aqui além do excedente de exibição
 * (`atingimento - 1`), que já existia no balão — o valor da meta, o realizado e
 * o atingimento vêm literalmente do payload.
 *
 * A comissão só aparece quando o backend manda `comissao_propria`; ela é sempre
 * a do próprio perfil, nunca a de um colega.
 */
export function BlocoDeMeta({ painel }: { painel: DashboardResposta }) {
  const { periodo, meta, indicadores, comissao_propria: comissaoPropria } = painel;

  const valorVendido =
    indicadores.find((indicador) => indicador.chave === "valor_vendido") ?? null;

  const excedente =
    meta.atingimento !== null && meta.atingimento > 1
      ? meta.atingimento - 1
      : null;

  const estadoDoMes = periodo.parcial
    ? "Mês em curso"
    : meta.observacao || "Mês fechado";

  return (
    <div className="rounded-xl border border-slate-200/60 bg-white/80 p-3">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <AnelDeMeta atingimento={meta.atingimento} />

        <div className="min-w-0 flex-1">
          <p className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
            Meta do período
          </p>
          <p className="text-lg font-semibold tabular-nums">
            {formatarMoeda(meta.valor)}
          </p>

          <p className="mt-0.5 text-xs text-muted-foreground">
            Realizado (valor vendido):{" "}
            <span className="font-semibold tabular-nums text-foreground">
              {valorVendido
                ? formatarValor(valorVendido.unidade, valorVendido.valor)
                : "—"}
            </span>
          </p>

          <div className="mt-2 flex flex-wrap items-center gap-1.5">
            <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
              {estadoDoMes}
            </span>

            {periodo.parcial && (
              <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-medium text-amber-900">
                mês parcial: {periodo.dias_com_dados} de{" "}
                {periodo.dias_no_mes} dias
              </span>
            )}

            {excedente !== null && (
              <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-medium text-emerald-800">
                +{formatarPercentual(excedente)} acima da meta
              </span>
            )}
          </div>

          {comissaoPropria !== null && (
            <p className="mt-2 text-xs text-muted-foreground">
              Sua comissão:{" "}
              <span className="font-semibold tabular-nums text-foreground">
                {formatarMoeda(comissaoPropria)}
              </span>
              <span className="ml-1 text-[10px]">
                (só o seu perfil vê este valor)
              </span>
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
