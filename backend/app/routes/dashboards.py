"""Rotas de dashboard por perfil.

A URL carrega apenas o identificador do perfil. O escopo (rede, R1 ou L004) é
resolvido no servidor a partir de `usuarios.csv`; nenhum filtro de loja ou
regional vem do cliente.

Erros esperados:

- perfil fora do mapa -> 404;
- mês fora da base -> 400;
- formato de mês inválido -> 422 (validação do FastAPI).
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from app.config import configuracao
from app.schemas.dashboard import (
    DashboardResposta,
    ListaPerfisResposta,
    PerfilResposta,
)
from app.services import paineis
from app.services.metricas import mes_padrao
from app.services.perfis import (
    EscopoInvalido,
    Perfil,
    PerfilDesconhecido,
    listar_perfis,
    resolver_perfil,
)

router = APIRouter(prefix="/api", tags=["dashboards"])


def _como_resposta(perfil: Perfil) -> PerfilResposta:
    """Converte o perfil interno no contrato público."""
    return PerfilResposta(
        identificador=perfil.identificador,
        usuario_id=perfil.usuario_id,
        nome=perfil.nome,
        papel=perfil.papel,
        escopo=perfil.escopo,
        vendedor_id=perfil.vendedor_id,
    )


@router.get("/profiles", response_model=ListaPerfisResposta)
def listar(requisicao: Request) -> ListaPerfisResposta:
    """Lista os três perfis fixos da demo, com o escopo já resolvido."""
    dados = requisicao.app.state.dados
    return ListaPerfisResposta(
        perfis=[_como_resposta(perfil) for perfil in listar_perfis(dados)]
    )


@router.get("/dashboard/{perfil}", response_model=DashboardResposta)
def consultar_dashboard(
    perfil: str,
    requisicao: Request,
    mes: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
) -> DashboardResposta:
    """Devolve o painel do perfil para o mês pedido.

    Sem `mes`, usa o último mês completo (outubro). Isso evita que a demo abra
    em novembro, que tem apenas o dia 01/11 e é sempre parcial.
    """
    dados = requisicao.app.state.dados

    try:
        perfil_resolvido = resolver_perfil(dados, perfil)
    except (PerfilDesconhecido, EscopoInvalido) as erro:
        raise HTTPException(status_code=404, detail=str(erro)) from erro

    mes_efetivo = mes or mes_padrao(configuracao.data_limite)
    try:
        paineis.validar_mes(dados, mes_efetivo)
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro)) from erro

    payload = paineis.montar_painel(
        dados,
        perfil_resolvido,
        mes=mes_efetivo,
        data_limite=configuracao.data_limite,
        data_referencia=configuracao.data_referencia,
    )
    return DashboardResposta(**payload)
