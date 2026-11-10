"""Testes do serviço de insights, do fallback e das barreiras da IA.

Nenhum teste chama a DeepSeek de verdade. O cliente é um fake injetado, o que
permite provar o caminho da IA sem rede e sem chave.
"""

from __future__ import annotations

import json
import pytest

from app.config import configuracao
from app.data.loader import DadosAurora, carregar_dados_aurora
from app.services import fallback, insights, paineis
from app.services.deepseek_client import ErroDeepSeek
from app.services.perfis import resolver_perfil

MES = "2026-10"
DATA_LIMITE = configuracao.data_limite
DATA_REFERENCIA = configuracao.data_referencia

VALIDO_DIEGO = json.dumps(
    {
        "resumo": (
            "A loja L004 vendeu R$ 326.697,48, 103,0% da meta. "
            "A comissão do perfil foi R$ 327,47."
        ),
        "destaques_positivos": ["Atingimento de 103,0% da meta."],
        "pontos_de_atencao": ["A semana caiu 11,1% contra a anterior."],
        "recomendacoes": ["Revisar a queda da semana."],
    },
    ensure_ascii=False,
)


class ClienteFalso:
    """Cliente de IA controlado pelo teste."""

    def __init__(self, resposta: str | None = None, erro: Exception | None = None):
        self.resposta = resposta
        self.erro = erro
        self.mensagens: list[dict[str, str]] = []

    def consultar(self, mensagens: list[dict[str, str]]) -> str:
        self.mensagens = mensagens
        if self.erro is not None:
            raise self.erro
        assert self.resposta is not None
        return self.resposta


@pytest.fixture(scope="module")
def dados() -> DadosAurora:
    return carregar_dados_aurora(configuracao.diretorio_dados)


@pytest.fixture(scope="module")
def painel_diego(dados: DadosAurora) -> dict:
    return paineis.montar_painel(
        dados,
        resolver_perfil(dados, "diego"),
        mes=MES,
        data_limite=DATA_LIMITE,
        data_referencia=DATA_REFERENCIA,
    )


def _gerar(
    dados: DadosAurora,
    identificador: str,
    cliente: ClienteFalso,
    *,
    mes: str = MES,
    pergunta: str | None = None,
) -> dict:
    return insights.gerar_insights(
        dados,
        resolver_perfil(dados, identificador),
        mes=mes,
        pergunta=pergunta,
        data_limite=DATA_LIMITE,
        data_referencia=DATA_REFERENCIA,
        cliente=cliente,
    )


def test_ia_valida_e_usada(dados: DadosAurora) -> None:
    resultado = _gerar(dados, "diego", ClienteFalso(VALIDO_DIEGO))

    assert resultado["origem"] == "ia"
    assert resultado["aviso"] is None
    assert "326.697,48" in resultado["resumo"]
    assert "326.697,48" in resultado["numeros_citados"]


def test_numero_inventado_cai_no_fallback(dados: DadosAurora) -> None:
    resposta = VALIDO_DIEGO.replace("326.697,48", "999.999,99")
    resultado = _gerar(dados, "diego", ClienteFalso(resposta))

    assert resultado["origem"] == "fallback"
    assert "fora do contexto" in resultado["aviso"].lower()
    assert "999.999,99" not in resultado["resumo"]


def test_referencia_inventada_cai_no_fallback(dados: DadosAurora) -> None:
    resposta = VALIDO_DIEGO.replace(
        "A loja L004", "A loja L999"
    )
    resultado = _gerar(dados, "diego", ClienteFalso(resposta))

    assert resultado["origem"] == "fallback"
    assert "referência" in resultado["aviso"].lower()


def test_json_invalido_cai_no_fallback(dados: DadosAurora) -> None:
    resultado = _gerar(dados, "diego", ClienteFalso("isto não é json"))

    assert resultado["origem"] == "fallback"
    assert "formato" in resultado["aviso"].lower()


def test_erro_da_api_cai_no_fallback(dados: DadosAurora) -> None:
    resultado = _gerar(
        dados, "diego", ClienteFalso(erro=ErroDeepSeek("indisponível"))
    )

    assert resultado["origem"] == "fallback"
    assert "IA indisponível" in resultado["aviso"]


def test_quantidade_por_extenso_cai_no_fallback(dados: DadosAurora) -> None:
    resposta = json.dumps(
        {
            "resumo": "Três lojas ficaram abaixo da meta.",
            "destaques_positivos": [],
            "pontos_de_atencao": [],
            "recomendacoes": [],
        },
        ensure_ascii=False,
    )
    resultado = _gerar(dados, "diego", ClienteFalso(resposta))

    assert resultado["origem"] == "fallback"
    assert "extenso" in resultado["aviso"].lower()


