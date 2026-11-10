"""Contratos de entrada e saída dos insights com IA.

O pedido aceita apenas perfil, pergunta e mês. Qualquer campo de escopo enviado
pelo cliente é recusado (`extra="forbid"`), porque o escopo é resolvido no
servidor a partir de `usuarios.csv`.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PedidoInsights(BaseModel):
    """O que o frontend pode pedir."""

    model_config = ConfigDict(extra="forbid")

    perfil: str = Field(max_length=50)
    pergunta: str | None = Field(default=None, max_length=500)
    mes: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}$")


class RespostaInsights(BaseModel):
    """Resposta do resumo, com a origem explícita (IA ou fallback)."""

    perfil: str
    origem: Literal["ia", "fallback"]
    resumo: str
    destaques_positivos: list[str]
    pontos_de_atencao: list[str]
    recomendacoes: list[str]
    numeros_citados: list[str]
    aviso: str | None = None
