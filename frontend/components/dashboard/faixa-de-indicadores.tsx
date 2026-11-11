import { CartaoDeIndicador } from "@/components/metrics/cartao-de-indicador";
import type { IndicadorResposta } from "@/types/api";

/**
 * Faixa de indicadores do painel.
 *
 * A escolha das chaves é fixa e só usa o que o backend manda: valor vendido,
 * vendas, atendimentos, ticket médio, P.A. e conversão. Peças, preço médio e
 * peças por atendimento continuam no payload e aparecem no resumo/exportação;
 * a faixa não inventa indicador nem recalcula nenhum.
 */
const CHAVES_DA_FAIXA = [
  "valor_vendido",
  "vendas",
  "atendimentos",
  "ticket_medio",
  "pa",
  "conversao",
] as const;

export function FaixaDeIndicadores({
  indicadores,
}: {
  indicadores: IndicadorResposta[];
}) {
  const porChave = new Map(
    indicadores.map((indicador) => [indicador.chave, indicador]),
  );

  const visiveis = CHAVES_DA_FAIXA.map((chave) => porChave.get(chave)).filter(
    (indicador): indicador is IndicadorResposta => indicador !== undefined,
  );

  if (visiveis.length === 0) return null;

  return (
    <section aria-label="Indicadores do período">
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 xl:grid-cols-6">
        {visiveis.map((indicador) => (
          <CartaoDeIndicador key={indicador.chave} indicador={indicador} />
        ))}
      </div>
    </section>
  );
}