def test_comissao_de_terceiros_e_recusada(dados: DadosAurora) -> None:
    resposta = json.dumps(
        {
            "resumo": "A comissão de Bianca foi R$ 1.675,71.",
            "destaques_positivos": [],
            "pontos_de_atencao": [],
            "recomendacoes": [],
        },
        ensure_ascii=False,
    )
    resultado = _gerar(dados, "diego", ClienteFalso(resposta))
    texto = " ".join(
        [
            resultado["resumo"],
            *resultado["destaques_positivos"],
            *resultado["pontos_de_atencao"],
            *resultado["recomendacoes"],
        ]
    )

    assert resultado["origem"] == "fallback"
    assert "1.675,71" not in texto


def test_prompt_leva_contexto_e_pedido(dados: DadosAurora) -> None:
    cliente = ClienteFalso(VALIDO_DIEGO)
    _gerar(dados, "diego", cliente, pergunta="Como foi a semana?")

    sistema = cliente.mensagens[0]["content"]
    usuario = cliente.mensagens[1]["content"]
    assert "não invente" in sistema.lower()
    assert "Contexto (JSON)" in usuario
    assert "Como foi a semana?" in usuario


def test_prompt_sem_pergunta_usa_resumo_de_segunda(dados: DadosAurora) -> None:
    cliente = ClienteFalso(VALIDO_DIEGO)
    _gerar(dados, "diego", cliente)

    assert "resumo de segunda-feira" in cliente.mensagens[1]["content"]


def test_json_cercado_por_markdown_e_aceito(dados: DadosAurora) -> None:
    cliente = ClienteFalso("```json\n" + VALIDO_DIEGO + "\n```")
    resultado = _gerar(dados, "diego", cliente)

    assert resultado["origem"] == "ia"


def test_fallback_diego_nao_expoe_comissao_de_terceiros(
    painel_diego: dict,
) -> None:
    resumo = fallback.gerar_resumo(painel_diego)
    texto = " ".join(
        [
            resumo["resumo"],
            *resumo["destaques_positivos"],
            *resumo["pontos_de_atencao"],
            *resumo["recomendacoes"],
        ]
    )

    assert "R$ 327,47" in texto
    assert "1.675,71" not in texto
    assert "caiu 11,1%" in resumo["resumo"]


def test_fallback_regional_e_rede(dados: DadosAurora) -> None:
    for identificador, trecho in (
        ("patricia", "a regional R1"),
        ("marcos", "a rede"),
    ):
        painel = paineis.montar_painel(
            dados,
            resolver_perfil(dados, identificador),
            mes=MES,
            data_limite=DATA_LIMITE,
            data_referencia=DATA_REFERENCIA,
        )
        resumo = fallback.gerar_resumo(painel)
        assert trecho in resumo["resumo"]


def test_fallback_de_novembro_e_parcial(dados: DadosAurora) -> None:
    painel = paineis.montar_painel(
        dados,
        resolver_perfil(dados, "marcos"),
        mes="2026-11",
        data_limite=DATA_LIMITE,
        data_referencia=DATA_REFERENCIA,
    )
    resumo = fallback.gerar_resumo(painel)
    texto = " ".join(
        [resumo["resumo"], *resumo["pontos_de_atencao"], *resumo["recomendacoes"]]
    )

    assert resumo["destaques_positivos"] == []
    assert "parcial" in texto.lower()
    assert "Aguardar o fechamento do mês" in texto


class ConfigSemChave:
    chave_deepseek = None
    modelo_deepseek = "deepseek-chat"
    tempo_limite_deepseek_ms = 1000


def test_sem_chave_usa_fallback_sem_chamar_a_api(
    dados: DadosAurora, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(insights, "configuracao", ConfigSemChave())

    resultado = insights.gerar_insights(
        dados,
        resolver_perfil(dados, "diego"),
        mes=MES,
        pergunta=None,
        data_limite=DATA_LIMITE,
        data_referencia=DATA_REFERENCIA,
        cliente=None,
    )

    assert resultado["origem"] == "fallback"
    assert "Chave da DeepSeek" in resultado["aviso"]


def test_pedido_recusa_escopo_enviado_pelo_cliente() -> None:
    from pydantic import ValidationError

    from app.schemas.insights import PedidoInsights

    with pytest.raises(ValidationError):
        PedidoInsights(perfil="diego", escopo="L001")
