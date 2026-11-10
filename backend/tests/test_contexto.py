"""Testes do contexto curado e das allowlists da IA.

O que estes testes protegem é a barreira contra alucinação: a IA só pode citar
números e referências que existam no contexto calculado pelo backend.
"""

from __future__ import annotations

import pytest

from app.config import configuracao
from app.data.loader import DadosAurora, carregar_dados_aurora
from app.services import contexto, fallback, paineis
from app.services.perfis import resolver_perfil

MES = "2026-10"


@pytest.fixture(scope="module")
def dados() -> DadosAurora:
    return carregar_dados_aurora(configuracao.diretorio_dados)


@pytest.fixture(scope="module")
def painel_diego(dados: DadosAurora) -> dict:
    return paineis.montar_painel(
        dados,
        resolver_perfil(dados, "diego"),
        mes=MES,
        data_limite=configuracao.data_limite,
        data_referencia=configuracao.data_referencia,
    )


@pytest.fixture(scope="module")
def ctx_diego(painel_diego: dict) -> dict:
    return contexto.montar_contexto(painel_diego)


def test_contexto_recorta_o_ranking(painel_diego: dict, ctx_diego: dict) -> None:
    # Diego tem 8 vendedores; o contexto leva os 8, sem o gerente.
    assert len(ctx_diego["ranking"]) == 8
    assert all(item["tipo"] == "vendedor" for item in ctx_diego["ranking"])
    assert "C0030" not in {item["referencia"] for item in ctx_diego["ranking"]}


def test_contexto_do_diretor_leva_so_topo_e_fim(
    dados: DadosAurora,
) -> None:
    painel = paineis.montar_painel(
        dados,
        resolver_perfil(dados, "marcos"),
        mes=MES,
        data_limite=configuracao.data_limite,
        data_referencia=configuracao.data_referencia,
    )
    ctx = contexto.montar_contexto(painel)

    assert len(ctx["ranking"]) == 10
    assert ctx["ranking"][0]["posicao"] == 1
    # O contexto leva o topo e o fim; o fim é aberto pelo pior colocado.
    assert ctx["ranking"][-1]["posicao"] == 116
    assert any(item["posicao"] == 120 for item in ctx["ranking"])


def test_numeros_do_contexto_incluem_indicadores(ctx_diego: dict) -> None:
    permitidos = contexto.numeros_do_contexto(ctx_diego)

    assert round(326_697.48, 2) in permitidos
    assert round(1.0299 * 100, 1) in permitidos  # 103,0%
    assert round(327.47, 2) in permitidos


def test_validar_numeros_aceita_formato_brasileiro(ctx_diego: dict) -> None:
    permitidos = contexto.numeros_do_contexto(ctx_diego)
    texto = (
        "A loja L004 vendeu R$ 326.697,48, 103,0% da meta. "
        "A comissão do perfil foi R$ 327,47."
    )

    assert contexto.validar_numeros(texto, permitidos) == []


def test_validar_numeros_recusa_numero_inventado(ctx_diego: dict) -> None:
    permitidos = contexto.numeros_do_contexto(ctx_diego)
    invalidos = contexto.validar_numeros(
        "A loja vendeu R$ 999.999,99 e atingiu 250%.", permitidos
    )

    assert "999.999,99" in invalidos
    assert "250" in invalidos


def test_validar_referencias(ctx_diego: dict) -> None:
    permitidas = contexto.referencias_do_contexto(ctx_diego)

    assert contexto.validar_referencias("L004 e C0035", permitidas) == []
    assert contexto.validar_referencias("L999", permitidas) == ["L999"]


def test_datas_ids_e_horas_nao_entram_na_allowlist() -> None:
    # Datas, IDs e horários são mascarados: não são indicadores.
    assert contexto.extrair_numeros("2026-10-01, L004, 9h, 26/10") == []


def test_fallback_tambem_respeita_o_contexto(painel_diego: dict) -> None:
    """O fallback é determinístico, mas passa pela mesma allowlist."""
    resumo = fallback.gerar_resumo(painel_diego)
    texto = " ".join(
        [
            resumo["resumo"],
            *resumo["destaques_positivos"],
            *resumo["pontos_de_atencao"],
            *resumo["recomendacoes"],
        ]
    )
    ctx = contexto.montar_contexto(painel_diego)

    assert contexto.validar_numeros(texto, contexto.numeros_do_contexto(ctx)) == []
    assert (
        contexto.validar_referencias(
            texto, contexto.referencias_do_contexto(ctx)
        )
        == []
    )
