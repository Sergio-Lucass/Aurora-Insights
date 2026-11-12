"use client";

import { RotateCcw, TriangleAlert } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";

import { CabecalhoDoPainel } from "@/components/dashboard/cabecalho-do-painel";
import { VisaoDoPainel } from "@/components/dashboard/visao-do-painel";
import { BarraLateral } from "@/components/layout/barra-lateral";
import { Button } from "@/components/ui/button";
import { baixarResumo } from "@/lib/exportar";
import { perfilInicial } from "@/lib/perfis";
import { mensagemDeErro } from "@/services/api";
import {
  listarPerfisDisponiveis,
  obterEstadoDaBase,
  obterPainelDoPerfil,
  obterResumoDoPerfil,
} from "@/services/chat";
import type {
  DashboardResposta,
  InsightsResposta,
  PerfilResposta,
} from "@/types/api";
import type { EstadoDaBase } from "@/types/chat";

/**
 * Painel web por perfil.
 *
 * Este componente concentra a orquestração da tela: perfis, painel calculado e
 * texto do resumo. A separação de carregamento é deliberada — o painel aparece
 * assim que `/api/dashboard` responde, e a IA pode levar segundos sem bloquear
 * KPIs, meta, ranking e alertas.
 *
 * Cada perfil tem a própria entrada em cache. Trocar de perfil na demonstração
 * não refaz uma chamada já concluída e não mistura números de recortes
 * diferentes. O escopo continua sendo resolvido pelo servidor: a tela só usa o
 * que `/api/profiles` e `/api/dashboard` devolveram.
 *
 * O conteúdo já carregado vive em `VisaoDoPainel`, que é puro e testável. A
 * rota `/conversa` preserva o simulador de WhatsApp; o painel é a superfície
 * principal para os gestores. A URL aceita `?perfil=<identificador>` para abrir
 * direto o recorte pedido — é o destino do chip de navegação da conversa.
 */

type Status = "carregando" | "pronto" | "erro";

