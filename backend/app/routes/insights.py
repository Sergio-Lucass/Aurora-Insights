"""Rota de insights com IA.

O corpo do POST traz apenas o perfil e a pergunta. O servidor resolve o escopo,
valida o mês e monta o contexto; o cliente não envia loja, regional nem filtro
(``PedidoInsights`` usa ``extra="forbid"``, então qualquer campo extra é 422).

A rota devolve 200 mesmo quando a IA está indisponível: nesse caso o payload tem
``origem="fallback"`` e um ``aviso`` explicando o motivo. A demo nunca quebra por
causa da API externa.

Assim como a rota de dashboards, esta não captura exceção: perfil desconhecido
vira 404 e mês fora da base vira 400 pelo handler global, com o mesmo formato de
erro em toda a API.
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.config import configuracao
from app.schemas.erros import RespostaErro
from app.schemas.insights import PedidoInsights, RespostaInsights
from app.services import paineis
from app.services.insights import gerar_insights
from app.services.metricas import mes_padrao
from app.services.perfis import resolver_perfil

router = APIRouter(prefix="/api", tags=["insights"])

RESPOSTAS_DE_ERRO = {
    400: {"model": RespostaErro, "description": "mês fora da base"},
    404: {"model": RespostaErro, "description": "perfil desconhecido"},
    422: {"model": RespostaErro, "description": "corpo do pedido inválido"},
}


@router.post("/insights", response_model=RespostaInsights, responses=RESPOSTAS_DE_ERRO)
def criar_insights(
    pedido: PedidoInsights, requisicao: Request
) -> RespostaInsights:
    """Gera o resumo do perfil para o mês pedido."""
    dados = requisicao.app.state.dados

    perfil = resolver_perfil(dados, pedido.perfil)

    mes_efetivo = pedido.mes or mes_padrao(configuracao.data_limite)
    paineis.validar_mes(dados, mes_efetivo)

    resultado = gerar_insights(
        dados,
        perfil,
        mes=mes_efetivo,
        pergunta=pedido.pergunta,
        data_limite=configuracao.data_limite,
        data_referencia=configuracao.data_referencia,
    )
    return RespostaInsights(**resultado)
