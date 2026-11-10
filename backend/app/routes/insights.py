"""Rota de insights com IA.

O corpo do POST traz apenas o perfil e a pergunta. O servidor resolve o escopo,
valida o mês e monta o contexto; o cliente não envia loja, regional nem filtro.

A rota devolve 200 mesmo quando a IA está indisponível: nesse caso o payload tem
`origem="fallback"` e um `aviso` explicando o motivo. A demo nunca quebra por
causa da API externa.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.config import configuracao
from app.schemas.insights import PedidoInsights, RespostaInsights
from app.services import paineis
from app.services.insights import gerar_insights
from app.services.metricas import mes_padrao
from app.services.perfis import (
    EscopoInvalido,
    PerfilDesconhecido,
    resolver_perfil,
)

router = APIRouter(prefix="/api", tags=["insights"])


@router.post("/insights", response_model=RespostaInsights)
def criar_insights(
    pedido: PedidoInsights, requisicao: Request
) -> RespostaInsights:
    """Gera o resumo do perfil para o mês pedido."""
    dados = requisicao.app.state.dados

    try:
        perfil = resolver_perfil(dados, pedido.perfil)
    except (PerfilDesconhecido, EscopoInvalido) as erro:
        raise HTTPException(status_code=404, detail=str(erro)) from erro

    mes_efetivo = pedido.mes or mes_padrao(configuracao.data_limite)
    try:
        paineis.validar_mes(dados, mes_efetivo)
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro

    resultado = gerar_insights(
        dados,
        perfil,
        mes=mes_efetivo,
        pergunta=pedido.pergunta,
        data_limite=configuracao.data_limite,
        data_referencia=configuracao.data_referencia,
    )
    return RespostaInsights(**resultado)
