"""Testes do fallback que responde à pergunta.

O fallback existe para a demo não ficar sem texto quando a IA está fora. Antes,
ele ignorava a pergunta e devolvia sempre o resumo de segunda — então "quem está
mal?" recebia o fechamento de outubro. Estes testes protegem o comportamento
novo:

- a pergunta escolhe o recorte da resposta;
- nenhum número novo é calculado: tudo sai do painel;
- pergunta fora do contexto é declarada como tal, sem inventar causa;
- a visão do próprio vendedor nunca expõe colega nem comissão de terceiros.
"""

from __future__ import annotations

import pytest

from app.config import configuracao
from app.data.loader import DadosAurora, carregar_dados_aurora
from app.services import contexto, fallback, paineis, provedores, rankings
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


def _texto(resultado: dict) -> str:
    """Todo o texto da resposta, para as asserções de conteúdo."""
    return " ".join(
        [
            str(resultado["resumo"]),
            *resultado["destaques_positivos"],
            *resultado["pontos_de_atencao"],
            *resultado["recomendacoes"],
        ]
    )


@pytest.fixture(scope="module")
def painel_marcos(dados: DadosAurora) -> dict:
    return _painel(dados, resolver_perfil(dados, "marcos"))


@pytest.fixture(scope="module")
def painel_diego(dados: DadosAurora) -> dict:
    return _painel(dados, resolver_perfil(dados, "diego"))


@pytest.fixture(scope="module")
def painel_bianca(dados: DadosAurora) -> dict:
    return _painel(dados, resolver_perfil(dados, "bianca"))


# ---------------------------------------------------------------------------
# Sem pergunta
# ---------------------------------------------------------------------------


def test_sem_pergunta_devolve_o_resumo_de_segunda(painel_diego: dict) -> None:
    esperado = fallback.gerar_resumo(painel_diego)

    assert fallback.responder(painel_diego, None) == esperado
    assert fallback.responder(painel_diego, "   ") == esperado


def test_pedido_de_resumo_cai_no_resumo_de_segunda(painel_diego: dict) -> None:
    esperado = fallback.gerar_resumo(painel_diego)

    assert fallback.responder(painel_diego, "me manda o resumo de segunda") == esperado
    assert fallback.responder(painel_diego, "como foi o mês?") == esperado


# ---------------------------------------------------------------------------
# Intenções
# ---------------------------------------------------------------------------


def test_quanto_falta_usa_a_meta_do_painel(painel_marcos: dict) -> None:
    texto = _texto(fallback.responder(painel_marcos, "quanto falta para a meta?"))

    # 33.866.189,59 contra a meta de 35.137.200,00.
    assert "Faltam R$ 1.271.010,41" in texto
    assert "96,4%" in texto


def test_meta_batida_e_anunciada_como_batida(painel_diego: dict) -> None:
    texto = _texto(fallback.responder(painel_diego, "bati a meta?"))

    assert "foi batida" in texto
    assert "103,0%" in texto


def test_comissao_e_a_do_proprio_perfil(painel_diego: dict) -> None:
    texto = _texto(fallback.responder(painel_diego, "quanto é a minha comissão?"))

    assert "R$ 327,47" in texto
    # A comissão da Bianca (1.675,71) nunca aparece para o gerente.
    assert "1.675,71" not in texto


def test_comissao_ausente_e_declarada(painel_marcos: dict) -> None:
    texto = _texto(fallback.responder(painel_marcos, "qual é a comissão?"))

    assert "não é de quem vende" in texto
    assert "de outras pessoas não é exibida" in texto


def test_ontem_responde_com_o_ultimo_dia_da_base(painel_diego: dict) -> None:
    texto = _texto(fallback.responder(painel_diego, "como foi ontem?"))

    # A referência da demo é 02/11/2026, então ontem é 01/11/2026.
    assert "Ontem (01/11/2026)" in texto


def test_hoje_declara_que_nao_ha_dado(painel_diego: dict) -> None:
    texto = _texto(fallback.responder(painel_diego, "como está a loja hoje?"))

    assert "não há venda de hoje" in texto
    assert painel_diego["data_limite"] == "2026-11-01"


def test_semana_compara_com_a_anterior(painel_diego: dict) -> None:
    texto = _texto(fallback.responder(painel_diego, "como foi a semana?"))

    assert "2026-10-26 a 2026-11-01" in texto
    assert "-11,1%" in texto


def test_domingo_traz_a_ressalva_da_loja_de_rua(painel_marcos: dict) -> None:
    texto = _texto(fallback.responder(painel_marcos, "e o domingo?"))

    assert "domingo" in texto.lower()
    assert "loja(s) de rua não abrem" in texto


def test_ano_anterior_usa_a_janela_de_364_dias(painel_diego: dict) -> None:
    texto = _texto(fallback.responder(painel_diego, "estamos melhor que o ano passado?"))

    assert "+8,3%" in texto
    assert "364 dias" in texto


def test_quem_esta_mal_usa_os_alertas_do_painel(painel_diego: dict) -> None:
    texto = _texto(fallback.responder(painel_diego, "quem está mal?"))

    # O pior atingimento da loja em outubro é o do Lucas (60,2%).
    assert "Lucas Moreira" in texto
    assert "60,2%" in texto


def test_melhor_responde_o_primeiro_do_ranking(painel_diego: dict) -> None:
    texto = _texto(fallback.responder(painel_diego, "quem está melhor?"))

    melhor = painel_diego["ranking"][0]
    assert melhor["nome"] in texto


