"""Health check da API.

Confirma que o processo subiu e que a base da Aurora foi carregada no startup.
O relatório completo de validação fica disponível em `python -m
app.data.validation`; aqui vai apenas o resumo e o hash da base, para rastrear
qual conjunto de arquivos está em uso.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.config import configuracao

router = APIRouter(prefix="/api", tags=["saude"])


class ResumoValidacao(BaseModel):
    erros: int
    avisos: int
    observacoes: int


class RespostaSaude(BaseModel):
    # `ok` ou `degradada`: o contrato é todo em português, e o valor saía em
    # inglês (`degraded`) — quem lesse o payload teria dois idiomas no mesmo JSON.
    situacao: Literal["ok", "degradada"]
    data_referencia: str
    data_limite: str
    diretorio_encontrado: bool
    dados_carregados: bool
    hash_base: str | None
    contagens: dict[str, int]
    validacao: ResumoValidacao | None


@router.get("/health", response_model=RespostaSaude)
def saude(requisicao: Request) -> RespostaSaude:
    dados = getattr(requisicao.app.state, "dados", None)
    relatorio = getattr(requisicao.app.state, "validacao", None)

    return RespostaSaude(
        situacao="ok" if dados is not None else "degradada",
        data_referencia=configuracao.data_referencia.isoformat(),
        data_limite=configuracao.data_limite.isoformat(),
        diretorio_encontrado=configuracao.diretorio_dados.is_dir(),
        dados_carregados=dados is not None,
        hash_base=dados.hash_conteudo if dados is not None else None,
        contagens=relatorio.contagens if relatorio is not None else {},
        validacao=ResumoValidacao(**relatorio.resumo()) if relatorio is not None else None,
    )
