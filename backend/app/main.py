"""Aplicação FastAPI do Aurora Insights.

Nesta etapa a API expõe apenas o health check. O carregamento da base, os
endpoints de dashboard por perfil e a integração com a IA entram nas próximas
tarefas, em commits separados.

Execução (a partir de `backend/`):
    uvicorn app.main:app --reload --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes import health

app = FastAPI(title="Aurora Insights API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(health.router)