export function PainelDoPerfil() {
  const [perfis, setPerfis] = useState<PerfilResposta[]>([]);
  const [base, setBase] = useState<EstadoDaBase | null>(null);
  const [statusPerfis, setStatusPerfis] = useState<Status>("carregando");
  const [erroPerfis, setErroPerfis] = useState<string | null>(null);

  const [perfilAtivo, setPerfilAtivo] = useState<string | null>(null);
  const [paineis, setPaineis] = useState<Record<string, DashboardResposta>>({});
  const [errosPainel, setErrosPainel] = useState<Record<string, string | null>>(
    {},
  );

  const [insightsPorPerfil, setInsightsPorPerfil] = useState<
    Record<string, InsightsResposta>
  >({});
  const [statusResumo, setStatusResumo] = useState<Record<string, Status>>({});
  const [errosResumo, setErrosResumo] = useState<Record<string, string | null>>(
    {},
  );
  const [perguntasPorPerfil, setPerguntasPorPerfil] = useState<
    Record<string, string | null>
  >({});
  const [enviandoResumoEm, setEnviandoResumoEm] = useState<string | null>(null);

  const [menuAberto, setMenuAberto] = useState(false);

  /** Evita chamada duplicada quando o React reexecuta o efeito (StrictMode). */
  const emAndamento = useRef(new Set<string>());
  /** Perfis já carregados — sucesso ou erro — para não repetir em loop. */
  const paineisCarregados = useRef(new Set<string>());
  const resumosCarregados = useRef(new Set<string>());

  const carregarTudo = useCallback(async () => {
    setStatusPerfis("carregando");
    setErroPerfis(null);
    try {
      const [lista, estado] = await Promise.all([
        listarPerfisDisponiveis(),
        obterEstadoDaBase(),
      ]);

      // Lido no efeito, e não com `useSearchParams`, para o painel continuar
      // renderizável no servidor e nos testes sem um limite de Suspense.
      const pedido =
        typeof window === "undefined"
          ? null
          : new URLSearchParams(window.location.search).get("perfil");

      setPerfis(lista.perfis);
      setBase(estado);
      setPerfilAtivo((atual) => atual ?? perfilInicial(lista.perfis, pedido));
      setStatusPerfis("pronto");
    } catch (erro) {
      setErroPerfis(mensagemDeErro(erro));
      setStatusPerfis("erro");
    }
  }, []);

  const carregarPainel = useCallback(async (perfil: string) => {
    const chave = `painel:${perfil}`;
    if (
      paineisCarregados.current.has(perfil) ||
      emAndamento.current.has(chave)
    ) {
      return;
    }

    emAndamento.current.add(chave);
    setErrosPainel((atual) => ({ ...atual, [perfil]: null }));

    try {
      const painel = await obterPainelDoPerfil(perfil);
      paineisCarregados.current.add(perfil);
      setPaineis((atual) => ({ ...atual, [perfil]: painel }));
    } catch (erro) {
      paineisCarregados.current.add(perfil);
      setErrosPainel((atual) => ({
        ...atual,
        [perfil]: mensagemDeErro(erro),
      }));
    } finally {
      emAndamento.current.delete(chave);
    }
  }, []);

  const carregarResumo = useCallback(
    async (perfil: string, pergunta?: string | null) => {
      const chave = `resumo:${perfil}`;
      if (
        resumosCarregados.current.has(perfil) ||
        emAndamento.current.has(chave)
      ) {
        return;
      }

      emAndamento.current.add(chave);
      setStatusResumo((atual) => ({ ...atual, [perfil]: "carregando" }));
      setErrosResumo((atual) => ({ ...atual, [perfil]: null }));

      try {
        const resumo = await obterResumoDoPerfil(perfil, pergunta ?? null);
        resumosCarregados.current.add(perfil);
        setInsightsPorPerfil((atual) => ({ ...atual, [perfil]: resumo }));
        setStatusResumo((atual) => ({ ...atual, [perfil]: "pronto" }));
      } catch (erro) {
        resumosCarregados.current.add(perfil);
        setErrosResumo((atual) => ({
          ...atual,
          [perfil]: mensagemDeErro(erro),
        }));
        setStatusResumo((atual) => ({ ...atual, [perfil]: "erro" }));
      } finally {
        emAndamento.current.delete(chave);
      }
    },
    [],
  );

  useEffect(() => {
    void carregarTudo();
  }, [carregarTudo]);

  useEffect(() => {
    if (!perfilAtivo) return;
    void carregarPainel(perfilAtivo);
    void carregarResumo(perfilAtivo);
  }, [perfilAtivo, carregarPainel, carregarResumo]);

  const perguntar = useCallback(
    async (texto: string) => {
      if (!perfilAtivo || enviandoResumoEm === perfilAtivo) return;

      const perfil = perfilAtivo;
      setPerguntasPorPerfil((atual) => ({ ...atual, [perfil]: texto }));
      setEnviandoResumoEm(perfil);
      setErrosResumo((atual) => ({ ...atual, [perfil]: null }));

      try {
        const resumo = await obterResumoDoPerfil(perfil, texto);
        resumosCarregados.current.add(perfil);
        setInsightsPorPerfil((atual) => ({ ...atual, [perfil]: resumo }));
        setStatusResumo((atual) => ({ ...atual, [perfil]: "pronto" }));
      } catch (erro) {
        setErrosResumo((atual) => ({
          ...atual,
          [perfil]: mensagemDeErro(erro),
        }));
      } finally {
        setEnviandoResumoEm((atual) => (atual === perfil ? null : atual));
      }
    },
    [perfilAtivo, enviandoResumoEm],
  );

  const tentarPainel = useCallback(() => {
    if (!perfilAtivo) return;
    paineisCarregados.current.delete(perfilAtivo);
    void carregarPainel(perfilAtivo);
  }, [perfilAtivo, carregarPainel]);

  const perfilSelecionado =
    perfis.find((perfil) => perfil.identificador === perfilAtivo) ?? null;
  const painelAtual = perfilAtivo ? (paineis[perfilAtivo] ?? null) : null;
  const resumoAtual = perfilAtivo
    ? (insightsPorPerfil[perfilAtivo] ?? null)
    : null;
  const perguntaAtual = perfilAtivo
    ? (perguntasPorPerfil[perfilAtivo] ?? null)
    : null;

  const erroDoPainel = perfilAtivo
    ? (errosPainel[perfilAtivo] ?? null)
    : null;
  const statusDoResumo = perfilAtivo
    ? (statusResumo[perfilAtivo] ?? "carregando")
    : "carregando";
  const erroDoResumo = perfilAtivo
    ? (errosResumo[perfilAtivo] ?? null)
    : null;
  const enviandoResumo =
    perfilAtivo !== null && enviandoResumoEm === perfilAtivo;

  const exportacaoDisponivel = painelAtual !== null && resumoAtual !== null;

  const tentarResumo = useCallback(() => {
    if (!perfilAtivo) return;
    resumosCarregados.current.delete(perfilAtivo);
    void carregarResumo(perfilAtivo, perguntaAtual);
  }, [perfilAtivo, perguntaAtual, carregarResumo]);

  const exportar = useCallback(() => {
    if (!painelAtual || !resumoAtual) return;
    baixarResumo(painelAtual, resumoAtual);
  }, [painelAtual, resumoAtual]);

  const selecionarPerfil = useCallback((identificador: string) => {
    setPerfilAtivo(identificador);
    setMenuAberto(false);
  }, []);

  const conteudo = (() => {
    if (statusPerfis === "erro") {
      return (
        <section className="rounded-xl border border-red-200 bg-red-50/70 p-4">
          <p className="flex items-center gap-1.5 text-sm font-semibold text-red-900">
            <TriangleAlert className="size-4" aria-hidden="true" />
            Não foi possível carregar a base.
          </p>
          <p className="mt-1 text-xs text-red-900/80">{erroPerfis}</p>
          <Button
            variant="outline"
            size="sm"
            className="mt-3"
            onClick={() => void carregarTudo()}
          >
            <RotateCcw className="size-4" aria-hidden="true" />
            Tentar novamente
          </Button>
        </section>
      );
    }

    if (statusPerfis === "carregando") {
      return <EsqueletoDoPainel />;
    }

    if (!perfilAtivo) {
      return (
        <p className="rounded-xl border bg-white p-4 text-sm text-muted-foreground">
          Nenhum perfil disponível na demonstração.
        </p>
      );
    }

    if (erroDoPainel && !painelAtual) {
      return (
        <section className="rounded-xl border border-red-200 bg-red-50/70 p-4">
          <p className="flex items-center gap-1.5 text-sm font-semibold text-red-900">
            <TriangleAlert className="size-4" aria-hidden="true" />
            Não foi possível carregar o painel deste perfil.
          </p>
          <p className="mt-1 text-xs text-red-900/80">{erroDoPainel}</p>
          <Button
            variant="outline"
            size="sm"
            className="mt-3"
            onClick={tentarPainel}
          >
            <RotateCcw className="size-4" aria-hidden="true" />
            Tentar novamente
          </Button>
        </section>
      );
    }

    if (!painelAtual) {
      return <EsqueletoDoPainel />;
    }

    return (
      <VisaoDoPainel
        painel={painelAtual}
        resumo={resumoAtual}
        carregandoResumo={statusDoResumo === "carregando"}
        erroResumo={erroDoResumo}
        pergunta={perguntaAtual}
        enviandoResumo={enviandoResumo}
        aoPerguntar={(texto) => {
          void perguntar(texto);
        }}
        aoTentarNovamente={tentarResumo}
      />
    );
  })();

  const propsDaBarra = {
    perfis,
    ativo: perfilAtivo,
    aoSelecionar: selecionarPerfil,
    base,
  };

  return (
    <div className="min-h-dvh bg-slate-100">
      <div className="mx-auto flex min-h-dvh w-full max-w-[1600px]">
        <aside className="hidden w-[280px] shrink-0 border-r bg-slate-50/80 lg:block">
          <div className="sticky top-0 h-dvh">
            <BarraLateral {...propsDaBarra} />
          </div>
        </aside>

        {menuAberto && (
          <div className="fixed inset-0 z-50 flex lg:hidden">
            <div
              className="absolute inset-0 bg-slate-900/40"
              onClick={() => setMenuAberto(false)}
              aria-hidden="true"
            />
            <aside className="relative z-10 flex h-full w-[86%] max-w-[320px] bg-white shadow-xl">
              <BarraLateral
                {...propsDaBarra}
                aoFechar={() => setMenuAberto(false)}
              />
            </aside>
          </div>
        )}

        <div className="flex min-w-0 flex-1 flex-col">
          <CabecalhoDoPainel
            perfil={perfilSelecionado}
            painel={painelAtual}
            base={base}
            aoAbrirMenu={() => setMenuAberto(true)}
            aoExportar={exportar}
            exportacaoDisponivel={exportacaoDisponivel}
          />

          <main className="mx-auto w-full max-w-[1440px] flex-1 space-y-4 p-4 sm:p-6">
            {conteudo}
          </main>
        </div>
      </div>
    </div>
  );
}

/**
 * Esqueleto do painel.
 *
 * Ocupa o mesmo espaço das seções reais para a tela não pular quando os dados
 * chegam. `aria-busy` avisa o leitor de tela que a região ainda está carregando.
 */
function EsqueletoDoPainel() {
  return (
    <div
      className="space-y-4"
      aria-busy="true"
      aria-label="Carregando o painel"
    >
      <div className="h-16 animate-pulse rounded-xl bg-white/70" />

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 xl:grid-cols-6">
        {Array.from({ length: 6 }).map((_, indice) => (
          <div
            key={indice}
            className="h-24 animate-pulse rounded-xl bg-white/70"
          />
        ))}
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.15fr_0.85fr]">
        <div className="h-72 animate-pulse rounded-xl bg-white/70" />
        <div className="h-72 animate-pulse rounded-xl bg-white/70" />
      </div>

      <div className="h-64 animate-pulse rounded-xl bg-white/70" />
    </div>
  );
}
