"use client";

import { Search } from "lucide-react";
import { useMemo, useState } from "react";

import {
  formatarInteiro,
  formatarMoeda,
  formatarPercentual,
} from "@/lib/formatacao";
import { filtrarRanking, recortarRanking } from "@/lib/ranking";
import { cn } from "@/lib/utils";
import type { RankingResposta } from "@/types/api";

/**
 * Tabela do ranking do recorte.
 *
 * O backend já entrega a lista ordenada por atingimento e com a posição de cada
 * loja/vendedor. Aqui só há apresentação: busca, recorte inicial e barras de
 * atingimento. Nenhum valor é recalculado.
 *
 * Por que não um gráfico: o payload não tem série temporal. Uma linha ligando
 * "posições" inventaria uma tendência que não existe; a barra de cada linha
 * mostra o mesmo atingimento que o número ao lado.
 *
 * Em telas pequenas, as colunas "Meta" e "Dias" saem; nome, realizado e
 * atingimento continuam legíveis sem rolagem horizontal.
 */
export function TabelaDeRanking({
  ranking,
  titulo,
  descricao,
  limiteInicial = 10,
}: {
  ranking: RankingResposta[];
  titulo: string;
  descricao: string;
  limiteInicial?: number;
}) {
  const [busca, setBusca] = useState("");
  const [mostrarTodos, setMostrarTodos] = useState(false);

  const filtrado = useMemo(
    () => filtrarRanking(ranking, busca),
    [ranking, busca],
  );
  const visiveis = useMemo(
    () => recortarRanking(ranking, busca, limiteInicial, mostrarTodos),
    [ranking, busca, limiteInicial, mostrarTodos],
  );

  if (ranking.length === 0) return null;

  const temBusca = busca.trim().length > 0;
  const podeExpandir = !temBusca && ranking.length > limiteInicial;
  const tipoDeItem = ranking[0]?.tipo === "vendedor" ? "vendedor" : "loja";
  const rotuloItem = tipoDeItem === "vendedor" ? "Vendedor" : "Loja";
  const rotuloPlural = tipoDeItem === "vendedor" ? "vendedores" : "lojas";

  return (
    <section aria-label={titulo} className="rounded-xl border bg-white p-3">
      <header className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <h3 className="text-sm font-semibold">{titulo}</h3>
          <p className="text-[11px] text-muted-foreground">{descricao}</p>
        </div>

        <div className="relative w-full sm:w-56">
          <label htmlFor="busca-no-ranking" className="sr-only">
            Buscar no ranking
          </label>
          <Search
            className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-slate-400"
            aria-hidden="true"
          />
          <input
            id="busca-no-ranking"
            type="search"
            value={busca}
            onChange={(evento) => setBusca(evento.target.value)}
            placeholder={`Buscar ${rotuloItem.toLowerCase()} ou código`}
            className="h-9 w-full rounded-lg border border-input bg-white pl-8 pr-3 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
          />
        </div>
      </header>

      <div className="mt-2 max-h-[560px] overflow-y-auto rounded-lg border">
        <table className="w-full text-sm">
          <caption className="sr-only">{titulo}</caption>
          <thead className="sticky top-0 z-10 bg-slate-50 text-left text-[10px] uppercase tracking-wide text-muted-foreground">
            <tr>
              <th scope="col" className="w-10 px-2 py-2 text-right">
                #
              </th>
              <th scope="col" className="px-2 py-2">
                {rotuloItem}
              </th>
              <th scope="col" className="px-2 py-2 text-right">
                Realizado
              </th>
              <th
                scope="col"
                className="hidden px-2 py-2 text-right md:table-cell"
              >
                Meta
              </th>
              <th scope="col" className="px-2 py-2">
                Atingimento
              </th>
              <th
                scope="col"
                className="hidden px-2 py-2 text-right sm:table-cell"
              >
                Dias
              </th>
            </tr>
          </thead>

          <tbody className="divide-y">
            {visiveis.map((item) => {
              const proporcao =
                item.atingimento === null
                  ? 0
                  : Math.min(Math.max(item.atingimento, 0), 1) * 100;
              const corDaBarra =
                item.atingimento === null
                  ? "bg-slate-300"
                  : item.atingimento >= 1
                    ? "bg-emerald-500"
                    : item.atingimento >= 0.9
                      ? "bg-amber-500"
                      : "bg-red-500";

              return (
                <tr
                  key={`${item.tipo}-${item.referencia}`}
                  data-linha-ranking="true"
                  className="align-middle"
                >
                  <td className="px-2 py-2 text-right text-[11px] tabular-nums text-muted-foreground">
                    {item.posicao}
                  </td>

                  <td className="min-w-0 px-2 py-2">
                    <p className="truncate text-[13px] font-medium">
                      {item.nome}
                    </p>
                    <p className="truncate text-[10px] text-muted-foreground">
                      {item.referencia}
                    </p>
                  </td>

                  <td className="whitespace-nowrap px-2 py-2 text-right text-[13px] tabular-nums">
                    {formatarMoeda(item.valor_vendido)}
                  </td>

                  <td className="hidden whitespace-nowrap px-2 py-2 text-right text-[13px] tabular-nums md:table-cell">
                    {formatarMoeda(item.meta_valor)}
                  </td>

                  <td className="px-2 py-2">
                    <div className="flex items-center gap-2">
                      <span className="w-12 text-right text-[12px] font-semibold tabular-nums">
                        {formatarPercentual(item.atingimento)}
                      </span>
                      <span
                        className="hidden h-1.5 w-16 overflow-hidden rounded-full bg-slate-100 sm:block"
                        aria-hidden="true"
                      >
                        <span
                          className={cn("block h-full rounded-full", corDaBarra)}
                          style={{ width: `${proporcao}%` }}
                        />
                      </span>
                    </div>
                  </td>

                  <td className="hidden whitespace-nowrap px-2 py-2 text-right text-[12px] tabular-nums text-muted-foreground sm:table-cell">
                    {formatarInteiro(item.dias_com_dados)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>

        {visiveis.length === 0 && (
          <p className="p-4 text-center text-xs text-muted-foreground">
            Nenhum item para “{busca}”.
          </p>
        )}
      </div>

      <footer className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-muted-foreground">
        <span>
          {temBusca
            ? `${filtrado.length} resultado(s)`
            : `${ranking.length} ${rotuloPlural} no total`}
        </span>

        {podeExpandir && (
          <button
            type="button"
            onClick={() => setMostrarTodos((atual) => !atual)}
            className="rounded-md px-2 py-1 font-medium text-primary hover:bg-primary/5"
          >
            {mostrarTodos ? "Mostrar menos" : `Ver todas as ${ranking.length}`}
          </button>
        )}
      </footer>
    </section>
  );
}
