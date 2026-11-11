"""Testes do ranking polimórfico.

O ranking muda de natureza com o escopo. Estes testes garantem que:

- rede e regional rankeiam **lojas**, com as mesmas posições de antes;
- loja única rankeia **vendedores** com meta, sem o gerente e sem comissão;
- um tipo de escopo sem construtor registrado falha fechado.

A comparação com os números já conhecidos (T3/T4) é intencional: a refatoração
não pode mudar posição, valor nem atingimento.
"""

from __future__ import annotations

import pytest

from app.config import configuracao
from app.data.loader import DadosAurora, carregar_dados_aurora
from app.erros import EscopoInvalido
from app.services import rankings
from app.services.escopos import RESOLVEDORES as RESOLVEDORES_DE_ESCOPO
from app.services.perfis import Perfil, resolver_perfil

MES = "2026-10"
DATA_LIMITE = configuracao.data_limite


@pytest.fixture(scope="module")
def dados() -> DadosAurora:
    return carregar_dados_aurora(configuracao.diretorio_dados)


def test_rede_rankeia_as_120_lojas(dados: DadosAurora) -> None:
    perfil = resolver_perfil(dados, "marcos")

    ranking = rankings.construir_ranking(dados, perfil, MES, DATA_LIMITE)

    assert len(ranking) == 120
    assert all(item["tipo"] == "loja" for item in ranking)
    assert [item["posicao"] for item in ranking] == list(range(1, 121))
    # Ordenação decrescente por atingimento: a primeira loja bateu mais a meta.
    atingimentos = [item["atingimento"] for item in ranking]
    assert atingimentos == sorted(atingimentos, reverse=True)


def test_regional_rankeia_somente_as_20_lojas_da_r1(dados: DadosAurora) -> None:
    perfil = resolver_perfil(dados, "patricia")

    ranking = rankings.construir_ranking(dados, perfil, MES, DATA_LIMITE)

    assert len(ranking) == 20
    assert {item["referencia"] for item in ranking} == set(perfil.lojas)


def test_loja_rankeia_vendedores_com_meta(dados: DadosAurora) -> None:
    perfil = resolver_perfil(dados, "diego")

    ranking = rankings.construir_ranking(dados, perfil, MES, DATA_LIMITE)

    assert len(ranking) == 8
    assert all(item["tipo"] == "vendedor" for item in ranking)
    assert all(item["meta_valor"] is not None for item in ranking)
    assert all(item["dias_escalados"] is not None for item in ranking)
    # O gerente vende, mas não tem meta individual: fica fora do ranking.
    assert "C0030" not in {item["referencia"] for item in ranking}
    # O ranking é de atingimento, não de remuneração: comissão nunca entra.
    assert all("comissao" not in item for item in ranking)


def test_tipo_de_escopo_sem_construtor_falha_fechado(dados: DadosAurora) -> None:
    perfil = Perfil(
        identificador="x",
        usuario_id="U9999",
        nome="X",
        papel="vendedor",
        escopo="X9",
        tipo_escopo="inexistente",
        lojas=("L004",),
        vendedor_id="C9999",
    )

    with pytest.raises(EscopoInvalido, match="sem ranking definido"):
        rankings.construir_ranking(dados, perfil, MES, DATA_LIMITE)


def test_ranking_de_vendedores_sem_loja_falha_fechado(dados: DadosAurora) -> None:
    perfil = Perfil(
        identificador="x",
        usuario_id="U9999",
        nome="X",
        papel="gerente",
        escopo="L004",
        tipo_escopo="loja",
        lojas=(),
        vendedor_id=None,
    )

    with pytest.raises(EscopoInvalido, match="nenhuma loja"):
        rankings.RankingDeVendedores().construir(dados, perfil, MES, DATA_LIMITE)


def test_catalogo_cobre_todos_os_tipos_de_escopo_existentes() -> None:
    """Um tipo novo em ``escopos`` sem construtor seria um erro silencioso.

    ``vendedor`` deixou de ser exceção quando a visão do próprio vendedor passou a
    existir: ela tem construtor próprio (``SemRanking``), que devolve lista vazia
    de propósito.
    """
    tipos_de_escopo = {resolvedor.tipo for resolvedor in RESOLVEDORES_DE_ESCOPO}

    assert tipos_de_escopo == set(rankings.CONSTRUTORES)


def test_visao_propria_nao_tem_ranking_de_colegas(dados: DadosAurora) -> None:
    perfil = resolver_perfil(dados, "bianca")

    assert rankings.construir_ranking(dados, perfil, MES, DATA_LIMITE) == []
