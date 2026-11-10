"""Aplicação FastAPI do Aurora Insights.

No startup a base da Aurora é carregada e validada uma única vez e mantida em
memória. Se a base não passar na validação, o processo não sobe: servir números
de uma base inconsistente é pior do que falhar de forma visível.

Execução (a partir de `backend/`):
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
from app.routes import dashboards, health, insights


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI) -> AsyncIterator[None]:
    dados = carregar_dados_aurora(configuracao.diretorio_dados)
    relatorio = validar_dados_aurora(
        dados, data_referencia=configuracao.data_referencia, data_limite=configuracao.data_limite
    )
    garantir_validade(relatorio)

    app.state.dados = dados
    app.state.validacao = relatorio
    yield


app = FastAPI(title="Aurora Insights API", version="0.4.0", lifespan=ciclo_de_vida)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(configuracao.origens_cors),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(health.router)
app.include_router(dashboards.router)
app.include_router(insights.router)