def test_indicador_especifico_traz_a_formula(painel_diego: dict) -> None:
    ticket = _texto(fallback.responder(painel_diego, "qual o ticket médio?"))
    conversao = _texto(fallback.responder(painel_diego, "como está a conversão?"))

    assert "Ticket médio" in ticket
    assert "valor_vendido ÷ vendas" in ticket
    assert "vendas ÷ atendimentos" in conversao


def test_pa_nao_e_confundido_com_palavra_comum(painel_diego: dict) -> None:
    """"p.a" só casa com ponto: "para" e "passado" não podem virar P.A."""
    texto = _texto(fallback.responder(painel_diego, "e o p.a.?"))
    passado = _texto(fallback.responder(painel_diego, "o passado foi bom?"))

    assert "Conta: pecas ÷ vendas" in texto
    # "passado" não é pergunta sobre P.A.: cai na declaração de limite.
    assert "Não há dado no contexto" in passado


# ---------------------------------------------------------------------------
# Fora do contexto
# ---------------------------------------------------------------------------


def test_pergunta_fora_do_contexto_nao_inventa(painel_diego: dict) -> None:
    texto = _texto(fallback.responder(painel_diego, "qual é a cor da fachada?"))

    assert "Não há dado no contexto" in texto
    # A base não tem causa de queda: o fallback não pode sugerir clima ou reforma.
    assert "chuva" not in texto
    assert "reforma" not in texto


def test_mes_parcial_explica_a_meta_cheia(dados: DadosAurora) -> None:
    painel = _painel(dados, resolver_perfil(dados, "marcos"), mes="2026-11")
    texto = _texto(fallback.responder(painel, "quanto falta para a meta?"))

    assert "meta é do mês cheio" in texto
    assert "1 de 30 dias" in texto


# ---------------------------------------------------------------------------
# Visão do próprio vendedor
# ---------------------------------------------------------------------------


def test_vendedor_nao_recebe_ranking_por_pergunta(painel_bianca: dict) -> None:
    pior = _texto(fallback.responder(painel_bianca, "quem está mal?"))
    melhor = _texto(fallback.responder(painel_bianca, "quem está melhor?"))

    assert "Não há ranking nesta visão" in pior
    assert "Não há ranking nesta visão" in melhor


def test_vendedor_sem_comparacao_ano_a_ano(painel_bianca: dict) -> None:
    texto = _texto(
        fallback.responder(painel_bianca, "estamos melhor que o ano passado?")
    )

    assert "não há comparação por vendedor" in texto


def test_vendedor_recebe_a_propria_comissao(painel_bianca: dict) -> None:
    texto = _texto(fallback.responder(painel_bianca, "quanto vou receber?"))

    # "quanto vou receber?" não é intenção conhecida: cai na declaração de limite.
    assert "Não há dado no contexto" in texto

    comissao = _texto(fallback.responder(painel_bianca, "minha comissão"))
    assert "R$ 1.675,71" in comissao


def test_vendedor_responde_quanto_falta(painel_bianca: dict) -> None:
    texto = _texto(fallback.responder(painel_bianca, "quanto falta?"))
    assert "foi batida" in texto


# ---------------------------------------------------------------------------
# Integração com o provedor determinístico
# ---------------------------------------------------------------------------


def test_provedor_deterministico_usa_a_pergunta(painel_diego: dict) -> None:
    """O contrato do provedor é o mesmo; o que muda é a resposta."""
    ctx = contexto.montar_contexto(painel_diego)
    provedor = provedores.ProvedorDeterministico(painel_diego)

    sem_pergunta = provedor.gerar(ctx, None)
    com_pergunta = provedor.gerar(ctx, "quanto falta para a meta?")

    assert sem_pergunta.origem == "fallback"
    assert com_pergunta.origem == "fallback"
    assert sem_pergunta.resumo != com_pergunta.resumo
    assert "foi batida" in com_pergunta.resumo


def test_ranking_do_vendedor_continua_vazio(
    dados: DadosAurora, painel_bianca: dict
) -> None:
    """Guarda a decisão de privacidade no lugar onde ela é construída."""
    perfil = resolver_perfil(dados, "bianca")

    assert rankings.construir_ranking(dados, perfil, MES, DATA_LIMITE) == []
    assert painel_bianca["ranking"] == []
    assert painel_bianca["destaques"] == []


# ---------------------------------------------------------------------------
# Regressão: a pergunta de volume responde o indicador pedido
# ---------------------------------------------------------------------------


def test_pergunta_de_volume_nao_devolve_vendas_no_lugar_do_pedido(
    painel_diego: dict,
) -> None:
    """Perguntas de peças e de atendimentos têm respostas distintas.

    Antes, as três caíam em `vendas` e devolviam o mesmo número.
    """
    pecas = _texto(fallback.responder(painel_diego, "quantas peças?"))
    atendimentos = _texto(
        fallback.responder(painel_diego, "quantos atendimentos?")
    )

    assert "Peças em 2026-10" in pecas
    assert "Atendimentos em 2026-10" in atendimentos
    assert pecas != atendimentos


def test_volume_generico_responde_os_tres_indicadores(painel_diego: dict) -> None:
    texto = _texto(fallback.responder(painel_diego, "me dá o volume"))

    assert "Vendas:" in texto
    assert "Peças:" in texto
    assert "Atendimentos:" in texto


def test_resumo_do_vendedor_cita_a_pessoa_e_nao_as_lojas(
    painel_bianca: dict,
) -> None:
    resumo = str(fallback.responder(painel_bianca, None)["resumo"])

    assert "Bianca Rocha vendeu" in resumo
    assert "as lojas do escopo" not in resumo
