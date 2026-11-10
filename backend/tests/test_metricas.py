"""Testes dos indicadores contra valores conferidos na base real.

Os números esperados foram calculados de forma independente sobre os mesmos
CSVs (inspeção com pandas, antes de existir o módulo `metricas`). Se um deles
mudar, ou a base mudou, ou a fórmula mudou — nos dois casos o teste precisa
falhar.

Números-chave: outubro de 2026 é o último mês fechado; novembro tem apenas
01/11 (domingo), por isso é sempre parcial.
"""

from __future__ import annotations

from datetime import date

import pytest

from app.config import configuracao
from app.data.loader import DadosAurora, carregar_dados_aurora
from app.services import metricas

MES = "2026-10"
DATA_LIMITE = configuracao.data_limite


@pytest.fixture(scope="module")
def dados() -> DadosAurora:
    return carregar_dados_aurora(configuracao.diretorio_dados)


def test_rede_outubro_bate_com_o_total_conferido(dados: DadosAurora) -> None:
    totais = metricas.totais(dados, MES, DATA_LIMITE)

    assert totais.valor_vendido == pytest.approx(33_866_189.59, abs=0.01)
    assert totais.vendas == 108_492
    assert totais.pecas == 204_454
    assert totais.atendimentos == 303_804
    assert totais.ticket_medio == pytest.approx(312.1538, abs=1e-4)
    assert totais.pa == pytest.approx(1.8845, abs=1e-4)
    assert totais.conversao == pytest.approx(0.3571, abs=1e-4)
    assert metricas.atingimento(totais.valor_vendido, 35_137_200.0) == pytest.approx(
        0.9638, abs=1e-4
    )


def test_novembro_e_parcial_com_um_dia(dados: DadosAurora) -> None:
    totais = metricas.totais(dados, "2026-11", DATA_LIMITE)
    assert totais.valor_vendido == pytest.approx(877_922.58, abs=0.01)

    lojas = metricas.por_loja(dados, "2026-11", DATA_LIMITE)
    assert len(lojas) == 109  # as 11 lojas de rua não abrem no domingo
    assert {linha["parcial"] for linha in lojas} == {True}
    assert {linha["dias_com_dados"] for linha in lojas} == {1}


def test_outubro_e_mes_fechado_em_todas_as_lojas(dados: DadosAurora) -> None:
    lojas = metricas.por_loja(dados, MES, DATA_LIMITE)
    assert len(lojas) == 120
    assert {linha["parcial"] for linha in lojas} == {False}


def test_loja_selecionada(dados: DadosAurora) -> None:
    loja = next(
        linha for linha in metricas.por_loja(dados, MES, DATA_LIMITE) if linha["loja_id"] == "L004"
    )

    assert loja["valor_vendido"] == pytest.approx(326_697.48, abs=0.01)
    assert loja["meta_valor"] == pytest.approx(317_200.0, abs=0.01)
    assert loja["atingimento"] == pytest.approx(1.0299, abs=1e-4)
    assert loja["ticket_medio"] == pytest.approx(322.1869, abs=1e-4)
    assert loja["pa"] == pytest.approx(1.7653, abs=1e-4)
    assert loja["conversao"] == pytest.approx(0.3785, abs=1e-4)
    assert loja["dias_com_dados"] == 31


def test_regionais_nao_multiplicam_a_meta(dados: DadosAurora) -> None:
    """A meta da regional é a soma das metas das lojas, não uma soma por venda."""
    regionais = {
        linha["regional_id"]: linha for linha in metricas.por_regional(dados, MES, DATA_LIMITE)
    }

    assert len(regionais) == 6
    assert regionais["R1"]["valor_vendido"] == pytest.approx(6_327_503.39, abs=0.01)
    assert regionais["R1"]["meta_valor"] == pytest.approx(6_245_200.0, abs=0.01)
    assert regionais["R1"]["atingimento"] == pytest.approx(1.0132, abs=1e-4)
    assert regionais["R2"]["atingimento"] == pytest.approx(0.9155, abs=1e-4)
    assert all(linha["lojas_com_meta"] == 20 for linha in regionais.values())
    assert all(linha["lojas_com_dados"] == 20 for linha in regionais.values())


def test_vendedora_com_muita_conversao_e_poucas_pecas(dados: DadosAurora) -> None:
    vendedores = {
        linha["vendedor_id"]: linha
        for linha in metricas.por_vendedor(dados, "L004", MES, DATA_LIMITE)
    }
    bianca = vendedores["C0031"]

    assert bianca["valor_vendido"] == pytest.approx(45_856.89, abs=0.01)
    assert bianca["atingimento"] == pytest.approx(1.1244, abs=1e-4)
    assert bianca["conversao"] == pytest.approx(0.5102, abs=1e-4)
    assert bianca["pa"] == pytest.approx(1.2637, abs=1e-4)
    assert bianca["comissao"] == pytest.approx(1_675.71, abs=0.01)
    assert bianca["dias_escalados"] == 27


