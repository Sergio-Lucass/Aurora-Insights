"""Testes de contrato HTTP das rotas principais.

Estes testes sobem a aplicação de verdade (``TestClient`` + lifespan), então
validam o caminho completo que o frontend percorre: startup com carga e
validação da base, rota, serviço e handler global de erro.

O que fica coberto:

============  ===========================================================
status        quando acontece
============  ===========================================================
200           health, lista de perfis, dashboard e insights válidos
400           mês fora da base de metas
404           perfil desconhecido e rota inexistente
405           método HTTP errado
422           parâmetro/corpo inválido (inclui campo extra no pedido)
500           falha não prevista, com corpo padrão e requisicao_id
============  ===========================================================

A IA nunca é chamada: ``sem_ia`` substitui o provedor por ``None``, então a
resposta sai com ``origem="fallback"``. Teste de contrato não depende de rede,
de chave configurada nem da latência da DeepSeek.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import configuracao
from app.limites import MAXIMO_POR_MINUTO, LimiteDeInsights
from app.main import app
from app.services import insights as servico_insights
from app.services.provedores import ProvedorIA

PERFIS = ("marcos", "patricia", "diego", "bianca")


@pytest.fixture(scope="module")
def cliente() -> TestClient:
    """Cliente HTTP com o lifespan executado uma vez (carga da base).

    ``raise_server_exceptions=False`` é o que permite assertar o 500: sem ele o
    ``TestClient`` relança a exceção depois que o handler global já respondeu.
    """
    with TestClient(app, raise_server_exceptions=False) as cliente_de_teste:
        yield cliente_de_teste


@pytest.fixture(autouse=True)
def limite_isolado(cliente: TestClient) -> None:
    """Cada teste começa com a cota zerada.

    Sem isso, a ordem dos testes passaria a importar: os insights válidos de um
    caso consumiriam a cota do seguinte.
    """
    app.state.limite = LimiteDeInsights()


@pytest.fixture
def sem_ia(monkeypatch: pytest.MonkeyPatch) -> None:
    """Força o caminho determinístico, sem chamada externa."""

    def provedor_ausente(cliente: object | None = None) -> None:
        return None

    monkeypatch.setattr(servico_insights, "_provedor_de_ia", provedor_ausente)


@pytest.fixture
def ia_contadora(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """IA falsa que conta quantas vezes foi chamada."""
    chamadas: list[int] = []

    class ClienteContador:
        def consultar(self, mensagens: list[dict[str, str]]) -> str:
            chamadas.append(1)
            return (
                '{"resumo": "Tudo certo.", "destaques_positivos": [], '
                '"pontos_de_atencao": [], "recomendacoes": []}'
            )

    monkeypatch.setattr(
        servico_insights,
        "_provedor_de_ia",
        lambda cliente=None: ProvedorIA(ClienteContador()),
    )
    return chamadas


def _corpo_de_erro(resposta) -> dict:
    """Valida o formato único de erro; ``detail`` é texto ou lista (422)."""
    corpo = resposta.json()
    assert isinstance(corpo.get("detail"), (str, list))
    assert isinstance(corpo.get("codigo"), str)
    return corpo


# ---------------------------------------------------------------------------
# 200 — caminho feliz
# ---------------------------------------------------------------------------


def test_health_confirma_base_carregada(cliente: TestClient) -> None:
    resposta = cliente.get("/api/health")

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["situacao"] == "ok"
    assert corpo["dados_carregados"] is True
    assert corpo["diretorio_encontrado"] is True
    assert corpo["hash_base"]
    assert resposta.headers["X-Request-ID"]


def test_profiles_lista_os_quatro_perfis(cliente: TestClient) -> None:
    resposta = cliente.get("/api/profiles")

    assert resposta.status_code == 200
    perfis = resposta.json()["perfis"]
    assert [perfil["identificador"] for perfil in perfis] == list(PERFIS)


@pytest.mark.parametrize("perfil", PERFIS)
def test_dashboard_de_cada_perfil_responde_200(
    cliente: TestClient, perfil: str
) -> None:
    resposta = cliente.get(f"/api/dashboard/{perfil}")

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["perfil"]["identificador"] == perfil
    assert corpo["periodo"]["mes"] == "2026-10"
    assert corpo["periodo"]["parcial"] is False
    assert corpo["indicadores"]
    assert corpo["meta_info"]


def test_dashboard_sem_meta_pedida_usa_o_ultimo_mes_completo(
    cliente: TestClient,
) -> None:
    resposta = cliente.get("/api/dashboard/patricia")

    assert resposta.status_code == 200
    # Novembro está aberto (só 01/11): o padrão tem de ser o mês fechado.
    assert resposta.json()["periodo"]["mes"] == "2026-10"


def test_dashboard_de_mes_parcial_declara_leitura_parcial(
    cliente: TestClient,
) -> None:
    resposta = cliente.get("/api/dashboard/marcos", params={"mes": "2026-11"})

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["periodo"]["parcial"] is True
    assert "Mês parcial" in corpo["meta"]["observacao"]
    assert any(alerta["tipo"] == "mes_parcial" for alerta in corpo["alertas"])


@pytest.mark.parametrize("perfil", PERFIS)
def test_insights_de_cada_perfil_responde_200(
    cliente: TestClient, perfil: str, sem_ia: None
) -> None:
    resposta = cliente.post(
        "/api/insights",
        json={"perfil": perfil, "pergunta": "Como estamos hoje?"},
    )

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["perfil"] == perfil
    assert corpo["origem"] == "fallback"
    assert corpo["resumo"]
    assert corpo["aviso"].startswith("Chave da DeepSeek não configurada")


# ---------------------------------------------------------------------------
# 400 / 404 / 405 / 422 — recusas previstas
# ---------------------------------------------------------------------------


def test_dashboard_de_mes_fora_da_base_responde_400(cliente: TestClient) -> None:
    # A base cobre 2026-08 a 2026-11; 2025-01 está fora dela.
    resposta = cliente.get("/api/dashboard/marcos", params={"mes": "2025-01"})

    assert resposta.status_code == 400
    assert _corpo_de_erro(resposta)["codigo"] == "MES_FORA_DA_BASE"


def test_dashboard_de_perfil_desconhecido_responde_404(
    cliente: TestClient,
) -> None:
    resposta = cliente.get("/api/dashboard/inexistente")

    assert resposta.status_code == 404
    assert _corpo_de_erro(resposta)["codigo"] == "PERFIL_DESCONHECIDO"


def test_dashboard_com_mes_em_formato_invalido_responde_422(
    cliente: TestClient,
) -> None:
    resposta = cliente.get("/api/dashboard/marcos", params={"mes": "outubro"})

    assert resposta.status_code == 422
    corpo = _corpo_de_erro(resposta)
    assert corpo["codigo"] == "REQUISICAO_INVALIDA"
    assert isinstance(corpo["detail"], list)


def test_insights_sem_perfil_responde_422(cliente: TestClient) -> None:
    resposta = cliente.post("/api/insights", json={"pergunta": "E aí?"})

    assert resposta.status_code == 422
    assert _corpo_de_erro(resposta)["codigo"] == "REQUISICAO_INVALIDA"


def test_insights_recusa_escopo_enviado_pelo_cliente(
    cliente: TestClient,
) -> None:
    """O recorte é resolvido no servidor; o cliente não escolhe lojas."""
    resposta = cliente.post(
        "/api/insights",
        json={"perfil": "marcos", "lojas": ["L004"]},
    )

    assert resposta.status_code == 422
    assert _corpo_de_erro(resposta)["codigo"] == "REQUISICAO_INVALIDA"


def test_insights_de_perfil_desconhecido_responde_404(
    cliente: TestClient, sem_ia: None
) -> None:
    resposta = cliente.post("/api/insights", json={"perfil": "ninguem"})

    assert resposta.status_code == 404
    assert _corpo_de_erro(resposta)["codigo"] == "PERFIL_DESCONHECIDO"


def test_insights_de_mes_fora_da_base_responde_400(
    cliente: TestClient, sem_ia: None
) -> None:
    resposta = cliente.post(
        "/api/insights", json={"perfil": "marcos", "mes": "2025-01"}
    )

    assert resposta.status_code == 400
    assert _corpo_de_erro(resposta)["codigo"] == "MES_FORA_DA_BASE"


def test_rota_inexistente_responde_404_em_json(cliente: TestClient) -> None:
    resposta = cliente.get("/api/nao-existe")

    assert resposta.status_code == 404
    assert _corpo_de_erro(resposta)["codigo"] == "ERRO_HTTP"


def test_metodo_errado_responde_405_em_json(cliente: TestClient) -> None:
    resposta = cliente.delete("/api/dashboard/marcos")

    assert resposta.status_code == 405
    assert _corpo_de_erro(resposta)["codigo"] == "ERRO_HTTP"


# ---------------------------------------------------------------------------
# 500 — última barreira
# ---------------------------------------------------------------------------


def test_falha_inesperada_responde_500_sem_vazar_detalhe(
    cliente: TestClient,
) -> None:
    # `None` faz a rota falhar com AttributeError: é uma falha não prevista,
    # exatamente o caso que o handler global precisa absorver. A restauração é
    # explícita porque `app` é compartilhado entre os testes; o monkeypatch do
    # pytest não devolve atributos de `app.state` de forma confiável.
    dados = app.state.dados
    app.state.dados = None
    try:
        resposta = cliente.get("/api/dashboard/marcos")
    finally:
        app.state.dados = dados

    assert resposta.status_code == 500
    corpo = _corpo_de_erro(resposta)
    assert corpo["codigo"] == "ERRO_INTERNO"
    assert "Traceback" not in resposta.text
    assert resposta.headers["X-Request-ID"]


# ---------------------------------------------------------------------------
# CORS — só a origem configurada recebe o cabeçalho
# ---------------------------------------------------------------------------


def test_cors_libera_a_origem_configurada(cliente: TestClient) -> None:
    origem = configuracao.origens_cors[0]

    resposta = cliente.get("/api/health", headers={"Origin": origem})

    assert resposta.status_code == 200
    assert resposta.headers["access-control-allow-origin"] == origem


def test_cors_nao_libera_origem_desconhecida(cliente: TestClient) -> None:
    resposta = cliente.get(
        "/api/health", headers={"Origin": "http://origem-nao-autorizada.example"}
    )

    assert resposta.status_code == 200
    assert "access-control-allow-origin" not in resposta.headers


# ---------------------------------------------------------------------------
# Limite de custo — a IA não é chamada além da cota
# ---------------------------------------------------------------------------


def test_limite_de_insights_usa_fallback_sem_chamar_a_ia(
    cliente: TestClient, ia_contadora: list[int]
) -> None:
    """A partir da 11ª chamada no minuto, a resposta não toca na DeepSeek."""
    respostas = [
        cliente.post("/api/insights", json={"perfil": "marcos"})
        for _ in range(MAXIMO_POR_MINUTO + 1)
    ]

    assert all(resposta.status_code == 200 for resposta in respostas)
    assert all(resposta.json()["origem"] == "ia" for resposta in respostas[:-1])
    assert len(ia_contadora) == MAXIMO_POR_MINUTO

    excedente = respostas[-1].json()
    assert excedente["origem"] == "fallback"
    assert excedente["aviso"].startswith(
        f"Limite de {MAXIMO_POR_MINUTO} insights por minuto"
    )
    # O conteúdo pedido continua sendo respondido, com os números do painel.
    assert excedente["resumo"]


def test_pedido_recusado_nao_consome_a_cota(
    cliente: TestClient, ia_contadora: list[int]
) -> None:
    """404 não chega a gastar crédito, então também não consome o limite."""
    for _ in range(MAXIMO_POR_MINUTO + 2):
        recusa = cliente.post("/api/insights", json={"perfil": "ninguem"})
        assert recusa.status_code == 404

    resposta = cliente.post("/api/insights", json={"perfil": "marcos"})

    assert resposta.status_code == 200
    assert resposta.json()["origem"] == "ia"
    assert len(ia_contadora) == 1
