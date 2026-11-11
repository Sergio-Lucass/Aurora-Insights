"""Contrato de resposta dos dashboards por perfil.

O contrato é estável e explícito: o frontend não recalcula indicador, apenas
formata o que recebe. Cada indicador carrega a fórmula de origem; cada
comparação carrega os dois períodos; cada alerta carrega a referência e, quando
fizer sentido, quanto falta para a meta.

Convenções:

- dinheiro em reais, com duas casas;
- proporções como fração (0,9638 = 96,38%);
- `None` significa "não existe para este recorte", nunca zero;
- `meta_info` lista o que não está disponível ou não é exibido no perfil.
"""

from __future__ import annotations

from pydantic import BaseModel


class PerfilResposta(BaseModel):
    """Quem pediu e qual é o escopo autorizado pelo servidor."""

    identificador: str
    usuario_id: str
    nome: str
    papel: str
    escopo: str
    # Tipo do escopo (`rede`, `regional`, `lojas`, `loja`, `vendedor`). Existe
    # porque o valor cru de `escopo` não é legível (`C0031`) e a interface precisa
    # rotular de quem são os números.
    escopo_tipo: str
    vendedor_id: str | None = None


class EscopoResposta(BaseModel):
    """Resumo do recorte: rede, regional, lista de lojas, loja ou vendedor."""

    tipo: str
    valor: str
    quantidade_lojas: int


class PeriodoResposta(BaseModel):
    """Mês consultado e se ele está completo na base."""

    mes: str
    inicio: str
    fim: str
    dias_com_dados: int
    dias_no_mes: int
    parcial: bool


class IndicadorResposta(BaseModel):
    """Indicador já calculado, com a fórmula que o originou.

    `unidade` pode ser `BRL`, `unidade`, `razao` ou `fracao`. Em `fracao`,
    0,3571 deve ser exibido como 35,71%.
    """

    chave: str
    rotulo: str
    valor: float | int | None
    unidade: str
    formula: str


class MetaResposta(BaseModel):
    """Meta do escopo e quanto dela foi atingido."""

    valor: float | None
    atingimento: float | None
    observacao: str


class ComparacaoResposta(BaseModel):
    """Comparação entre dois períodos (semana, domingo ou ano anterior)."""

    nome: str
    periodo_atual: str
    periodo_anterior: str
    valor_atual: float | None
    valor_anterior: float | None
    variacao: float | None
    observacao: str


class RankingResposta(BaseModel):
    """Item de ranking de loja ou de vendedor.

    Para vendedor, `dias_escalados` acompanha o item. Para loja, fica nulo.
    """

    posicao: int
    tipo: str  # "loja" ou "vendedor"
    referencia: str
    nome: str
    valor_vendido: float
    meta_valor: float | None
    atingimento: float | None
    dias_com_dados: int
    dias_escalados: int | None = None


class DestaqueResposta(BaseModel):
    """Destaque positivo ou ponto de atenção, em texto determinístico."""

    tipo: str  # "positivo" ou "atencao"
    titulo: str
    descricao: str
    referencia: str


class AlertaResposta(BaseModel):
    """Alerta de meta ou de leitura parcial do mês."""

    tipo: str
    mensagem: str
    referencia: str | None = None
    falta_para_meta: float | None = None


class DashboardResposta(BaseModel):
    """Payload completo de um perfil."""

    perfil: PerfilResposta
    escopo: EscopoResposta
    data_referencia: str
    data_limite: str
    periodo: PeriodoResposta
    indicadores: list[IndicadorResposta]
    meta: MetaResposta
    comissao_propria: float | None = None
    comparacoes: list[ComparacaoResposta]
    ranking: list[RankingResposta]
    destaques: list[DestaqueResposta]
    alertas: list[AlertaResposta]
    meta_info: list[str]


class ListaPerfisResposta(BaseModel):
    """Lista fechada de perfis disponíveis na demo."""

    perfis: list[PerfilResposta]
