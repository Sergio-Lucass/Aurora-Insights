"""Configuração central do backend do Aurora Insights.

A demo representa a manhã de segunda-feira, 02/11/2026. A data de referência e o
corte dos dados ficam fixos aqui, e não no relógio da máquina, para que os
números calculados sejam reproduzíveis em qualquer execução.

Segredos nunca ficam neste arquivo: são lidos de variáveis de ambiente,
carregadas de `backend/.env` quando ele existe (o `.env` está no `.gitignore`).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]  # backend/
PROJECT_ROOT = BACKEND_DIR.parent  # raiz do repositório

load_dotenv(BACKEND_DIR / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    """Parâmetros de execução da API."""

    as_of_date: date
    data_cutoff: date
    data_dir: Path
    cors_origins: tuple[str, ...]
    deepseek_api_key: str | None
    deepseek_model: str
    deepseek_timeout_ms: int


def _split_csv(value: str) -> tuple[str, ...]:
    return tuple(item.strip() for item in value.split(",") if item.strip())


def load_settings() -> Settings:
    return Settings(
        # Manhã da demo: segunda-feira, 02/11/2026.
        as_of_date=date(2026, 11, 2),
        # Último dia com vendas na base.
        data_cutoff=date(2026, 11, 1),
        data_dir=PROJECT_ROOT / "dados" / "desafio-2-dashboards",
        cors_origins=_split_csv(os.getenv("CORS_ORIGINS", "http://localhost:3000")),
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY") or None,
        deepseek_model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        deepseek_timeout_ms=int(os.getenv("DEEPSEEK_TIMEOUT_MS", "15000")),
    )


settings = load_settings()
