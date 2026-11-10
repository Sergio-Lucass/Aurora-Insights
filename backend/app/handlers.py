"""Handlers globais de exceção do FastAPI.

Aqui é onde "exceção -> status HTTP -> JSON" acontece, uma única vez para toda a
API. Antes desta refatoração, cada rota repetia o mesmo ``try/except``:

    try:
        perfil = resolver_perfil(dados, identificador)
    except (PerfilDesconhecido, EscopoInvalido) as erro:
        raise HTTPException(status_code=404, detail=str(erro))

Com os handlers registrados abaixo, a rota chama o serviço direto e **deixa o
erro subir**. Quem sabe que ``PerfilDesconhecido`` é 404 é a própria exceção
(``status_http``), e a tradução para JSON é feita uma vez só.

Quatro handlers, quatro naturezas de erro:

===========================  =========================================
erro                         resposta
===========================  =========================================
``ErroDeAplicacao``          status e código definidos pela exceção
``RequestValidationError``   422 com a lista de campos inválidos
``HTTPException``            status original (404 de rota, 405 etc.)
``Exception``                500 genérico, sem stack trace no cliente
===========================  =========================================

O handler de ``Exception`` é a última barreira: qualquer falha não prevista
(código com bug, biblioteca que lançou) vira ``{"detail": "erro interno
inesperado"}``. O traceback fica no log do servidor, identificado pelo
``requisicao_id`` que também vai na resposta — sem expor caminho local,
credencial ou stack trace ao cliente.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as ErroHTTPStarlette
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.erros import ErroDeAplicacao
from app.registro import REGISTRADOR_APLICACAO, obter_registrador

_registro = obter_registrador(REGISTRADOR_APLICACAO)

MENSAGEM_INTERNA = "erro interno inesperado; informe o requisicao_id ao suporte"
CODIGO_INTERNO = "ERRO_INTERNO"
CODIGO_VALIDACAO = "REQUISICAO_INVALIDA"
CODIGO_HTTP = "ERRO_HTTP"


def registrar_handlers(app: FastAPI) -> None:
    """Registra os quatro handlers globais. Chamado uma vez em ``main.py``."""
    app.add_exception_handler(ErroDeAplicacao, _erro_de_dominio)
    app.add_exception_handler(RequestValidationError, _erro_de_validacao)
    app.add_exception_handler(ErroHTTPStarlette, _erro_http)
    app.add_exception_handler(Exception, _erro_inesperado)


def _requisicao_id(requisicao: Request) -> str | None:
    """Id gerado pelo middleware; ``None`` se a falha ocorreu antes dele."""
    return getattr(requisicao.state, "requisicao_id", None)


def _resposta(
    requisicao: Request,
    *,
    status: int,
    codigo: str,
    detail: str | list[dict[str, Any]],
) -> JSONResponse:
    """Monta a resposta de erro no formato único de ``schemas/erros.py``."""
    corpo: dict[str, Any] = {
        "detail": detail,
        "codigo": codigo,
        "requisicao_id": _requisicao_id(requisicao),
    }
    resposta = JSONResponse(status_code=status, content=jsonable_encoder(corpo))
    identificador = corpo["requisicao_id"]
    if identificador:
        # Ajuda a correlacionar o erro que o usuário viu com a linha de log.
        resposta.headers["X-Request-ID"] = identificador
    return resposta


def _erro_de_dominio(requisicao: Request, erro: ErroDeAplicacao) -> JSONResponse:
    """Converte um erro previsto usando o status e o código da própria exceção.

    Um erro novo de domínio passa a funcionar aqui sem tocar neste arquivo:
    basta declarar ``codigo`` e ``status_http`` na classe.
    """
    mensagem = f"{requisicao.method} {requisicao.url.path} | {erro.codigo} | {erro.mensagem}"
    if erro.status_http >= 500:
        _registro.error("%s", mensagem)
    else:
        _registro.warning("%s", mensagem)

    return _resposta(
        requisicao,
        status=erro.status_http,
        codigo=erro.codigo,
        detail=erro.mensagem,
    )


def _erro_de_validacao(
    requisicao: Request, erro: RequestValidationError
) -> JSONResponse:
    """422 com a lista de campos inválidos, sem ecoar o corpo enviado.

    O FastAPI inclui ``input`` em cada item de erro. Aqui só ficam ``loc``,
    ``msg`` e ``type``: o suficiente para o frontend apontar o campo, sem
    devolver ao cliente o valor que ele mandou (que pode conter dado sensível).
    """
    detalhes = [
        {
            "loc": list(item.get("loc", ())),
            "msg": item.get("msg", ""),
            "type": item.get("type", ""),
        }
        for item in erro.errors()
    ]
    _registro.warning(
        "%s %s | %s | %s",
        requisicao.method,
        requisicao.url.path,
        CODIGO_VALIDACAO,
        detalhes,
    )
    return _resposta(
        requisicao,
        status=422,
        codigo=CODIGO_VALIDACAO,
        detail=detalhes,
    )


def _erro_http(requisicao: Request, erro: ErroHTTPStarlette) -> JSONResponse:
    """Preserva o status de um ``HTTPException`` (404 de rota, 405, etc.)."""
    status = erro.status_code
    detail: Any = erro.detail
    # `detail` de HTTPException pode ser qualquer coisa; string é o caso comum.
    if not isinstance(detail, (str, list)):
        detail = str(detail)

    mensagem = f"{requisicao.method} {requisicao.url.path} | HTTP {status}"
    if status >= 500:
        _registro.error("%s", mensagem)
    else:
        _registro.warning("%s", mensagem)

    return _resposta(
        requisicao,
        status=status,
        codigo=CODIGO_HTTP,
        detail=detail,
    )


def _erro_inesperado(requisicao: Request, erro: Exception) -> JSONResponse:
    """Última barreira: 500 genérico.

    Não registra o traceback de novo — o middleware já registrou, com o mesmo
    ``requisicao_id``. Aqui só se confirma a resposta enviada, para o log ficar
    com uma linha por falha em vez de duas.
    """
    _registro.error(
        "%s %s | %s | resposta %d",
        requisicao.method,
        requisicao.url.path,
        CODIGO_INTERNO,
        500,
    )
    return _resposta(
        requisicao,
        status=500,
        codigo=CODIGO_INTERNO,
        detail=MENSAGEM_INTERNA,
    )
