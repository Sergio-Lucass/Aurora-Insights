import { Download, Menu, Sparkles } from "lucide-react";

import { Button } from "@/components/ui/button";
import { formatarData, formatarMes } from "@/lib/formatacao";
import { iniciais } from "@/lib/perfis";
import type { PerfilResposta, PeriodoResposta } from "@/types/api";
import type { EstadoDaBase } from "@/types/chat";

/**
 * Cabeçalho da janela de conversa.
 *
 * Mostra quem está falando (o perfil ativo, que é o recorte dos números), o
 * estado operacional e a ação de exportar. O estado não é decorativo: enquanto o
 * painel não chegou, diz até que data a base vai; depois, o mês consolidado.
 * Nada aqui é digitado à mão — sai do `periodo` do payload ou do health.
 */
export function CabecalhoDoChat({
  perfil,
  periodo,
  base,
  aoAbrirMenu,
  aoExportar,
  exportacaoDisponivel,
}: {
  perfil: PerfilResposta | null;
  periodo: PeriodoResposta | null;
  base: EstadoDaBase | null;
  aoAbrirMenu: () => void;
  aoExportar: () => void;
  exportacaoDisponivel: boolean;
}) {
  const estadoOperacional = periodo
    ? `dados consolidados de ${formatarMes(periodo.mes)}`
    : base
      ? `dados até ${formatarData(base.dataLimite)}`
      : "carregando a base…";

  return (
    <header className="flex items-center gap-3 border-b bg-white px-3 py-2.5 sm:px-4">
      <Button
        variant="ghost"
        size="icon"
        className="shrink-0"
        onClick={aoAbrirMenu}
        aria-label="Abrir lista de perfis"
      >
        <Menu className="size-5" />
      </Button>

      <span
        className="flex size-9 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-semibold text-primary"
        aria-hidden="true"
      >
        {perfil ? iniciais(perfil.nome) : <Sparkles className="size-4" />}
      </span>

      <div className="min-w-0 flex-1">
        <h1 className="truncate text-sm font-semibold">
          {perfil?.nome ?? "Aurora Insights"}
        </h1>
        <p className="flex items-center gap-1.5 text-[11px] text-muted-foreground">
          <span
            className="size-1.5 shrink-0 rounded-full bg-emerald-500"
            aria-hidden="true"
          />
          <span className="truncate">
            online · {estadoOperacional}
          </span>
        </p>
      </div>

      <Button
        variant="outline"
        size="icon"
        className="shrink-0"
        onClick={aoExportar}
        disabled={!exportacaoDisponivel}
        aria-label="Exportar resumo em texto"
        title={
          exportacaoDisponivel
            ? "Baixar o resumo deste perfil em texto puro"
            : "Gere um resumo antes de exportar"
        }
      >
        <Download className="size-4" aria-hidden="true" />
      </Button>
    </header>
  );
}
