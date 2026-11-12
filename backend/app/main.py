"""Aplicação FastAPI do Aurora Insights.

No startup a base da Aurora é carregada e validada uma única vez e mantida em
memória. Se a base não passar na validação, o processo não sobe: servir números
de uma base inconsistente é pior do que falhar de forma visível.

Composição da aplicação (ordem importa)
---------------------------------------
1. ``configurar_registro()`` — log da aplicação, uma vez;
2. ``registrar_handlers(app)`` — handlers globais que traduzem exceção em JSON;
3. ``MiddlewareDeRequisicao`` — id, tempo e log por requisição;
4. ``CORSMiddleware`` — por último, para ser o mais externo. Assim até as
   respostas de erro (inclusive o 500 do handler global) saem com os cabeçalhos
   de CORS e o navegador consegue ler o corpo do erro;
5. routers: ``health``, ``dashboards`` e ``insights``.

Execução (a partir de ``backend/``):
    uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import configuracao
from app.data.loader import carregar_dados_aurora
from app.data.validation import garantir_validade, validar_dados_aurora
from app.handlers import registrar_handlers
from app.limites import LimiteDeInsights
from app.middleware import CABECALHO_REQUISICAO, MiddlewareDeRequisicao
from app.registro import REGISTRADOR_APLICACAO, configurar_registro, obter_registrador
from app.routes import dashboards, health, insights

_registro = obter_registrador(REGISTRADOR_APLICACAO)

configurar_registro()


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI) -> AsyncIterator[None]:
    """Carrega e valida a base antes de aceitar a primeira requisição."""
    dados = carregar_dados_aurora(configuracao.diretorio_dados)
    relatorio = validar_dados_aurora(
        dados,
        data_referencia=configuracao.data_referencia,
        data_limite=configuracao.data_limite,
    )
    # Falha fechado: base inválida interrompe o startup (ErroDeValidacao).
    garantir_validade(relatorio)

    app.state.dados = dados
    app.state.validacao = relatorio
    # Cota de chamadas pagas à IA: uma janela por processo, criada no startup
    # para não haver limite herdado entre execuções.
    app.state.limite = LimiteDeInsights()

    resumo = relatorio.resumo()
    _registro.info(
        "base carregada | hash=%s | %d erros, %d avisos, %d observações",
        dados.hash_conteudo,
        resumo["erros"],
        resumo["avisos"],
        resumo["observacoes"],
    )
    yield


app = FastAPI(title="Aurora Insights API", version="0.5.0", lifespan=ciclo_de_vida)

# Handlers primeiro: eles precisam existir antes de qualquer requisição.
registrar_handlers(app)

# Middleware de requisição (interno) e CORS (externo, adicionado por último).
app.add_middleware(MiddlewareDeRequisicao)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(configuracao.origens_cors),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    # Permite que o frontend leia o id da requisição para exibir no erro.
    expose_headers=[CABECALHO_REQUISICAO],
)

app.include_router(health.router)
app.include_router(dashboards.router)
app.include_router(insights.router)
