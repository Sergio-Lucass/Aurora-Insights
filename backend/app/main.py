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

from app.config import settings
from app.data.loader import load_aurora_data
from app.data.validation import ensure_valid, validate_aurora_data
from app.routes import health


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    data = load_aurora_data(settings.data_dir)
    report = validate_aurora_data(
        data, as_of_date=settings.as_of_date, data_cutoff=settings.data_cutoff
    )
    ensure_valid(report)

    app.state.aurora = data
    app.state.validation = report
    yield


app = FastAPI(title="Aurora Insights API", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(health.router)
