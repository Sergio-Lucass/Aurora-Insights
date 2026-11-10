"""Testes da validação da base.

Garantem duas coisas: a base real passa sem erro, e o gate interrompe quando
aparece um erro. As observações conhecidas também são fixadas aqui, porque elas
alimentam o `meta_info` dos payloads das próximas etapas.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import configuracao
from app.data.loader import DadosAurora, ErroDeCarga, carregar_dados_aurora
from app.data.validation import (
    ErroDeValidacao,
    Ocorrencia,
    RelatorioValidacao,
    garantir_validade,
    validar_dados_aurora,
)


@pytest.fixture(scope="module")
def dados() -> DadosAurora:
    return carregar_dados_aurora(configuracao.diretorio_dados)


@pytest.fixture(scope="module")
def relatorio(dados: DadosAurora) -> RelatorioValidacao:
    return validar_dados_aurora(
        dados,
        data_referencia=configuracao.data_referencia,
        data_limite=configuracao.data_limite,
    )


def test_base_real_passa_sem_erro_nem_aviso(relatorio: RelatorioValidacao) -> None:
    assert relatorio.erros == ()
    assert relatorio.avisos == ()
    assert relatorio.contagens["lojas"] == 120
    assert relatorio.contagens["vendas_diarias_vendedor"] == 80_136


def test_observacoes_conhecidas_da_base(relatorio: RelatorioValidacao) -> None:
    detalhes = {ocorrencia.codigo: ocorrencia.detalhe for ocorrencia in relatorio.observacoes}

    assert set(detalhes) == {
        "PERIODO_BASE",
        "COBERTURA_LOJA_DIA",
        "DIAS_SEM_VENDA",
        "DIAS_SEM_ATENDIMENTO",
        "GERENTES_SEM_META",
        "LOJAS_SEM_BASE_ANTERIOR",
        "ANO_ANTERIOR_SEM_ATENDIMENTOS",
    }
    assert "2026-08-01" in detalhes["PERIODO_BASE"]
    assert "2026-10" in detalhes["PERIODO_BASE"]
    assert "L044" in detalhes["COBERTURA_LOJA_DIA"]
    assert detalhes["DIAS_SEM_VENDA"].startswith("5731")
    assert detalhes["DIAS_SEM_ATENDIMENTO"].startswith("872")
    assert detalhes["GERENTES_SEM_META"].startswith("120")
    assert detalhes["LOJAS_SEM_BASE_ANTERIOR"].startswith("8 ")


def test_gate_interrompe_quando_ha_erro() -> None:
    com_erro = RelatorioValidacao(
        contagens={},
        ocorrencias=(Ocorrencia("erro", "TESTE", "falha simulada"),),
    )
    with pytest.raises(ErroDeValidacao, match="falha simulada"):
        garantir_validade(com_erro)


def test_gate_aceita_relatorio_apenas_com_observacao() -> None:
    garantir_validade(
        RelatorioValidacao(
            contagens={},
            ocorrencias=(Ocorrencia("observacao", "TESTE", "característica conhecida"),),
        )
    )


def test_carga_falha_quando_o_diretorio_nao_existe() -> None:
    with pytest.raises(ErroDeCarga, match="diretório da base não encontrado"):
        carregar_dados_aurora(Path("diretorio-que-nao-existe"))
