"""Testes dos provedores de insight.

Dois objetivos:

1. **polimorfismo real** — o mesmo código de chamada (``_executar``, que recebe
   qualquer ``ProvedorDeInsights``) funciona com as duas implementações e
   devolve o mesmo tipo de resultado, com ``origem`` diferente;
2. **barreiras da IA** — cada motivo de rejeição levanta
   ``RespostaDeIARejeitada`` com o texto que vira o ``aviso`` do payload.

Nenhum teste chama a DeepSeek: o cliente é um fake injetado.
"""

from __future__ import annotations

import json

import pytest

from app.config import configuracao
from app.data.loader import DadosAurora, carregar_dados_aurora
from app.erros import RespostaDeIARejeitada
from app.services import contexto, paineis, provedores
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
def contexto_diego(painel_diego: dict) -> dict:
    return contexto.montar_contexto(painel_diego)


class ClienteFalso:
    """Cliente de IA controlado pelo teste."""

    def __init__(self, resposta: str) -> None:
        self.resposta = resposta
        self.mensagens: list[dict[str, str]] = []

    def consultar(self, mensagens: list[dict[str, str]]) -> str:
        self.mensagens = mensagens
        return self.resposta


def _resposta(**campos: object) -> str:
    """JSON de resposta com todos os campos do contrato preenchidos."""
    base = {
        "resumo": "A loja fechou o mês dentro do esperado.",
        "destaques_positivos": [],
        "pontos_de_atencao": [],
        "recomendacoes": [],
    }
    base.update(campos)
    return json.dumps(base, ensure_ascii=False)


def _executar(provedor: provedores.ProvedorDeInsights, ctx: dict) -> provedores.ResultadoInsights:
    """Chamada única, sem saber qual implementação está do outro lado.

    Esta função é a prova do polimorfismo: ela não tem nenhum ``if`` por tipo.
    """
    return provedor.gerar(ctx, pergunta=None)


def test_os_dois_provedores_cumprem_o_mesmo_contrato(
    painel_diego: dict, contexto_diego: dict
) -> None:
    ia = provedores.ProvedorIA(ClienteFalso(_resposta()))
    deterministico = provedores.ProvedorDeterministico(painel_diego)

    resultado_ia = _executar(ia, contexto_diego)
    resultado_deterministico = _executar(deterministico, contexto_diego)

    assert isinstance(ia, provedores.ProvedorDeInsights)
    assert isinstance(deterministico, provedores.ProvedorDeInsights)
    assert isinstance(resultado_ia, provedores.ResultadoInsights)
    assert isinstance(resultado_deterministico, provedores.ResultadoInsights)
    # A diferença está no dado (`origem`), não no tipo devolvido.
    assert resultado_ia.origem == "ia"
    assert resultado_deterministico.origem == "fallback"


def test_provedor_ia_aceita_resposta_sem_numero_inventado(
    contexto_diego: dict,
) -> None:
    resultado = _executar(
        provedores.ProvedorIA(ClienteFalso(_resposta())), contexto_diego
    )

    assert resultado.origem == "ia"
    assert resultado.resumo == "A loja fechou o mês dentro do esperado."


def test_provedor_ia_prompt_leva_contexto_e_pedido(contexto_diego: dict) -> None:
    cliente = ClienteFalso(_resposta())

    provedores.ProvedorIA(cliente).gerar(contexto_diego, pergunta="Como foi a semana?")

    assert "não invente" in cliente.mensagens[0]["content"].lower()
    assert "Contexto (JSON)" in cliente.mensagens[1]["content"]
    assert "Como foi a semana?" in cliente.mensagens[1]["content"]


def test_numero_fora_do_contexto_e_rejeitado(contexto_diego: dict) -> None:
    resposta = _resposta(resumo="A loja vendeu R$ 999.999,99 no mês.")

    with pytest.raises(RespostaDeIARejeitada, match="fora do contexto"):
        _executar(provedores.ProvedorIA(ClienteFalso(resposta)), contexto_diego)


def test_referencia_fora_do_contexto_e_rejeitada(contexto_diego: dict) -> None:
    resposta = _resposta(resumo="A loja L999 lidera o ranking.")

    with pytest.raises(RespostaDeIARejeitada, match="referência"):
        _executar(provedores.ProvedorIA(ClienteFalso(resposta)), contexto_diego)


def test_quantidade_por_extenso_e_rejeitada(contexto_diego: dict) -> None:
    resposta = _resposta(resumo="Três lojas ficaram abaixo da meta.")

    with pytest.raises(RespostaDeIARejeitada, match="extenso"):
        _executar(provedores.ProvedorIA(ClienteFalso(resposta)), contexto_diego)


def test_json_invalido_e_rejeitado(contexto_diego: dict) -> None:
    with pytest.raises(RespostaDeIARejeitada, match="formato"):
        _executar(
            provedores.ProvedorIA(ClienteFalso("isto não é json")), contexto_diego
        )


def test_json_cercado_por_markdown_e_aceito(contexto_diego: dict) -> None:
    resposta = "```json\n" + _resposta() + "\n```"

    resultado = _executar(
        provedores.ProvedorIA(ClienteFalso(resposta)), contexto_diego
    )

    assert resultado.origem == "ia"


def test_provedor_deterministico_nao_depende_do_contexto(painel_diego: dict) -> None:
    provedor = provedores.ProvedorDeterministico(painel_diego)

    # Contexto vazio: o determinístico lê o painel, não o contexto da IA.
    resultado = provedor.gerar({}, pergunta=None)

    assert resultado.origem == "fallback"
    assert resultado.resumo
    assert resultado.numeros_citados


def test_erros_dos_provedores_entram_na_hierarquia_da_aplicacao() -> None:
    erro = RespostaDeIARejeitada("teste")

    assert erro.codigo == "RESPOSTA_DA_IA_REJEITADA"
    assert erro.status_http == 502
    assert erro.mensagem == "teste"
