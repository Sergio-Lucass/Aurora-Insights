"""Testes do tratamento centralizado de erros.

Sem ``httpx``/``TestClient`` (não são dependências do projeto), os handlers e o
middleware são exercitados diretamente, com um ``Request`` montado a partir de um
escopo ASGI mínimo. É o teste da regra, não do transporte.

Cobertura:

- hierarquia das exceções (código, status e compatibilidade com
  ``ValueError``/``RuntimeError``);
- os quatro handlers globais (domínio, validação, HTTP e inesperado);
- o middleware (id da requisição no cabeçalho e no ``request.state``, e
  propagação da exceção sem engolir);
- o registro dos handlers e do middleware na aplicação real.
"""

from __future__ import annotations

import asyncio
import json

import pytest
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as ErroHTTPStarlette
from starlette.requests import Request
from starlette.responses import Response

from app import handlers
from app.erros import (
    ErroDeAplicacao,
    ErroDeDados,
    EscopoInvalido,
    MesForaDaBase,
    PerfilDesconhecido,
    RespostaDeIARejeitada,
)
from app.middleware import CABECALHO_REQUISICAO, MiddlewareDeRequisicao
from app.services.deepseek_client import ErroDeepSeek

IDENTIFICADOR = "abc123def456"


def _requisicao(caminho: str = "/api/dashboard/bianca", metodo: str = "GET") -> Request:
    """``Request`` mínimo, suficiente para os handlers lerem método e caminho."""
    escopo = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": metodo,
        "scheme": "http",
        "path": caminho,
        "raw_path": caminho.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }
    requisicao = Request(escopo)
    requisicao.state.requisicao_id = IDENTIFICADOR
    return requisicao


def _corpo(resposta: Response) -> dict:
    return json.loads(resposta.body)


# ---------------------------------------------------------------------------
# Hierarquia das exceções
# ---------------------------------------------------------------------------


def test_perfil_desconhecido_e_404_e_continua_value_error() -> None:
    erro = PerfilDesconhecido("perfil desconhecido")

    assert isinstance(erro, ErroDeAplicacao)
    # Compatibilidade: o código anterior fazia `pytest.raises(ValueError)`.
    assert isinstance(erro, ValueError)
    assert erro.codigo == "PERFIL_DESCONHECIDO"
    assert erro.status_http == 404


def test_mes_fora_da_base_e_400() -> None:
    erro = MesForaDaBase("mês fora da base")

    assert isinstance(erro, ValueError)
    assert erro.codigo == "MES_FORA_DA_BASE"
    assert erro.status_http == 400


def test_escopo_invalido_preserva_o_404_da_t4() -> None:
    erro = EscopoInvalido("escopo quebrado")

    assert erro.codigo == "ESCOPO_INVALIDO"
    assert erro.status_http == 404


def test_falha_de_ia_e_servico_indisponivel() -> None:
    assert isinstance(ErroDeepSeek("fora"), ErroDeAplicacao)
    assert ErroDeepSeek("fora").status_http == 503
    assert RespostaDeIARejeitada("inventou").status_http == 502


def test_erro_de_dados_e_503() -> None:
    assert ErroDeDados.status_http == 503


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------


def test_handler_de_dominio_usa_status_e_codigo_da_excecao() -> None:
    resposta = handlers._erro_de_dominio(
        _requisicao(), PerfilDesconhecido("perfil desconhecido: 'bianca'")
    )
    corpo = _corpo(resposta)

    assert resposta.status_code == 404
    assert corpo["codigo"] == "PERFIL_DESCONHECIDO"
    assert corpo["detail"] == "perfil desconhecido: 'bianca'"
    assert corpo["requisicao_id"] == IDENTIFICADOR
    assert resposta.headers["X-Request-ID"] == IDENTIFICADOR


def test_handler_de_validacao_nao_ecoa_o_corpo_enviado() -> None:
    erro = RequestValidationError(
        [
            {
                "loc": ("query", "mes"),
                "msg": "String should match pattern",
                "type": "string_pattern_mismatch",
                "input": "13",  # não pode aparecer na resposta
            }
        ]
    )
    resposta = handlers._erro_de_validacao(_requisicao("/api/dashboard/diego"), erro)
    corpo = _corpo(resposta)

    assert resposta.status_code == 422
    assert corpo["codigo"] == "REQUISICAO_INVALIDA"
    assert corpo["detail"] == [
        {
            "loc": ["query", "mes"],
            "msg": "String should match pattern",
            "type": "string_pattern_mismatch",
        }
    ]
    assert "input" not in corpo["detail"][0]


def test_handler_http_preserva_o_status_original() -> None:
    resposta = handlers._erro_http(_requisicao("/rota-inexistente"), ErroHTTPStarlette(404))
    corpo = _corpo(resposta)

    assert resposta.status_code == 404
    assert corpo["codigo"] == "ERRO_HTTP"
    assert corpo["detail"] == "Not Found"


def test_handler_inesperado_nao_expoe_a_mensagem_interna() -> None:
    erro = RuntimeError("falha em C:\\Users\\alguem\\segredo.py com chave sk-123")

    resposta = handlers._erro_inesperado(_requisicao(), erro)
    corpo = _corpo(resposta)

    assert resposta.status_code == 500
    assert corpo["codigo"] == "ERRO_INTERNO"
    assert corpo["detail"] == handlers.MENSAGEM_INTERNA
    # Nada do conteúdo interno vaza para o cliente.
    assert "segredo" not in json.dumps(corpo)
    assert "sk-123" not in json.dumps(corpo)


# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------


def test_middleware_gera_id_e_devolve_no_cabecalho() -> None:
    requisicao = _requisicao()
    resposta = Response("ok")

    async def chamar(_: Request) -> Response:
        return resposta

    resultado = asyncio.run(
        MiddlewareDeRequisicao(app=None).dispatch(requisicao, chamar)
    )

    identificador = resultado.headers[CABECALHO_REQUISICAO]
    assert len(identificador) == 12
    assert requisicao.state.requisicao_id == identificador


def test_middleware_propaga_a_excecao_e_preserva_o_id() -> None:
    requisicao = _requisicao()

    async def chamar(_: Request) -> Response:
        raise RuntimeError("falha")

    with pytest.raises(RuntimeError, match="falha"):
        asyncio.run(
            MiddlewareDeRequisicao(app=None).dispatch(requisicao, chamar)
        )

    # O id existe mesmo quando a requisição falha: é o que liga resposta e log.
    assert len(requisicao.state.requisicao_id) == 12


# ---------------------------------------------------------------------------
# Registro na aplicação
# ---------------------------------------------------------------------------


def test_aplicacao_registra_handlers_e_middleware() -> None:
    from app.main import app as aplicacao

    registrados = aplicacao.exception_handlers

    assert registrados[ErroDeAplicacao] is handlers._erro_de_dominio
    assert registrados[RequestValidationError] is handlers._erro_de_validacao
    assert registrados[ErroHTTPStarlette] is handlers._erro_http
    assert registrados[Exception] is handlers._erro_inesperado
    assert any(
        middleware.cls is MiddlewareDeRequisicao
        for middleware in aplicacao.user_middleware
    )
