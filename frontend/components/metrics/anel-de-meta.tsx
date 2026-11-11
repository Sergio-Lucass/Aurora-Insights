import { formatarPercentual } from "@/lib/formatacao";

/**
 * Anel de atingimento da meta em SVG semântico.
 *
 * Por que SVG à mão e não uma biblioteca de gráfico: o desenho é um único arco,
 * sem eixo, sem tooltip e sem animação. `stroke-dasharray` +
 * `stroke-dashoffset` resolvem isso em 20 linhas, sem 80 kB de JavaScript no
 * bundle da demo — e o resultado é um elemento com `role="img"` e
 * `aria-label`, o que um canvas de biblioteca não dá de graça.
 *
 * Regras:
 *
 * - a escala vai de 0 a 100% da meta; acima disso o arco satura cheio e o
 *   excedente aparece como texto ao lado (um anel de 103% ficaria com 86% de
 *   volta e pareceria pior que 96% — a leitura visual mentiria);
 * - `null` significa "sem meta para este recorte", nunca zero;
 * - a porcentagem fica no centro exato, em texto selecionável, e não dentro do
 *   `<svg>`: assim ela usa a tipografia e a acessibilidade da página.
 */

const TAMANHO = 132;
const TRACO = 12;
const RAIO = (TAMANHO - TRACO) / 2;
const CIRCUNFERENCIA = 2 * Math.PI * RAIO;

export function AnelDeMeta({ atingimento }: { atingimento: number | null }) {
  if (atingimento === null) {
    return (
      <div
        className="flex size-[132px] shrink-0 items-center justify-center rounded-full border-4 border-dashed border-slate-200 text-xs text-muted-foreground"
        aria-label="Sem meta para este recorte"
      >
        sem meta
      </div>
    );
  }

  const proporcao = Math.min(Math.max(atingimento, 0), 1);
  const deslocamento = CIRCUNFERENCIA * (1 - proporcao);
  const rotulo = formatarPercentual(atingimento);

  return (
    <div
      className="relative shrink-0"
      style={{ width: TAMANHO, height: TAMANHO }}
    >
      <svg
        viewBox={`0 0 ${TAMANHO} ${TAMANHO}`}
        width={TAMANHO}
        height={TAMANHO}
        role="img"
        aria-label={`Atingimento da meta: ${rotulo}`}
        className="-rotate-90"
      >
        {/* Trilho: mostra o quanto falta mesmo quando o arco está cheio. */}
        <circle
          cx={TAMANHO / 2}
          cy={TAMANHO / 2}
          r={RAIO}
          fill="none"
          stroke="#e2e8f0"
          strokeWidth={TRACO}
        />
        <circle
          cx={TAMANHO / 2}
          cy={TAMANHO / 2}
          r={RAIO}
          fill="none"
          stroke={corDoAtingimento(atingimento)}
          strokeWidth={TRACO}
          strokeLinecap="round"
          strokeDasharray={CIRCUNFERENCIA}
          strokeDashoffset={deslocamento}
        />
      </svg>

      <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-xl font-semibold tabular-nums">{rotulo}</span>
        <span className="text-[10px] uppercase tracking-wide text-muted-foreground">
          da meta
        </span>
      </div>
    </div>
  );
}

function corDoAtingimento(atingimento: number): string {
  if (atingimento >= 1) return "#10b981"; // emerald-500: meta batida
  if (atingimento >= 0.9) return "#f59e0b"; // amber-500: perto
  return "#ef4444"; // red-500: longe
}
