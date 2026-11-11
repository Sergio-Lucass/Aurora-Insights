"use client";

import { PolarAngleAxis, RadialBar, RadialBarChart } from "recharts";

/**
 * Medidor do atingimento da meta (Recharts).
 *
 * Por que um medidor e não um gráfico de linha: o payload do dashboard não traz
 * série temporal — traz o mês fechado, a meta e comparações entre períodos.
 * Desenhar uma "evolução" a partir do que não existe seria inventar dado. O
 * arco mostra exatamente um número do contrato: `meta.atingimento`.
 *
 * Detalhes deliberados:
 *
 * - a escala vai até 120% da meta, então 100% fica visivelmente antes do fim;
 * - acima de 120% o arco satura (o número continua correto no texto ao lado);
 * - `isAnimationActive={false}` mantém o desenho estável quando o mesmo resumo
 *   é reenviado e evita animação em teste/servidor;
 * - as cores são valores literais porque o Recharts pinta SVG, onde variável
 *   CSS não chega sem `currentColor`. São os tons 600 do emerald/amber/red.
 * - `aria-hidden`: o número está escrito no cartão, então o gráfico é reforço
 *   visual, não a única fonte de informação.
 */

const TAMANHO = 72;
const ESCALA_MAXIMA = 1.2;

export function MedidorDeAtingimento({ atingimento }: { atingimento: number | null }) {
  if (atingimento === null) {
    return (
      <div className="shrink-0 text-[11px] text-muted-foreground">sem meta</div>
    );
  }

  const proporcao = Math.max(0, Math.min(atingimento / ESCALA_MAXIMA, 1));
  const dados = [{ nome: "atingimento", valor: proporcao }];

  return (
    <div
      className="shrink-0"
      style={{ width: TAMANHO, height: TAMANHO }}
      aria-hidden="true"
    >
      <RadialBarChart
        width={TAMANHO}
        height={TAMANHO}
        data={dados}
        innerRadius="72%"
        outerRadius="100%"
        startAngle={90}
        endAngle={-270}
      >
        <PolarAngleAxis type="number" domain={[0, 1]} tick={false} />
        <RadialBar
          dataKey="valor"
          background={{ fill: "hsl(210 40% 90%)" }}
          cornerRadius={8}
          fill={corDoAtingimento(atingimento)}
          isAnimationActive={false}
        />
      </RadialBarChart>
    </div>
  );
}

function corDoAtingimento(atingimento: number): string {
  if (atingimento >= 1) return "#059669"; // emerald-600: bateu a meta
  if (atingimento >= 0.9) return "#d97706"; // amber-600: perto
  return "#dc2626"; // red-600: longe
}
