import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/**
 * Cartão de um número do resumo.
 *
 * É o mesmo componente para a meta e para a comissão: rótulo, valor já
 * formatado pelo chamador e um detalhe opcional. Quando existe um gráfico
 * (o medidor de atingimento), ele entra à direita pelo `children` — assim o
 * cartão não precisa saber desenhar nada.
 *
 * O valor chega **formatado**, de `lib/formatacao.ts`; o cartão não converte
 * número nem escolhe unidade. Essa separação é o que mantém a formatação em um
 * lugar só.
 */
export function MetricCard({
  rotulo,
  valor,
  detalhe,
  children,
  className,
}: {
  rotulo: string;
  valor: string;
  detalhe?: string;
  /** Slot para gráfico ou ícone; fica à direita do texto. */
  children?: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex items-center justify-between gap-2 rounded-lg bg-muted/60 px-2.5 py-2",
        className,
      )}
    >
      <div className="min-w-0">
        <p className="text-[11px] uppercase tracking-wide text-muted-foreground">
          {rotulo}
        </p>
        <p className="truncate text-sm font-semibold tabular-nums">{valor}</p>
        {detalhe && (
          <p className="text-[11px] leading-snug text-muted-foreground">{detalhe}</p>
        )}
      </div>
      {children}
    </div>
  );
}
