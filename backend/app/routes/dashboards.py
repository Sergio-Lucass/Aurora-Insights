"""Rotas de dashboard por perfil.

A URL carrega apenas o identificador do perfil. O escopo (rede, R1 ou L004) é
resolvido no servidor a partir de ``usuarios.csv``; nenhum filtro de loja ou
regional vem do cliente.

Tratamento de erro
------------------
Esta rota **não** traduz exceção em ``HTTPException``. Ela chama o serviço e
deixa o erro subir:

- ``PerfilDesconhecido`` -> 404;
- ``EscopoInvalido`` -> 404;
- ``MesForaDaBase`` -> 400;
- formato de mês inválido -> 422 (``Query(pattern=...)`` do FastAPI).

Quem faz a tradução é o handler global registrado em ``app/handlers.py``, que lê
``status_http`` e ``codigo`` da própria exceção. Antes, esse mapeamento era
repetido nesta rota e na de insights: duas cópias da mesma política.
"""

from __future__ import annotations

from fastapi import APIRouter, Query, Request

from app.config import configuracao
from app.schemas.dashboard import (
    DashboardResposta,
    ListaPerfisResposta,
    PerfilResposta,
)
from app.schemas.erros import RespostaErro
from app.services import paineis
from app.services.metricas import mes_padrao
from app.services.perfis import listar_perfis, resolver_perfil

router = APIRouter(prefix="/api", tags=["dashboards"])

# Documentação OpenAPI dos erros possíveis. Não altera o comportamento; serve
# para o frontend (T6) saber o que tratar sem ler o código do backend.
RESPOSTAS_DE_ERRO = {
    400: {"model": RespostaErro, "description": "mês fora da base"},
    404: {"model": RespostaErro, "description": "perfil desconhecido"},
    422: {"model": RespostaErro, "description": "parâmetro inválido"},
}


@router.get("/profiles", response_model=ListaPerfisResposta)
def listar(requisicao: Request) -> ListaPerfisResposta:
    """Lista os quatro perfis fixos da demo, com o escopo já resolvido."""
    dados = requisicao.app.state.dados
    return ListaPerfisResposta(
        # `como_dicionario()` é a definição única dos campos públicos do perfil.
        perfis=[
            PerfilResposta(**perfil.como_dicionario())
            for perfil in listar_perfis(dados)
        ]
    )


@router.get(
    "/dashboard/{perfil}",
    response_model=DashboardResposta,
    responses=RESPOSTAS_DE_ERRO,
)
def consultar_dashboard(
    perfil: str,
    requisicao: Request,
    mes: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
) -> DashboardResposta:
    """Devolve o painel do perfil para o mês pedido.

    Sem ``mes``, usa o último mês completo (outubro). Isso evita que a demo abra
    em novembro, que tem apenas o dia 01/11 e é sempre parcial.
    """
    dados = requisicao.app.state.dados

    # Sem try/except: a resolução do perfil levanta erro de domínio e o handler
    # global devolve 404 com o código estável.
    perfil_resolvido = resolver_perfil(dados, perfil)

    mes_efetivo = mes or mes_padrao(configuracao.data_limite)
    paineis.validar_mes(dados, mes_efetivo)

    payload = paineis.montar_painel(
        dados,
        perfil_resolvido,
        mes=mes_efetivo,
        data_limite=configuracao.data_limite,
        data_referencia=configuracao.data_referencia,
    )
    return DashboardResposta(**payload)
