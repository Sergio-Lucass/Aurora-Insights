"""Testes da resolução polimórfica de escopo.

O que estes testes protegem:

- cada forma de ``usuarios.escopo`` continua resolvendo para as mesmas lojas de
  antes da refatoração (comportamento preservado);
- a **precedência** do catálogo está correta (``L004,L011`` é lista, não loja);
- toda forma desconhecida ou inconsistente falha fechado, em vez de devolver
  "todas as lojas" (o que seria vazamento entre perfis);
- o despacho é realmente polimórfico: o primeiro resolvedor que reconhece o
  texto é quem responde.
"""

from __future__ import annotations

import pytest

from app.config import configuracao
from app.data.loader import DadosAurora, carregar_dados_aurora
from app.erros import EscopoInvalido
from app.services import escopos


@pytest.fixture(scope="module")
def dados() -> DadosAurora:
    return carregar_dados_aurora(configuracao.diretorio_dados)


def test_rede_devolve_as_120_lojas(dados: DadosAurora) -> None:
    lojas, tipo = escopos.resolver_escopo(dados, "rede")

    assert tipo == "rede"
    assert len(lojas) == 120
    assert set(lojas) == set(dados.lojas["loja_id"])


def test_regional_devolve_somente_as_lojas_da_r1(dados: DadosAurora) -> None:
    lojas, tipo = escopos.resolver_escopo(dados, "R1")

    esperadas = set(
        dados.lojas.loc[dados.lojas["regional_id"] == "R1", "loja_id"]
    )
    assert tipo == "regional"
    assert len(lojas) == 20
    assert set(lojas) == esperadas


def test_lista_de_lojas_nao_cai_na_forma_de_loja_unica(dados: DadosAurora) -> None:
    """``L004,L011`` começa com ``L``; a precedência tem de tratar como lista."""
    lojas, tipo = escopos.resolver_escopo(dados, "L004,L011")

    assert tipo == "lojas"
    assert lojas == ("L004", "L011")


def test_loja_unica(dados: DadosAurora) -> None:
    lojas, tipo = escopos.resolver_escopo(dados, "L004")

    assert tipo == "loja"
    assert lojas == ("L004",)


def test_escopo_de_vendedor_resolve_a_loja_da_pessoa(dados: DadosAurora) -> None:
    lojas, tipo = escopos.resolver_escopo(dados, "C0031")

    assert tipo == "vendedor"
    assert lojas == ("L004",)


def test_vendedor_fora_do_cadastro_falha_fechado(dados: DadosAurora) -> None:
    with pytest.raises(EscopoInvalido, match="não encontrado"):
        escopos.resolver_escopo(dados, "C9999")


def test_vendedor_desligado_falha_fechado(dados: DadosAurora) -> None:
    """Quem saiu da rede continua no cadastro, mas não deve receber número."""
    desligados = dados.vendedores[dados.vendedores["data_desligamento"].notna()]
    assert not desligados.empty, "a base do desafio tem vendedores desligados"

    with pytest.raises(EscopoInvalido, match="desligado"):
        escopos.resolver_escopo(dados, str(desligados.iloc[0]["vendedor_id"]))


def test_escopo_desconhecido_falha_fechado(dados: DadosAurora) -> None:
    with pytest.raises(EscopoInvalido, match="não reconhecido"):
        escopos.resolver_escopo(dados, "X9")


def test_lista_com_loja_inexistente_falha_fechado(dados: DadosAurora) -> None:
    with pytest.raises(EscopoInvalido, match="inexistente"):
        escopos.resolver_escopo(dados, "L004,L999")


def test_regional_sem_lojas_falha_fechado(dados: DadosAurora) -> None:
    with pytest.raises(EscopoInvalido, match="sem lojas cadastradas"):
        escopos.resolver_escopo(dados, "R9")


@pytest.mark.parametrize(
    ("texto", "classe_esperada"),
    [
        ("rede", escopos.EscopoRede),
        ("R1", escopos.EscopoRegional),
        # `EscopoLoja.reconhece("L004,L011")` também é verdadeiro; quem responde é
        # o primeiro do catálogo. Este caso existe justamente para provar que a
        # ordem de RESOLVEDORES é o que garante o resultado correto.
        ("L004,L011", escopos.EscopoListaDeLojas),
        ("L004", escopos.EscopoLoja),
        ("C0003", escopos.EscopoVendedor),
    ],
)
def test_o_primeiro_resolvedor_que_reconhece_e_quem_responde(
    texto: str, classe_esperada: type
) -> None:
    escolhido = next(
        (resolvedor for resolvedor in escopos.RESOLVEDORES if resolvedor.reconhece(texto)),
        None,
    )

    assert escolhido is not None
    assert type(escolhido) is classe_esperada


def test_todos_os_resolvedores_cumprem_o_contrato() -> None:
    """Todo item do catálogo é uma implementação completa da ABC."""
    for resolvedor in escopos.RESOLVEDORES:
        assert isinstance(resolvedor, escopos.ResolvedorDeEscopo)
        # `tipo` é o que aparece em Perfil.tipo_escopo; não pode faltar.
        assert resolvedor.tipo
