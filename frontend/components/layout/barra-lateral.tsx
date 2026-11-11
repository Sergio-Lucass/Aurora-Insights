"use client";

import {
  Code2,
  LayoutDashboard,
  MessageSquare,
  MonitorPlay,
  Search,
  Sparkles,
  X,
} from "lucide-react";
import { useState } from "react";

import { formatarData } from "@/lib/formatacao";
import { descreverEscopo, filtrarPerfis, iniciais, rotuloDoPapel } from "@/lib/perfis";
import { cn } from "@/lib/utils";
import type { PerfilResposta } from "@/types/api";
import type { EstadoDaBase } from "@/types/chat";

/**
 * Barra lateral de perfis.
 *
 * A lista vem de `/api/profiles`; este componente não monta escopo nem escolhe
 * quem pode ver o quê. Ele apenas apresenta o que o servidor autorizou, filtra
 * por texto e devolve a escolha.
 *
 * No painel web é a coluna fixa do desktop e a gaveta do celular. O alternador
 * "Dev / Apresentação" mora aqui porque é o cabeçalho do app: no modo
 * apresentação a barra técnica do rodapé some, e a tela fica limpa para a demo
 * de cinco minutos.
 *
 * O rodapé leva à outra superfície (painel ou conversa), sem duplicar a
 * navegação nos dois lugares.
 */
