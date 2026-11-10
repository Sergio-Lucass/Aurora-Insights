"""Middleware de requisição.

Separação de responsabilidades (exigida pela Etapa 4 do refactor)
-----------------------------------------------------------------
O middleware cuida do que é **transversal a toda requisição**, independentemente
do que ela faz ou de qual erro ela levanta:

- gera o ``requisicao_id`` e o disponibiliza em ``request.state``;
- mede o tempo total;
- registra uma linha de log por requisição;
- devolve o id no cabeçalho ``X-Request-ID``.

Ele **não** traduz exceções em JSON. Isso é papel dos exception handlers
(``app/handlers.py``), que conhecem o tipo de cada erro e o status correto. Se o
middleware capturasse tudo, todo erro viraria a mesma resposta e o status
HTTP deixaria de significar alguma coisa — exatamente o que o prompt proíbe.

O bloco ``except`` existe só para registrar a falha com o id da requisição e
**relança a exceção**. Nada é silenciado: quem decide a resposta é o handler.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.registro import REGISTRADOR_REQUISICAO, obter_registrador

CABECALHO_REQUISICAO = "X-Request-ID"

_registro = obter_registrador(REGISTRADOR_REQUISICAO)


class MiddlewareDeRequisicao(BaseHTTPMiddleware):
    """Identifica, cronometra e registra cada requisição HTTP."""

    async def dispatch(
        self,
        requisicao: Request,
        chamar_proximo: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        identificador = uuid.uuid4().hex[:12]
        # O handler de exceção lê este valor para correlacionar resposta e log.
        requisicao.state.requisicao_id = identificador
        inicio = time.perf_counter()

        try:
            resposta = await chamar_proximo(requisicao)
        except Exception as erro:
            duracao = (time.perf_counter() - inicio) * 1000
            # `exception` inclui o traceback no log do servidor. O cliente não
            # recebe nada disso: o handler global devolve uma mensagem genérica.
            _registro.exception(
                "%s %s | exceção não tratada (%s) | %s | %.1f ms",
                requisicao.method,
                requisicao.url.path,
                type(erro).__name__,
                identificador,
                duracao,
            )
            raise

        duracao = (time.perf_counter() - inicio) * 1000
        _registro.info(
            "%s %s | %d | %.1f ms | %s",
            requisicao.method,
            requisicao.url.path,
            resposta.status_code,
            duracao,
            identificador,
        )
        resposta.headers[CABECALHO_REQUISICAO] = identificador
        return resposta