def test_gerente_vende_mas_nao_tem_meta(dados: DadosAurora) -> None:
    vendedores = {
        linha["vendedor_id"]: linha
        for linha in metricas.por_vendedor(dados, "L004", MES, DATA_LIMITE)
    }
    gerente = vendedores["C0030"]

    assert gerente["valor_vendido"] == pytest.approx(10_915.63, abs=0.01)
    assert gerente["meta_valor"] is None
    assert gerente["atingimento"] is None
    assert gerente["comissao"] == pytest.approx(327.47, abs=0.01)


def test_indicador_sem_base_de_calculo_vira_none() -> None:
    vazio = metricas.calcular_indicadores(0.0, 0, 0, 0)

    assert vazio.ticket_medio is None
    assert vazio.pa is None
    assert vazio.pecas_por_atendimento is None
    assert vazio.preco_medio is None
    assert vazio.conversao is None
    assert metricas.atingimento(1_000.0, None) is None
    assert metricas.atingimento(1_000.0, 0.0) is None


def test_regra_de_comissao_do_dicionario() -> None:
    assert metricas.comissao(1_000.0, 1_000.0) == pytest.approx(330.0, abs=0.01)
    assert metricas.comissao(999.99, 1_000.0) == pytest.approx(30.0, abs=0.01)
    assert metricas.comissao(1_000.0, None) == pytest.approx(30.0, abs=0.01)


def test_comparacao_alinhada_por_dia_da_semana(dados: DadosAurora) -> None:
    comparacao = metricas.comparar_ano_anterior(dados, MES, DATA_LIMITE)
    com_base = [linha for linha in comparacao if linha["valor_anterior"] is not None]
    sem_base = [linha for linha in comparacao if linha["valor_anterior"] is None]

    assert len(comparacao) == 120
    assert len(sem_base) == 8
    assert {linha["loja_id"] for linha in sem_base} == {
        "L020",
        "L035",
        "L051",
        "L061",
        "L063",
        "L067",
        "L076",
        "L077",
    }

    valor_atual = sum(linha["valor_atual"] for linha in com_base)
    valor_anterior = sum(linha["valor_anterior"] for linha in com_base)
    assert valor_atual == pytest.approx(31_323_565.04, abs=0.05)
    assert valor_anterior == pytest.approx(30_438_678.19, abs=0.05)
    assert valor_atual / valor_anterior - 1 == pytest.approx(0.0291, abs=1e-4)


def test_comparacao_traz_volume_e_preco(dados: DadosAurora) -> None:
    """A base anterior tem vendas e peças; a comparação não pode esconder isso."""
    comparacao = metricas.comparar_ano_anterior(dados, MES, DATA_LIMITE)
    l004 = next(linha for linha in comparacao if linha["loja_id"] == "L004")

    assert l004["vendas_atual"] > 0
    assert l004["pecas_atual"] > 0
    assert l004["vendas_anterior"] > 0
    assert l004["pecas_anterior"] > 0
    assert l004["preco_medio_atual"] == pytest.approx(
        l004["valor_atual"] / l004["pecas_atual"], abs=1e-4
    )
    assert l004["preco_medio_anterior"] == pytest.approx(
        l004["valor_anterior"] / l004["pecas_anterior"], abs=1e-4
    )


def test_serie_diaria_da_ultima_semana(dados: DadosAurora) -> None:
    serie = metricas.serie_diaria(
        dados, lojas=["L004"], inicio=date(2026, 10, 26), fim=date(2026, 11, 1)
    )

    assert len(serie) == 7
    assert serie[0]["data"] == "2026-10-26"
    assert serie[-1]["data"] == "2026-11-01"
    assert sum(linha["valor_vendido"] for linha in serie) == pytest.approx(65_510.57, abs=0.01)


def test_soma_das_partes_bate_com_o_todo(dados: DadosAurora) -> None:
    rede = metricas.totais(dados, MES, DATA_LIMITE)
    lojas = metricas.por_loja(dados, MES, DATA_LIMITE)
    regionais = metricas.por_regional(dados, MES, DATA_LIMITE)

    assert sum(linha["valor_vendido"] for linha in lojas) == pytest.approx(
        rede.valor_vendido, abs=0.05
    )
    assert sum(linha["vendas"] for linha in lojas) == rede.vendas
    assert sum(linha["valor_vendido"] for linha in regionais) == pytest.approx(
        rede.valor_vendido, abs=0.05
    )
