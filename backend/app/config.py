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

DIRETORIO_BACKEND = Path(__file__).resolve().parents[1]  # backend/
RAIZ_PROJETO = DIRETORIO_BACKEND.parent  # raiz do repositório

load_dotenv(DIRETORIO_BACKEND / ".env", override=False)


@dataclass(frozen=True)
class Configuracao:
    """Parâmetros de execução da API."""

    data_referencia: date
    data_limite: date
    diretorio_dados: Path
    origens_cors: tuple[str, ...]
    chave_deepseek: str | None
    modelo_deepseek: str
    tempo_limite_deepseek_ms: int


def _dividir_lista(valor: str) -> tuple[str, ...]:
    return tuple(item.strip() for item in valor.split(",") if item.strip())


def _inteiro_do_ambiente(nome: str, padrao: int) -> int:
    """Lê um inteiro do ambiente sem derrubar o startup.

    Um valor inválido em `DEEPSEEK_TIMEOUT_MS` usa o padrão: configuração errada
    de tempo limite não deve impedir a API de subir.
    """
    bruto = os.getenv(nome)
    if bruto is None or not bruto.strip():
        return padrao
    try:
        return int(bruto)
    except ValueError:
        return padrao


def carregar_configuracao() -> Configuracao:
    return Configuracao(
        # Manhã da demo: segunda-feira, 02/11/2026.
        data_referencia=date(2026, 11, 2),
        # Último dia com vendas na base.
        data_limite=date(2026, 11, 1),
        diretorio_dados=RAIZ_PROJETO / "dados" / "desafio-2-dashboards",
        origens_cors=_dividir_lista(os.getenv("CORS_ORIGINS", "http://localhost:3000")),
        chave_deepseek=os.getenv("DEEPSEEK_API_KEY") or None,
        modelo_deepseek=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        tempo_limite_deepseek_ms=_inteiro_do_ambiente("DEEPSEEK_TIMEOUT_MS", 15000),
    )


configuracao = carregar_configuracao()
