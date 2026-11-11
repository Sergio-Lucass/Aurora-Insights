import { BlocoDeComparacoes } from "@/components/metrics/bloco-de-comparacoes";
import { CartaoDeDestaque } from "@/components/metrics/cartao-de-destaque";
import { BlocoDeMeta } from "@/components/metrics/bloco-de-meta";
import { FaixaDeIndicadores } from "@/components/dashboard/faixa-de-indicadores";
import { ListaDeAlertas } from "@/components/dashboard/lista-de-alertas";
import { ResumoDaAurora } from "@/components/dashboard/resumo-da-aurora";
import { TabelaDeRanking } from "@/components/dashboard/tabela-de-ranking";
import { formatarData } from "@/lib/formatacao";
import {
  descricaoDaVisao,
  descricaoDoRanking,
  rotuloDoRecorte,
  tituloDaVisao,
  tituloDoRanking,
} from "@/lib/perfis";
import type { DashboardResposta, InsightsResposta } from "@/types/api";

/**
 * Conteúdo do painel já carregado.
 *
 * Separado da orquestração (`PainelDoPerfil`) para ser puro e testável: recebe
 * o payload do backend e monta a experiência de Marcos, Patrícia ou Diego sem
 * fazer requisição. A ordem das seções também é a diferença de leitura entre os
 * perfis:
 *
 * - rede e regional: meta e comparações no topo, ranking completo em seguida;
 * - loja: o mesmo desenho, com o time no lugar das lojas e a comissão no bloco
 *   de meta;
 * - vendedor: sem ranking, com a comissão e a meta pessoal.
 *
 * Nenhum valor é calculado aqui; só formatado e organizado.
 */
export function VisaoDoPainel({
  painel,
  resumo,
  carregandoResumo,
  erroResumo,
  pergunta,
  enviandoResumo,
  aoPerguntar,
  aoTentarNovamente,
}: {
  painel: DashboardResposta;
  resumo: InsightsResposta | null;
  carregandoResumo: boolean;
  erroResumo: string | null;
  pergunta: string | null;
  enviandoResumo: boolean;
  aoPerguntar: (pergunta: string) => void;
  aoTentarNovamente: () => void;
}) {
  const totalNoRanking = painel.ranking.length;
  const limiteDoRanking = painel.escopo.tipo === "rede" ? 10 : totalNoRanking;

  const destaquesPositivos = painel.destaques
    .filter((destaque) => destaque.tipo === "positivo")
    .slice(0, 3);
  const destaquesAtencao = painel.destaques
    .filter((destaque) => destaque.tipo === "atencao")
    .slice(0, 3);

  return (
    <>
      <section className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <p className="text-[11px] font-semibold uppercase tracking-wide text-primary">
            {rotuloDoRecorte(painel.escopo)}
          </p>
          <h2 className="text-xl font-semibold sm:text-2xl">
            {tituloDaVisao(painel.escopo)}
          </h2>
          <p className="text-sm text-muted-foreground">
            {descricaoDaVisao(painel.escopo, totalNoRanking)}
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5">
          <span className="rounded-full border bg-white px-2 py-0.5 text-[11px] font-medium text-slate-700">
            {painel.periodo.parcial ? "Mês em curso" : "Mês fechado"}
          </span>
          <span className="rounded-full border bg-white px-2 py-0.5 text-[11px] font-medium text-slate-700">
            dados até {formatarData(painel.data_limite)}
          </span>
        </div>
      </section>

      <FaixaDeIndicadores indicadores={painel.indicadores} />

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1.15fr)_minmax(340px,0.85fr)]">
        <div className="space-y-4">
          <BlocoDeMeta painel={painel} />
          <BlocoDeComparacoes comparacoes={painel.comparacoes} />
        </div>

        <div className="space-y-4">
          <ListaDeAlertas alertas={painel.alertas} />
          <ResumoDaAurora
            painel={painel}
            insights={resumo}
            carregando={carregandoResumo}
            erro={erroResumo}
            pergunta={pergunta}
            enviando={enviandoResumo}
            aoPerguntar={aoPerguntar}
            aoTentarNovamente={aoTentarNovamente}
          />
        </div>
      </div>

      {totalNoRanking > 0 && (
        <TabelaDeRanking
          ranking={painel.ranking}
          titulo={tituloDoRanking(painel.escopo)}
          descricao={descricaoDoRanking(painel.escopo, totalNoRanking)}
          limiteInicial={limiteDoRanking}
        />
      )}

      {(destaquesPositivos.length > 0 || destaquesAtencao.length > 0) && (
        <div className="grid gap-2 md:grid-cols-2">
          <CartaoDeDestaque tom="positivo" itens={destaquesPositivos} />
          <CartaoDeDestaque tom="atencao" itens={destaquesAtencao} />
        </div>
      )}

      {painel.meta_info.length > 0 && (
        <details className="rounded-xl border bg-white px-3 py-2 text-xs text-muted-foreground">
          <summary className="cursor-pointer font-medium">
            O que este recorte não mostra
          </summary>
          <ul className="mt-1 list-disc space-y-0.5 pl-4">
            {painel.meta_info.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </details>
      )}
    </>
  );
}
