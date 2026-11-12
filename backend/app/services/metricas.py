"""Indicadores da Aurora, calculados de forma determinística.

Todas as fórmulas vêm do dicionário de dados em
`dados/desafio-2-dashboards/LEIAME.md` e ficam concentradas neste módulo:
nenhum outro ponto do backend calcula indicador.

Convenções fixadas para toda a API:

- dinheiro com duas casas decimais; proporções como fração (0,357 = 35,7%) com
  quatro casas;
- divisão por zero não vira zero: vira `None`, porque o indicador não existe
  naquele recorte;
- mês é sempre texto `AAAA-MM`;
- mês sem dados completos é marcado como parcial, e o número de dias com dados
  acompanha cada linha, para ninguém confundir mês aberto com mês fechado;
- só entram nos resultados as lojas e vendedores que têm registro no recorte
  pedido (quem não trabalhou no período não aparece com zero).

Indicadores indefinidos, quando aparecem: `conversao` em dia sem atendimento,
`ticket_medio` em período sem venda, e `atingimento` em loja-vendedor sem meta
(o caso dos gerentes, que vendem mas não têm meta individual).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

from app.data.loader import DadosAurora

CASAS_DINHEIRO = 2
CASAS_PROPORCAO = 4

PERCENTUAL_COMISSAO = 0.03
PREMIO_META = 300.0

# A base do ano anterior cobre exatamente a mesma janela, 364 dias antes
# (mesmo dia da semana).
DIAS_DO_ANO_ANTERIOR = 364


@dataclass(frozen=True)
class Indicadores:
    """Totais e indicadores derivados de um recorte."""

    valor_vendido: float
    vendas: int
    pecas: int
    atendimentos: int
    ticket_medio: float | None
    pa: float | None
    pecas_por_atendimento: float | None
    preco_medio: float | None
    conversao: float | None


def calcular_indicadores(
    valor_vendido: float, vendas: int, pecas: int, atendimentos: int
) -> Indicadores:
    """Aplica as fórmulas do dicionário sobre totais já somados."""
    return Indicadores(
        valor_vendido=round(float(valor_vendido), CASAS_DINHEIRO),
        vendas=int(vendas),
        pecas=int(pecas),
        atendimentos=int(atendimentos),
        ticket_medio=_dividir(valor_vendido, vendas),
        pa=_dividir(pecas, vendas),
        pecas_por_atendimento=_dividir(pecas, atendimentos),
        preco_medio=_dividir(valor_vendido, pecas),
        conversao=_dividir(vendas, atendimentos),
    )


def atingimento(valor_vendido: float, meta: float | None) -> float | None:
    """Quanto do meta foi alcançado, de 0 a 1 (ou `None` sem meta)."""
    if not meta:
        return None
    return _dividir(valor_vendido, meta)


def comissao(valor_vendido: float, meta: float | None) -> float:
    """3% do valor vendido, mais o prêmio quando a meta é alcançada.

    Quem não tem meta individual (os gerentes) recebe somente os 3%, porque o
    prêmio do dicionário é condicionado a bater a meta do mês.
    """
    premio = PREMIO_META if meta and valor_vendido >= meta else 0.0
    return round(valor_vendido * PERCENTUAL_COMISSAO + premio, CASAS_DINHEIRO)


def totais(
    dados: DadosAurora,
    mes: str,
    data_limite: date,
    *,
    lojas: Sequence[str] | None = None,
    vendedor: str | None = None,
) -> Indicadores:
    """Totais e indicadores do mês, restritos a lojas ou a uma pessoa.

    `vendedor` existe para a visão do próprio vendedor: ali o recorte é a pessoa,
    porque somar a loja entregaria o resultado dos colegas.
    """
    recorte = _recorte(dados, mes, data_limite, lojas, vendedor)
    return calcular_indicadores(
        recorte["valor_vendido"].sum(),
        recorte["vendas"].sum(),
        recorte["pecas"].sum(),
        recorte["atendimentos"].sum(),
    )


def resumo_do_periodo(
    dados: DadosAurora,
    mes: str,
    data_limite: date,
    *,
    lojas: Sequence[str] | None = None,
    vendedor: str | None = None,
) -> dict[str, object]:
    """Metadados do recorte: período, dias com dados e se o mês está parcial.

    `dias_com_dados` é o número de datas distintas com venda no escopo. Em
    outubro o valor é 31; em novembro, 1. O campo `parcial` é o que impede o
    frontend de ler um mês aberto como se estivesse fechado.
    """
    inicio, fim, parcial = _limites_do_mes(mes, data_limite)
    recorte = _recorte(dados, mes, data_limite, lojas, vendedor)
    return {
        "mes": mes,
        "inicio": inicio.date().isoformat(),
        "fim": fim.date().isoformat(),
        "dias_com_dados": int(recorte["data"].nunique()),
        "dias_no_mes": int(pd.Period(mes, freq="M").days_in_month),
        "parcial": parcial,
    }


def cobertura_por_loja(
    dados: DadosAurora,
    mes: str,
    data_limite: date,
    *,
    lojas: Sequence[str] | None = None,
) -> dict[str, int]:
    """Dias distintos com venda, por loja, no mês até o corte.

    Só entram lojas com pelo menos uma linha no período. Uma loja com menos
    dias que as equivalentes do mesmo regime tem data faltando — ausência de
    linha, nunca venda zero. Nenhum indicador é recalculado a partir daqui: a
    contagem serve para o `meta_info` declarar a lacuna.
    """
    recorte = _recorte(dados, mes, data_limite, lojas=lojas)
    return {
        str(loja): int(dias)
        for loja, dias in recorte.groupby("loja_id")["data"].nunique().items()
    }


def meta_do_escopo(
    dados: DadosAurora,
    mes: str,
    *,
    lojas: Sequence[str] | None = None,
    vendedor: str | None = None,
) -> float | None:
    """Meta do recorte no mês: a soma das lojas ou a meta individual da pessoa.

    A soma é feita por loja, nunca por linha de venda: repetir a meta em cada
    dia-vendedor multiplicaria o valor pelo número de registros da loja.

    Para o vendedor a meta vem de `metas_vendedor.csv` — é a meta dele, não a da
    loja. Sem linha no mês, devolve `None`: meta ausente não é meta zero.
    """
    if vendedor is not None:
        metas_pessoa = dados.metas_vendedor[
            (dados.metas_vendedor["mes"] == mes)
            & (dados.metas_vendedor["vendedor_id"] == vendedor)
        ]
        if metas_pessoa.empty:
            return None
        return _arredondar(float(metas_pessoa["meta_valor"].iloc[0]))

    metas = dados.metas_loja[dados.metas_loja["mes"] == mes]
    if lojas is not None:
        metas = metas[metas["loja_id"].isin(list(lojas))]
    return _arredondar(float(metas["meta_valor"].sum()))


def por_loja(dados: DadosAurora, mes: str, data_limite: date) -> list[dict[str, object]]:
    """Uma linha por loja com dados no mês, com meta, atingimento e dias cobertos."""
    _, _, parcial = _limites_do_mes(mes, data_limite)
    recorte = _recorte(dados, mes, data_limite)
    metas = _metas_por_loja(dados, mes)

    agrupado = recorte.groupby("loja_id", as_index=False).agg(
        valor_vendido=("valor_vendido", "sum"),
        vendas=("vendas", "sum"),
        pecas=("pecas", "sum"),
        atendimentos=("atendimentos", "sum"),
        dias_com_dados=("data", "nunique"),
    )
    cadastro = dados.lojas[["loja_id", "nome", "regional_id", "tipo"]]
    detalhado = agrupado.merge(cadastro, on="loja_id", how="left")

    linhas: list[dict[str, object]] = []
    for registro in detalhado.itertuples(index=False):
        meta = metas.get(registro.loja_id)
        indicadores = calcular_indicadores(
            registro.valor_vendido,
            registro.vendas,
            registro.pecas,
            registro.atendimentos,
        )
        linhas.append(
            {
                "loja_id": registro.loja_id,
                "nome": registro.nome,
                "regional_id": registro.regional_id,
                "tipo": registro.tipo,
                **_como_dicionario(indicadores),
                "meta_valor": _arredondar(meta) if meta is not None else None,
                "atingimento": atingimento(indicadores.valor_vendido, meta),
                "dias_com_dados": int(registro.dias_com_dados),
                "parcial": parcial,
            }
        )
    return linhas


def por_regional(
    dados: DadosAurora, mes: str, data_limite: date
) -> list[dict[str, object]]:
    """Uma linha por regional, com meta somada e atingimento."""
    _, _, parcial = _limites_do_mes(mes, data_limite)
    recorte = _recorte(dados, mes, data_limite).merge(
        dados.lojas[["loja_id", "regional_id", "regional"]], on="loja_id", how="left"
    )

    # A meta é somada por loja, não por linha de venda: repetir a meta em cada
    # dia-vendedor multiplicaria o valor pelo número de registros da loja.
    metas_por_regional = (
        dados.metas_loja[dados.metas_loja["mes"] == mes][["loja_id", "meta_valor"]]
        .merge(dados.lojas[["loja_id", "regional_id"]], on="loja_id")
        .groupby("regional_id")
        .agg(meta_valor=("meta_valor", "sum"), lojas_com_meta=("loja_id", "nunique"))
    )
    meta_da_regional = metas_por_regional["meta_valor"].to_dict()
    lojas_com_meta = metas_por_regional["lojas_com_meta"].to_dict()

    agrupado = recorte.groupby(["regional_id", "regional"], as_index=False).agg(
        valor_vendido=("valor_vendido", "sum"),
        vendas=("vendas", "sum"),
        pecas=("pecas", "sum"),
        atendimentos=("atendimentos", "sum"),
        dias_com_dados=("data", "nunique"),
        lojas_com_dados=("loja_id", "nunique"),
    )

    linhas: list[dict[str, object]] = []
    for registro in agrupado.itertuples(index=False):
        indicadores = calcular_indicadores(
            registro.valor_vendido,
            registro.vendas,
            registro.pecas,
            registro.atendimentos,
        )
        meta_valor = meta_da_regional.get(registro.regional_id)
        linhas.append(
            {
                "regional_id": registro.regional_id,
                "regional": registro.regional,
                "lojas_com_dados": int(registro.lojas_com_dados),
                "lojas_com_meta": int(lojas_com_meta.get(registro.regional_id, 0)),
                **_como_dicionario(indicadores),
                "meta_valor": _arredondar(meta_valor) if meta_valor is not None else None,
                "atingimento": atingimento(indicadores.valor_vendido, meta_valor),
                "dias_com_dados": int(registro.dias_com_dados),
                "parcial": parcial,
            }
        )
    return linhas


def por_vendedor(
    dados: DadosAurora, loja_id: str, mes: str, data_limite: date
) -> list[dict[str, object]]:
    """Uma linha por vendedor da loja com dados no mês, com meta e comissão."""
    _, _, parcial = _limites_do_mes(mes, data_limite)
    recorte = _recorte(dados, mes, data_limite, [loja_id])

    agrupado = recorte.groupby("vendedor_id", as_index=False).agg(
        valor_vendido=("valor_vendido", "sum"),
        vendas=("vendas", "sum"),
        pecas=("pecas", "sum"),
        atendimentos=("atendimentos", "sum"),
        dias_com_dados=("data", "nunique"),
    )
    pessoas = dados.vendedores[["vendedor_id", "nome", "cargo", "data_admissao"]]
    detalhado = agrupado.merge(pessoas, on="vendedor_id", how="left")

    metas = dados.metas_vendedor[(dados.metas_vendedor["mes"] == mes) & (
        dados.metas_vendedor["loja_id"] == loja_id
    )]
    metas_por_pessoa = dict(zip(metas["vendedor_id"], metas["meta_valor"]))
    dias_escalados = dict(zip(metas["vendedor_id"], metas["dias_escalados"]))

    linhas: list[dict[str, object]] = []
    for registro in detalhado.itertuples(index=False):
        meta = metas_por_pessoa.get(registro.vendedor_id)
        indicadores = calcular_indicadores(
            registro.valor_vendido,
            registro.vendas,
            registro.pecas,
            registro.atendimentos,
        )
        linhas.append(
            {
                "vendedor_id": registro.vendedor_id,
                "nome": registro.nome,
                "cargo": registro.cargo,
                "admissao": registro.data_admissao.date().isoformat(),
                **_como_dicionario(indicadores),
                "meta_valor": _arredondar(meta) if meta is not None else None,
                "atingimento": atingimento(indicadores.valor_vendido, meta),
                "comissao": comissao(indicadores.valor_vendido, meta),
                "dias_escalados": dias_escalados.get(registro.vendedor_id),
                "dias_com_dados": int(registro.dias_com_dados),
                "parcial": parcial,
            }
        )
    return linhas


def serie_diaria(
    dados: DadosAurora,
    *,
    lojas: Sequence[str] | None = None,
    vendedor: str | None = None,
    inicio: date,
    fim: date,
) -> list[dict[str, object]]:
    """Série por dia (apenas dias com registro) para as lojas ou a pessoa pedida."""
    recorte = dados.vendas_diarias_vendedor
    recorte = recorte[
        (recorte["data"] >= pd.Timestamp(inicio)) & (recorte["data"] <= pd.Timestamp(fim))
    ]
    if lojas is not None:
        recorte = recorte[recorte["loja_id"].isin(list(lojas))]
    if vendedor is not None:
        recorte = recorte[recorte["vendedor_id"] == vendedor]

    agrupado = recorte.groupby("data", as_index=False).agg(
        valor_vendido=("valor_vendido", "sum"),
        vendas=("vendas", "sum"),
        pecas=("pecas", "sum"),
        atendimentos=("atendimentos", "sum"),
    )

    linhas: list[dict[str, object]] = []
    for registro in agrupado.itertuples(index=False):
        indicadores = calcular_indicadores(
            registro.valor_vendido,
            registro.vendas,
            registro.pecas,
            registro.atendimentos,
        )
        linhas.append({"data": registro.data.date().isoformat(), **_como_dicionario(indicadores)})
    return linhas


def comparar_ano_anterior(
    dados: DadosAurora, mes: str, data_limite: date
) -> list[dict[str, object]]:
    """Valor por loja no mês contra a mesma janela de 364 dias antes.

    Devolve `valor_anterior` e `variacao` como `None` quando a loja não existia
    na base anterior — o caso das oito lojas inauguradas em 2026.
    """
    inicio, fim, parcial = _limites_do_mes(mes, data_limite)
    atual = _recorte(dados, mes, data_limite)

    anterior_inicio = inicio - timedelta(days=DIAS_DO_ANO_ANTERIOR)
    anterior_fim = fim - timedelta(days=DIAS_DO_ANO_ANTERIOR)
    anterior = dados.vendas_loja_ano_anterior
    anterior = anterior[
        (anterior["data"] >= pd.Timestamp(anterior_inicio))
        & (anterior["data"] <= pd.Timestamp(anterior_fim))
    ]

    atual_por_loja = atual.groupby("loja_id", as_index=False).agg(
        valor_atual=("valor_vendido", "sum"),
        vendas_atual=("vendas", "sum"),
        pecas_atual=("pecas", "sum"),
    )
    anterior_por_loja = anterior.groupby("loja_id", as_index=False).agg(
        valor_anterior=("valor_vendido", "sum"),
        vendas_anterior=("vendas", "sum"),
        pecas_anterior=("pecas", "sum"),
    )
    comparado = atual_por_loja.merge(anterior_por_loja, on="loja_id", how="left")

    linhas: list[dict[str, object]] = []
    for registro in comparado.itertuples(index=False):
        valor_atual = round(float(registro.valor_atual), CASAS_DINHEIRO)
        valor_anterior = (
            None if pd.isna(registro.valor_anterior) else round(float(registro.valor_anterior), 2)
        )
        variacao = None
        if valor_anterior:
            variacao = round(valor_atual / valor_anterior - 1, CASAS_PROPORCAO)
        linhas.append(
            {
                "loja_id": registro.loja_id,
                "mes": mes,
                "valor_atual": valor_atual,
                "valor_anterior": valor_anterior,
                "variacao": variacao,
                # Volume e preço médio também são comparados: o dicionário diz
                # que a base anterior não tem atendimentos, mas tem vendas e
                # peças. Auditoria de volume é o que evita ler só o valor.
                "vendas_atual": int(registro.vendas_atual),
                "pecas_atual": int(registro.pecas_atual),
                "vendas_anterior": (
                    None
                    if pd.isna(registro.vendas_anterior)
                    else int(registro.vendas_anterior)
                ),
                "pecas_anterior": (
                    None
                    if pd.isna(registro.pecas_anterior)
                    else int(registro.pecas_anterior)
                ),
                "ticket_medio_atual": _dividir(valor_atual, registro.vendas_atual),
                "ticket_medio_anterior": (
                    None
                    if pd.isna(registro.valor_anterior)
                    else _dividir(registro.valor_anterior, registro.vendas_anterior)
                ),
                "preco_medio_atual": _dividir(valor_atual, registro.pecas_atual),
                "preco_medio_anterior": (
                    None
                    if pd.isna(registro.valor_anterior)
                    else _dividir(registro.valor_anterior, registro.pecas_anterior)
                ),
                "parcial": parcial,
            }
        )
    return linhas


def mes_padrao(data_limite: date) -> str:
    """Último mês completo antes (ou igual a) da data limite.

    A demo é a manhã de 02/11/2026, com dados até 01/11. O último mês fechado é
    outubro; novembro tem só um dia e é sempre apresentado como parcial.
    """
    primeiro_dia = data_limite.replace(day=1)
    ultimo_dia = (primeiro_dia + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    if data_limite == ultimo_dia:
        return data_limite.strftime("%Y-%m")
    return (primeiro_dia - timedelta(days=1)).strftime("%Y-%m")


def _limites_do_mes(mes: str, data_limite: date) -> tuple[pd.Timestamp, pd.Timestamp, bool]:
    """Primeiro e último dia do recorte, e se o mês está incompleto na base."""
    periodo = pd.Period(mes, freq="M")
    inicio = periodo.start_time.normalize()
    fim_do_mes = periodo.end_time.normalize()
    fim = min(fim_do_mes, pd.Timestamp(data_limite))
    return inicio, fim, fim < fim_do_mes


def _recorte(
    dados: DadosAurora,
    mes: str,
    data_limite: date,
    lojas: Sequence[str] | None = None,
    vendedor: str | None = None,
) -> pd.DataFrame:
    inicio, fim, _ = _limites_do_mes(mes, data_limite)
    vendas = dados.vendas_diarias_vendedor
    recorte = vendas[(vendas["data"] >= inicio) & (vendas["data"] <= fim)]
    if lojas is not None:
        recorte = recorte[recorte["loja_id"].isin(list(lojas))]
    if vendedor is not None:
        recorte = recorte[recorte["vendedor_id"] == vendedor]
    return recorte


def _metas_por_loja(dados: DadosAurora, mes: str) -> dict[str, float]:
    metas = dados.metas_loja[dados.metas_loja["mes"] == mes]
    return dict(zip(metas["loja_id"], metas["meta_valor"]))


def _como_dicionario(indicadores: Indicadores) -> dict[str, object]:
    return {
        "valor_vendido": indicadores.valor_vendido,
        "vendas": indicadores.vendas,
        "pecas": indicadores.pecas,
        "atendimentos": indicadores.atendimentos,
        "ticket_medio": indicadores.ticket_medio,
        "pa": indicadores.pa,
        "pecas_por_atendimento": indicadores.pecas_por_atendimento,
        "preco_medio": indicadores.preco_medio,
        "conversao": indicadores.conversao,
    }


def _dividir(numerador: float, denominador: float | None) -> float | None:
    if denominador is None or denominador == 0:
        return None
    return round(float(numerador) / float(denominador), CASAS_PROPORCAO)


def _arredondar(valor: float) -> float:
    return round(float(valor), CASAS_DINHEIRO)
