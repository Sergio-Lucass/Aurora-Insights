"""Testes da resolução de perfil e escopo.

O que importa aqui é a fronteira de segurança: o cliente manda um identificador,
o servidor resolve o escopo em `usuarios.csv` e recusa qualquer perfil fora do
mapa da demo. Nenhum teste passa lista de lojas.
"""

from __future__ import annotations

import pytest

from app.config import configuracao
from app.data.loader import DadosAurora, carregar_dados_aurora
from app.services.perfis import (
    PerfilDesconhecido,
    listar_perfis,
    resolver_perfil,
)


@pytest.fixture(scope="module")
def dados() -> DadosAurora:
    return carregar_dados_aurora(configuracao.diretorio_dados)


def test_tres_perfis_da_demo(dados: DadosAurora) -> None:
    perfis = listar_perfis(dados)

    assert [perfil.identificador for perfil in perfis] == [
        "marcos",
        "patricia",
        "diego",
        "bianca",
    ]


def test_marcos_ve_a_rede_inteira(dados: DadosAurora) -> None:
    perfil = resolver_perfil(dados, "marcos")

    assert perfil.tipo_escopo == "rede"
    assert perfil.escopo == "rede"
    assert len(perfil.lojas) == 120
    assert perfil.vendedor_id is None


def test_patricia_ve_as_20_lojas_da_r1(dados: DadosAurora) -> None:
    perfil = resolver_perfil(dados, "patricia")

    esperadas = set(
        dados.lojas.loc[dados.lojas["regional_id"] == "R1", "loja_id"]
    )
    assert perfil.tipo_escopo == "regional"
    assert perfil.escopo == "R1"
    assert len(perfil.lojas) == 20
    assert set(perfil.lojas) == esperadas


def test_diego_ve_somente_a_l004(dados: DadosAurora) -> None:
    perfil = resolver_perfil(dados, "diego")

    assert perfil.tipo_escopo == "loja"
    assert perfil.lojas == ("L004",)
    assert perfil.vendedor_id == "C0030"


def test_perfil_fora_do_mapa_e_recusado(dados: DadosAurora) -> None:
    # `carla` existe em usuarios.csv (é franqueada), mas não está no mapa da demo:
    # quem não está no mapa é recusado antes de qualquer cálculo.
    with pytest.raises(PerfilDesconhecido, match="perfil desconhecido"):
        resolver_perfil(dados, "carla")


def test_bianca_ve_somente_os_proprios_numeros(dados: DadosAurora) -> None:
    perfil = resolver_perfil(dados, "bianca")

    assert perfil.tipo_escopo == "vendedor"
    assert perfil.escopo == "C0031"
    assert perfil.lojas == ("L004",)
    assert perfil.vendedor_id == "C0031"
    assert perfil.visao_propria is True


def test_os_outros_perfis_nao_sao_visao_propria(dados: DadosAurora) -> None:
    for identificador in ("marcos", "patricia", "diego"):
        assert resolver_perfil(dados, identificador).visao_propria is False