export function BarraLateral({
  perfis,
  ativo,
  aoSelecionar,
  modoApresentacao,
  aoAlternarModo,
  base,
  aoFechar,
  hrefDoModo = "/conversa",
  rotuloDoModo = "Modo conversa",
}: {
  perfis: PerfilResposta[];
  ativo: string | null;
  aoSelecionar: (identificador: string) => void;
  modoApresentacao: boolean;
  aoAlternarModo: () => void;
  base: EstadoDaBase | null;
  /** Presente apenas no drawer mobile: mostra o botão de fechar. */
  aoFechar?: () => void;
  /** Destino da outra superfície; o padrão é a rota de conversa. */
  hrefDoModo?: string;
  /** Rótulo da outra superfície; o padrão é "Modo conversa". */
  rotuloDoModo?: string;
}) {
  const [busca, setBusca] = useState("");
  const visiveis = filtrarPerfis(perfis, busca);
  const atualizadoEm = base
    ? `dados até ${formatarData(base.dataLimite)}`
    : "carregando a base…";
  const IconeDoModo = hrefDoModo === "/" ? LayoutDashboard : MessageSquare;

  return (
    <div className="flex h-full w-full flex-col bg-slate-50/80">
      <header className="border-b px-4 py-4">
        <div className="flex items-center gap-2.5">
          <span className="flex size-9 shrink-0 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm">
            <Sparkles className="size-4" aria-hidden="true" />
          </span>

          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold">Aurora Insights</p>
            <p className="truncate text-[11px] text-muted-foreground">
              Painel de gestão
            </p>
          </div>

          {aoFechar && (
            <button
              type="button"
              onClick={aoFechar}
              className="rounded-md p-1.5 text-slate-500 hover:bg-slate-200/70 hover:text-slate-700"
              aria-label="Fechar lista de perfis"
            >
              <X className="size-4" aria-hidden="true" />
            </button>
          )}
        </div>

        <div
          className="mt-3 grid grid-cols-2 gap-1 rounded-lg bg-slate-200/70 p-1"
          role="group"
          aria-label="Modo de exibição"
        >
          <button
            type="button"
            aria-pressed={!modoApresentacao}
            onClick={() => {
              if (modoApresentacao) aoAlternarModo();
            }}
            className={cn(
              "flex items-center justify-center gap-1.5 rounded-md px-2 py-1 text-[11px] font-medium transition-colors",
              !modoApresentacao
                ? "bg-white text-slate-900 shadow-sm"
                : "text-slate-500 hover:text-slate-700",
            )}
          >
            <Code2 className="size-3.5" aria-hidden="true" />
            Dev
          </button>

          <button
            type="button"
            aria-pressed={modoApresentacao}
            onClick={() => {
              if (!modoApresentacao) aoAlternarModo();
            }}
            className={cn(
              "flex items-center justify-center gap-1.5 rounded-md px-2 py-1 text-[11px] font-medium transition-colors",
              modoApresentacao
                ? "bg-white text-slate-900 shadow-sm"
                : "text-slate-500 hover:text-slate-700",
            )}
          >
            <MonitorPlay className="size-3.5" aria-hidden="true" />
            Apresentação
          </button>
        </div>
      </header>

      <div className="border-b px-3 py-2.5">
        <label htmlFor="busca-de-perfis" className="sr-only">
          Buscar perfil ou recorte
        </label>
        <div className="relative">
          <Search
            className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-slate-400"
            aria-hidden="true"
          />
          <input
            id="busca-de-perfis"
            type="search"
            value={busca}
            onChange={(evento) => setBusca(evento.target.value)}
            placeholder="Buscar perfil ou recorte"
            className="h-9 w-full rounded-lg border border-input bg-white pl-8 pr-3 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
          />
        </div>
      </div>

      <nav
        className="flex-1 overflow-y-auto px-2 pb-4"
        aria-label="Perfis da demonstração"
      >
        <p className="px-2 pb-1 pt-3 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
          Perfis
        </p>

        {perfis.length === 0 ? (
          <p className="px-2 py-6 text-center text-xs text-muted-foreground">
            Carregando perfis…
          </p>
        ) : visiveis.length === 0 ? (
          <p className="px-2 py-6 text-center text-xs text-muted-foreground">
            Nenhum perfil para “{busca}”.
          </p>
        ) : (
          <ul className="space-y-1">
            {visiveis.map((perfil) => {
              const selecionado = perfil.identificador === ativo;

              return (
                <li key={perfil.identificador}>
                  <button
                    type="button"
                    onClick={() => aoSelecionar(perfil.identificador)}
                    aria-current={selecionado ? "true" : undefined}
                    className={cn(
                      "flex w-full items-start gap-2.5 rounded-xl px-2.5 py-2 text-left transition-colors",
                      selecionado
                        ? "bg-white shadow-sm ring-1 ring-slate-200"
                        : "hover:bg-white/70",
                    )}
                  >
                    <span
                      className={cn(
                        "flex size-9 shrink-0 items-center justify-center rounded-full text-xs font-semibold",
                        selecionado
                          ? "bg-primary text-primary-foreground"
                          : "bg-slate-200 text-slate-700",
                      )}
                    >
                      {iniciais(perfil.nome)}
                    </span>

                    <span className="min-w-0 flex-1">
                      <span className="flex items-center gap-1.5">
                        <span className="truncate text-sm font-medium">
                          {perfil.nome}
                        </span>
                        {selecionado && (
                          <span className="ml-auto shrink-0 rounded-full bg-emerald-100 px-1.5 py-0.5 text-[10px] font-medium text-emerald-800">
                            ativo
                          </span>
                        )}
                      </span>

                      <span className="block truncate text-[11px] text-muted-foreground">
                        {rotuloDoPapel(perfil.papel)} · {descreverEscopo(perfil)}
                      </span>

                      <span className="block truncate text-[10px] text-slate-400">
                        {atualizadoEm}
                      </span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </nav>

      <footer className="border-t px-3 py-2">
        <a
          href={hrefDoModo}
          className="flex items-center gap-1.5 rounded-md px-2 py-1.5 text-[11px] font-medium text-slate-600 transition-colors hover:bg-white/70 hover:text-slate-900"
        >
          <IconeDoModo className="size-3.5" aria-hidden="true" />
          {rotuloDoModo}
        </a>
      </footer>
    </div>
  );
}
