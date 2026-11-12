"""Testes dos painéis por perfil.

Os números esperados vêm da mesma base conferida na T3. O que estes testes
protegem é o recorte por perfil: Marcos vê 120 lojas, Patrícia vê 20, Diego vê
uma. Também protegem as decisões de conteúdo: comissão só do próprio perfil,
novembro sempre parcial e comparação ano a ano em 364 dias.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date

import pytest

from app.config import configuracao
from app.data.loader import DadosAurora, carregar_dados_aurora
from app.services import metricas, paineis
from app.services.perfis import Perfil, resolver_perfil

MES = "2026-10"
DATA_LIMITE = configuracao.data_limite
DATA_REFERENCIA = configuracao.data_referencia


@pytest.fixture(scope="module")
def dados() -> DadosAurora:
    return carregar_dados_aurora(configuracao.diretorio_dados)


def _painel(dados: DadosAurora, perfil: Perfil, mes: str = MES) -> dict:
    return paineis.montar_painel(
        dados,
        perfil,
        mes=mes,
        data_limite=DATA_LIMITE,
        data_referencia=DATA_REFERENCIA,
    )


def _indicador(painel: dict, chave: str) -> dict:
    return next(item for item in painel["indicadores"] if item["chave"] == chave)


def _comparacao(painel: dict, nome: str) -> dict:
    return next(item for item in painel["comparacoes"] if item["nome"] == nome)


@pytest.fixture(scope="module")
def painel_marcos(dados: DadosAurora) -> dict:
    return _painel(dados, resolver_perfil(dados, "marcos"))


@pytest.fixture(scope="module")
def painel_patricia(dados: DadosAurora) -> dict:
    return _painel(dados, resolver_perfil(dados, "patricia"))


@pytest.fixture(scope="module")
def painel_diego(dados: DadosAurora) -> dict:
    return _painel(dados, resolver_perfil(dados, "diego"))


@pytest.fixture(scope="module")
def painel_bianca(dados: DadosAurora) -> dict:
    return _painel(dados, resolver_perfil(dados, "bianca"))


def test_diretor_recebe_a_rede_inteira(painel_marcos: dict) -> None:
    assert painel_marcos["escopo"]["tipo"] == "rede"
    assert painel_marcos["escopo"]["quantidade_lojas"] == 120
    assert len(painel_marcos["ranking"]) == 120
    assert painel_marcos["periodo"]["parcial"] is False
    assert painel_marcos["periodo"]["dias_com_dados"] == 31

    assert _indicador(painel_marcos, "valor_vendido")["valor"] == pytest.approx(
        33_866_189.59, abs=0.01
    )
    assert painel_marcos["meta"]["valor"] == pytest.approx(35_137_200.0, abs=0.01)
    assert painel_marcos["meta"]["atingimento"] == pytest.approx(0.9638, abs=1e-4)
    assert painel_marcos["comissao_propria"] is None


def test_regional_recebe_so_as_lojas_da_r1(
    dados: DadosAurora, painel_patricia: dict
) -> None:
    lojas_r1 = set(
        dados.lojas.loc[dados.lojas["regional_id"] == "R1", "loja_id"]
    )

    assert painel_patricia["escopo"]["tipo"] == "regional"
    assert painel_patricia["escopo"]["quantidade_lojas"] == 20
    assert len(painel_patricia["ranking"]) == 20
    assert {item["referencia"] for item in painel_patricia["ranking"]} == lojas_r1

    assert _indicador(
        painel_patricia, "valor_vendido"
    )["valor"] == pytest.approx(6_327_503.39, abs=0.01)
    assert painel_patricia["meta"]["valor"] == pytest.approx(6_245_200.0, abs=0.01)
    assert painel_patricia["meta"]["atingimento"] == pytest.approx(1.0132, abs=1e-4)
    assert painel_patricia["comissao_propria"] is None


def test_loja_recebe_so_vendedores_com_meta(painel_diego: dict) -> None:
    assert painel_diego["escopo"]["tipo"] == "loja"
    assert painel_diego["escopo"]["quantidade_lojas"] == 1
    assert len(painel_diego["ranking"]) == 8
    assert all(item["tipo"] == "vendedor" for item in painel_diego["ranking"])
    assert all(item["meta_valor"] is not None for item in painel_diego["ranking"])
    # O gerente (C0030) vende, mas não tem meta individual: fica fora do ranking.
    assert "C0030" not in {item["referencia"] for item in painel_diego["ranking"]}

    assert _indicador(painel_diego, "valor_vendido")["valor"] == pytest.approx(
        326_697.48, abs=0.01
    )
    assert painel_diego["meta"]["valor"] == pytest.approx(317_200.0, abs=0.01)
    assert painel_diego["meta"]["atingimento"] == pytest.approx(1.0299, abs=1e-4)


def test_comissao_e_somente_a_do_proprio_perfil(painel_diego: dict) -> None:
    assert painel_diego["comissao_propria"] == pytest.approx(327.47, abs=0.01)
    # O ranking não carrega comissão de terceiros em nenhum campo.
    assert all("comissao" not in item for item in painel_diego["ranking"])
    assert any(
        "comissão de outros vendedores" in texto.lower()
        for texto in painel_diego["meta_info"]
    )


def test_semana_compara_com_a_semana_anterior(painel_marcos: dict) -> None:
    semana = _comparacao(painel_marcos, "semana")

    assert semana["periodo_atual"] == "2026-10-26 a 2026-11-01"
    assert semana["periodo_anterior"] == "2026-10-19 a 2026-10-25"
    assert semana["valor_atual"] == pytest.approx(7_164_797.74, abs=0.01)
    assert semana["valor_anterior"] == pytest.approx(7_394_142.70, abs=0.01)
    assert semana["variacao"] == pytest.approx(-0.031, abs=1e-4)


def test_domingo_entra_como_nota(painel_marcos: dict) -> None:
    domingo = _comparacao(painel_marcos, "domingo")

    assert domingo["periodo_atual"] == "2026-11-01"
    assert domingo["periodo_anterior"] == "2026-10-25"
    assert domingo["valor_atual"] == pytest.approx(877_922.58, abs=0.01)
    assert "loja(s) de rua" in domingo["observacao"]


def test_ano_anterior_alinha_364_dias(painel_marcos: dict) -> None:
    ano_anterior = _comparacao(painel_marcos, "ano_anterior")

    assert ano_anterior["valor_atual"] == pytest.approx(31_323_565.04, abs=0.05)
    assert ano_anterior["valor_anterior"] == pytest.approx(30_438_678.19, abs=0.05)
    assert ano_anterior["variacao"] == pytest.approx(0.0291, abs=1e-4)
    assert "364" in ano_anterior["observacao"]
    assert "8 loja(s) sem base" in ano_anterior["observacao"]


def test_novembro_e_parcial_e_nao_gera_alerta_de_meta(
    dados: DadosAurora,
) -> None:
    painel = _painel(dados, resolver_perfil(dados, "marcos"), mes="2026-11")

    assert painel["periodo"]["parcial"] is True
    assert painel["periodo"]["dias_com_dados"] == 1
    assert painel["periodo"]["dias_no_mes"] == 30
    assert painel["meta"]["valor"] == pytest.approx(39_436_000.0, abs=0.01)
    assert painel["meta"]["atingimento"] == pytest.approx(0.0223, abs=1e-4)

    assert len(painel["alertas"]) == 1
    assert painel["alertas"][0]["tipo"] == "mes_parcial"
    assert painel["destaques"] == []
    assert _comparacao(painel, "ano_anterior")["valor_atual"] is None

    # As 11 lojas de rua não abrem no domingo; restam 109 lojas com venda.
    assert len(painel["ranking"]) == 109


def test_indicadores_carregam_a_formula(painel_marcos: dict) -> None:
    assert len(painel_marcos["indicadores"]) == 9
    assert _indicador(painel_marcos, "pa")["formula"] == "pecas ÷ vendas"
    assert (
        _indicador(painel_marcos, "pecas_por_atendimento")["formula"]
        == "pecas ÷ atendimentos"
    )


def test_mes_fora_da_base_e_recusado(dados: DadosAurora) -> None:
    paineis.validar_mes(dados, "2026-10")

    with pytest.raises(ValueError, match="mês fora da base"):
        paineis.validar_mes(dados, "2026-12")


def test_mes_padrao_e_o_ultimo_mes_completo() -> None:
    assert metricas.mes_padrao(date(2026, 11, 1)) == "2026-10"
    assert metricas.mes_padrao(date(2026, 10, 31)) == "2026-10"
    assert metricas.mes_padrao(date(2026, 9, 30)) == "2026-09"


# ---------------------------------------------------------------------------
# Visão do próprio vendedor
# ---------------------------------------------------------------------------


def test_vendedor_ve_so_o_proprio_resultado(painel_bianca: dict) -> None:
    """O recorte é a pessoa: se fosse a loja, o número seria o de Diego."""
    assert painel_bianca["escopo"]["tipo"] == "vendedor"
    assert _indicador(painel_bianca, "valor_vendido")["valor"] == pytest.approx(
        45_856.89, abs=0.01
    )
    # A loja inteira vendeu 326.697,48 em outubro: se o filtro vazasse, seria este.
    assert _indicador(painel_bianca, "valor_vendido")["valor"] != pytest.approx(
        326_697.48, abs=0.01
    )


def test_vendedor_usa_a_propria_meta(painel_bianca: dict) -> None:
    # Meta individual de C0031 em outubro, de `metas_vendedor.csv`.
    assert painel_bianca["meta"]["valor"] == pytest.approx(40_782.86, abs=0.01)
    assert painel_bianca["meta"]["atingimento"] == pytest.approx(1.1244, abs=1e-4)


def test_vendedor_recebe_a_propria_comissao(painel_bianca: dict) -> None:
    # 3% de 45.856,89 = 1.375,71, mais o prêmio porque a meta foi batida.
    assert painel_bianca["comissao_propria"] == pytest.approx(1_675.71, abs=0.01)


def test_vendedor_nao_recebe_ranking_nem_destaques(painel_bianca: dict) -> None:
    # Comparar com colegas exporia o desempenho deles ao vendedor.
    assert painel_bianca["ranking"] == []
    assert painel_bianca["destaques"] == []


def test_payload_do_vendedor_nao_carrega_outras_pessoas(painel_bianca: dict) -> None:
    texto = json.dumps(painel_bianca, ensure_ascii=False)

    # C0030 é o gerente; C0034 é o Lucas. Nenhum dos dois pertence à visão dela.
    assert "C0030" not in texto
    assert "C0034" not in texto
    assert "Lucas" not in texto


def test_vendedor_nao_tem_comparacao_ano_a_ano(painel_bianca: dict) -> None:
    item = _comparacao(painel_bianca, "ano_anterior")

    assert item["valor_atual"] is None
    assert item["variacao"] is None
    assert "por vendedor" in item["observacao"]


def test_vendedor_tem_semana_e_domingo_proprios(painel_bianca: dict) -> None:
    for nome in ("semana", "domingo"):
        item = _comparacao(painel_bianca, nome)
        assert item["valor_atual"] is not None
        assert item["valor_atual"] < 326_697.48


def test_vendedor_declara_o_que_nao_ve(painel_bianca: dict) -> None:
    info = " ".join(painel_bianca["meta_info"])

    assert "A visão é individual" in info
    assert "Não há ranking" in info
    assert "A comissão exibida é a sua" in info


def test_vendedor_abaixo_da_meta_recebe_alerta_da_propria_meta(
    dados: DadosAurora,
) -> None:
    """Sem ranking, o alerta tem de vir da própria meta."""
    bianca = resolver_perfil(dados, "bianca")
    # Lucas (C0034) vende na mesma loja e ficou em 60,2% da meta.
    lucas = replace(bianca, identificador="lucas", nome="Lucas Moreira", vendedor_id="C0034")

    painel = _painel(dados, lucas)

    assert len(painel["alertas"]) == 1
    assert painel["alertas"][0]["tipo"] == "abaixo_da_meta"
    assert painel["alertas"][0]["mensagem"].startswith("Você está em 60,2%")
    assert painel["alertas"][0]["falta_para_meta"] > 0


def _lacuna_de_cobertura(painel: dict) -> str | None:
    return next(
        (
            texto
            for texto in painel["meta_info"]
            if texto.startswith("Lacuna de dados:")
        ),
        None,
    )


def test_meta_info_declara_lacuna_de_cobertura_da_loja(painel_marcos: dict) -> None:
    """L044 tem 24 de 27 dias úteis em outubro: faltam 20, 21 e 22/10."""
    lacuna = _lacuna_de_cobertura(painel_marcos)

    assert lacuna is not None
    assert "L044 (24 de 27 dias)" in lacuna
    assert "não entram como venda zero" in lacuna


def test_meta_info_nao_trata_fechamento_domingo_como_lacuna(
    painel_marcos: dict, painel_patricia: dict
) -> None:
    """Loja de rua fecha aos domingos (27 de 31): regime, não lacuna."""
    lacuna = _lacuna_de_cobertura(painel_marcos)

    assert lacuna is not None
    assert "L017" not in lacuna  # loja de rua de R1 com 27 dias
    assert _lacuna_de_cobertura(painel_patricia) is None


def test_meta_info_sem_lacuna_quando_a_cobertura_e_completa(painel_diego: dict) -> None:
    assert _lacuna_de_cobertura(painel_diego) is None
