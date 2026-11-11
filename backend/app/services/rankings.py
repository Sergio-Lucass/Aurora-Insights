"""Construção do ranking de um painel — polimorfismo por tipo de escopo.

O ranking muda de **natureza** conforme o escopo:

- rede, regional e lista de lojas → ranking **de lojas**;
- loja única (o gerente) → ranking **de vendedores** daquela loja;
- vendedor (visão própria) → **nenhum** ranking: comparar com colegas exporia o
  desempenho deles, e o briefing diz que ele não pode ver isso.

Antes, isso era um ``if`` no meio de ``montar_painel`` com dois blocos de
montagem de dicionário quase idênticos. Aqui cada natureza vira uma classe com
o mesmo contrato (``construir``), e o catálogo ``CONSTRUTORES`` decide qual
responde a cada tipo de escopo.

Ganho concreto: incluir no futuro um ranking por regional (para a diretoria) ou
por vendedor dentro da regional é uma classe nova registrada no dicionário; o
código existente não muda.

Regras de negócio preservadas
-----------------------------
- só entra no ranking quem tem meta no mês, porque o ranking é de **atingimento**
  (lojas sem meta, e o gerente — que vende mas não tem meta individual — ficam
  fora);
- só entra quem tem dado no período (loja fechada no mês não aparece com zero);
- a ordenação é decrescente por atingimento e, em empate, por valor vendido;
- nenhum item carrega comissão.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Final

from app.data.loader import DadosAurora
from app.erros import EscopoInvalido
from app.services import metricas
from app.services.perfis import Perfil


class ConstrutorDeRanking(ABC):
    """Contrato comum: dado o perfil, devolve a lista ordenada de itens."""

    tipo_item: str

    @abstractmethod
    def construir(
        self,
        dados: DadosAurora,
        perfil: Perfil,
        mes: str,
        data_limite: date,
    ) -> list[dict[str, object]]:
        """Devolve os itens já posicionados (``posicao`` começa em 1)."""


class RankingDeLojas(ConstrutorDeRanking):
    """Ranking de lojas, opcionalmente restrito às lojas do perfil."""

    tipo_item = "loja"

    def construir(
        self,
        dados: DadosAurora,
        perfil: Perfil,
        mes: str,
        data_limite: date,
    ) -> list[dict[str, object]]:
        linhas = metricas.por_loja(dados, mes, data_limite)

        # Na rede, `perfil.lojas` já é o cadastro inteiro; filtrar seria apenas
        # custo. Regional e lista de lojas precisam do recorte explícito.
        if perfil.tipo_escopo in ("regional", "lojas"):
            permitidas = set(perfil.lojas)
            linhas = [linha for linha in linhas if linha["loja_id"] in permitidas]

        # Sem atingimento não há posição: é o caso de loja sem meta no mês.
        linhas = [linha for linha in linhas if linha["atingimento"] is not None]
        linhas.sort(
            key=lambda linha: (linha["atingimento"], linha["valor_vendido"]),
            reverse=True,
        )

        return [
            {
                "posicao": posicao,
                "tipo": self.tipo_item,
                "referencia": linha["loja_id"],
                "nome": linha["nome"],
                "valor_vendido": linha["valor_vendido"],
                "meta_valor": linha["meta_valor"],
                "atingimento": linha["atingimento"],
                "dias_com_dados": linha["dias_com_dados"],
                "dias_escalados": None,
            }
            for posicao, linha in enumerate(linhas, start=1)
        ]


class RankingDeVendedores(ConstrutorDeRanking):
    """Ranking dos vendedores de uma loja, só quem tem meta individual."""

    tipo_item = "vendedor"

    def construir(
        self,
        dados: DadosAurora,
        perfil: Perfil,
        mes: str,
        data_limite: date,
    ) -> list[dict[str, object]]:
        if not perfil.lojas:
            # Falha fechado: escopo de loja sem loja resolveria para "nenhuma",
            # e um ranking vazio seria lido como "loja sem vendedores".
            raise EscopoInvalido(
                f"escopo {perfil.escopo!r} não identifica nenhuma loja"
            )

        linhas = metricas.por_vendedor(dados, perfil.lojas[0], mes, data_limite)
        linhas = [
            linha
            for linha in linhas
            # O gerente vende, mas não tem meta individual: entrar no ranking de
            # atingimento misturaria dois conceitos diferentes.
            if linha["cargo"] == "vendedor" and linha["meta_valor"] is not None
        ]
        linhas.sort(
            key=lambda linha: (linha["atingimento"], linha["valor_vendido"]),
            reverse=True,
        )

        return [
            {
                "posicao": posicao,
                "tipo": self.tipo_item,
                "referencia": linha["vendedor_id"],
                "nome": linha["nome"],
                "valor_vendido": linha["valor_vendido"],
                "meta_valor": linha["meta_valor"],
                "atingimento": linha["atingimento"],
                "dias_com_dados": linha["dias_com_dados"],
                "dias_escalados": linha["dias_escalados"],
            }
            for posicao, linha in enumerate(linhas, start=1)
        ]


class SemRanking(ConstrutorDeRanking):
    """Visão do próprio vendedor: devolve lista vazia, de propósito.

    Lista vazia aqui não significa "sem dados": significa "esta visão não compara
    pessoas". O briefing é explícito — o vendedor não pode ver a comissão nem o
    desempenho do colega. Um ranking com um único item (a própria pessoa) também
    seria errado: viraria "melhor desempenho" de si mesma nos destaques.

    Por isso a classe é explícita no catálogo em vez de um ``if`` no chamador: a
    ausência de ranking é decisão de produto, não efeito colateral.
    """

    tipo_item = "vendedor"

    def construir(
        self,
        dados: DadosAurora,
        perfil: Perfil,
        mes: str,
        data_limite: date,
    ) -> list[dict[str, object]]:
        return []


# Tipo de escopo -> construtor. As chaves são exatamente os valores que
# `Perfil.tipo_escopo` assume hoje.
CONSTRUTORES: Final[dict[str, ConstrutorDeRanking]] = {
    "rede": RankingDeLojas(),
    "regional": RankingDeLojas(),
    "lojas": RankingDeLojas(),
    "loja": RankingDeVendedores(),
    "vendedor": SemRanking(),
}


def construir_ranking(
    dados: DadosAurora,
    perfil: Perfil,
    mes: str,
    data_limite: date,
) -> list[dict[str, object]]:
    """Despacha para o construtor do tipo de escopo do perfil.

    Um tipo sem construtor é erro de programação, não caso de uso: falha fechado
    em vez de devolver lista vazia (que a interface leria como "sem dados").
    """
    construtor = CONSTRUTORES.get(perfil.tipo_escopo)
    if construtor is None:
        raise EscopoInvalido(
            f"tipo de escopo sem ranking definido: {perfil.tipo_escopo!r}"
        )
    return construtor.construir(dados, perfil, mes, data_limite)
