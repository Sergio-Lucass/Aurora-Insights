import { Download, Menu, Sparkles } from "lucide-react";

import { Button } from "@/components/ui/button";
import { formatarData, formatarMes } from "@/lib/formatacao";
import { descreverEscopo, iniciais, rotuloDoPapel } from "@/lib/perfis";
import type { DashboardResposta, PerfilResposta } from "@/types/api";
import type { EstadoDaBase } from "@/types/chat";

/**
 * Cabeçalho do painel web.
 *
 * Mostra quem está olhando, o recorte autorizado e o estado da base. O nome do
 * perfil vem de `/api/profiles`; o período e a data limite vêm do dashboard
 * calculado. Nada aqui é digitado à mão.
 *
 * Em telas pequenas o botão de menu abre a gaveta de perfis; o botão de exportar
 * continua visível porque é a ação que leva o resumo para fora da tela.
 */
export function CabecalhoDoPainel({
  perfil,
  painel,
  base,
  aoAbrirMenu,
  aoExportar,
  exportacaoDisponivel,
}: {
  perfil: PerfilResposta | null;
  painel: DashboardResposta | null;
  base: EstadoDaBase | null;
  aoAbrirMenu: () => void;
  aoExportar: () => void;
  exportacaoDisponivel: boolean;
}) {
  const periodo = painel?.periodo ?? null;

  const estadoOperacional = periodo
    ? `${formatarMes(periodo.mes)} · ${
        periodo.parcial ? "mês em curso" : "mês fechado"
      }`
    : base
      ? `dados até ${formatarData(base.dataLimite)}`
      : "carregando a base…";

  return (
    <header className="sticky top-0 z-30 flex items-center gap-3 border-b bg-white/95 px-3 py-2.5 backdrop-blur sm:px-5">
      <Button
        variant="ghost"
        size="icon"
        className="shrink-0 lg:hidden"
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
        <h1 className="truncate text-sm font-semibold sm:text-base">
          {perfil?.nome ?? "Aurora Insights"}
        </h1>
        <p className="truncate text-[11px] text-muted-foreground">
          {perfil
            ? `${rotuloDoPapel(perfil.papel)} · ${descreverEscopo(perfil)}`
            : "Painel de gestão"}
          {" · "}
          <span className="inline-flex items-center gap-1">
            <span
              className="size-1.5 rounded-full bg-emerald-500"
              aria-hidden="true"
            />
            {estadoOperacional}
          </span>
        </p>
      </div>

      <Button
        variant="outline"
        size="sm"
        className="shrink-0"
        onClick={aoExportar}
        disabled={!exportacaoDisponivel}
        aria-label="Exportar resumo em texto"
        title={
          exportacaoDisponivel
            ? "Baixar o resumo deste perfil em texto puro"
            : "O resumo precisa carregar antes de exportar"
        }
      >
        <Download className="size-4" aria-hidden="true" />
        <span className="hidden sm:inline">Exportar</span>
      </Button>
    </header>
  );
}
