"""Resumo determinístico para quando a IA não está disponível.

O fallback usa exatamente o mesmo payload do dashboard. Ele não inventa causa,
não projeta e não calcula indicador novo: apenas transforma números já
calculados em frases curtas. É a garantia de que a demo nunca fica sem conteúdo.
"""

from __future__ import annotations

from typing import Any

from app.services.formatacao import (
    formatar_moeda,
    formatar_percentual,
    formatar_variacao,
)


def gerar_resumo(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    """Gera resumo, destaques, atenção e recomendações a partir do painel."""
    meta = painel["meta"]
    periodo = painel["periodo"]
    semana = _comparacao(painel, "semana")

    resumo = _resumo(painel, meta, periodo, semana)
    positivos = _destaques_positivos(painel, meta, periodo, semana)
    atencao = _pontos_de_atencao(painel, periodo, semana)
    recomendacoes = _recomendacoes(painel, periodo, semana)

    return {
        "resumo": resumo,
        "destaques_positivos": positivos[:5],
        "pontos_de_atencao": atencao[:5],
        "recomendacoes": recomendacoes[:5],
    }


def _resumo(
    painel: dict[str, Any],
    meta: dict[str, Any],
    periodo: dict[str, Any],
    semana: dict[str, Any] | None,
) -> str:
    valor = _indicador(painel, "valor_vendido")["valor"]

    if periodo["parcial"]:
        return (
            f"Em {periodo['mes']}, há {periodo['dias_com_dados']} de "
            f"{periodo['dias_no_mes']} dias com dados. "
            f"O valor vendido foi {formatar_moeda(valor)}. "
            "A leitura é parcial e não deve ser comparada com a meta cheia."
        )

    movimento = "não tem base de comparação"
    if semana and semana["variacao"] is not None:
        if semana["variacao"] > 0:
            movimento = f"subiu {formatar_percentual(semana['variacao'])}"
        elif semana["variacao"] < 0:
            movimento = f"caiu {formatar_percentual(abs(semana['variacao']))}"
        else:
            movimento = "ficou estável"

    return (
        f"Em {periodo['mes']}, {_descricao_escopo(painel)} vendeu "
        f"{formatar_moeda(valor)}, {formatar_percentual(meta['atingimento'])} "
        f"da meta. Na semana de {semana['periodo_atual'] if semana else 'referência'}, "
        f"o valor {movimento} contra a semana anterior."
    )


def _destaques_positivos(
    painel: dict[str, Any],
    meta: dict[str, Any],
    periodo: dict[str, Any],
    semana: dict[str, Any] | None,
) -> list[str]:
    # Em mês parcial, qualquer "destaque" de atingimento seria enganoso.
    if periodo["parcial"]:
        return []

    positivos: list[str] = []

    if meta["atingimento"] is not None and meta["atingimento"] >= 1:
        positivos.append(
            f"Atingimento de {formatar_percentual(meta['atingimento'])} da meta."
        )

    if semana and semana["variacao"] is not None and semana["variacao"] > 0:
        positivos.append(
            f"A semana subiu {formatar_variacao(semana['variacao'])} "
            "contra a anterior."
        )

    ranking = painel.get("ranking") or []
    if ranking:
        melhor = ranking[0]
        positivos.append(
            f"Melhor {melhor['tipo']}: {melhor['nome']} com "
            f"{formatar_percentual(melhor['atingimento'])} da meta."
        )

    comissao = painel.get("comissao_propria")
    if comissao is not None:
        positivos.append(
            f"Comissão estimada do seu perfil: {formatar_moeda(comissao)}."
        )

    if not positivos:
        positivos.append("Não há destaque positivo no recorte.")
    return positivos


def _pontos_de_atencao(
    painel: dict[str, Any],
    periodo: dict[str, Any],
    semana: dict[str, Any] | None,
) -> list[str]:
    atencao: list[str] = []

    if periodo["parcial"]:
        atencao.append(
            f"Mês parcial: {periodo['dias_com_dados']} de "
            f"{periodo['dias_no_mes']} dias com dados."
        )
    else:
        # Em mês fechado, os alertas já vêm ordenados pelo pior atingimento.
        for alerta in (painel.get("alertas") or [])[:3]:
            if alerta["tipo"] == "abaixo_da_meta":
                atencao.append(alerta["mensagem"])

    if semana and semana["variacao"] is not None and semana["variacao"] < 0:
        atencao.append(
            f"A semana caiu {formatar_percentual(abs(semana['variacao']))} "
            "contra a anterior."
        )

    if not atencao:
        atencao.append(
            "Nenhum ponto de atenção abaixo do limite de 90% da meta."
        )
    return atencao


def _recomendacoes(
    painel: dict[str, Any],
    periodo: dict[str, Any],
    semana: dict[str, Any] | None,
) -> list[str]:
    recomendacoes: list[str] = []

    if periodo["parcial"]:
        recomendacoes.append(
            "Aguardar o fechamento do mês antes de comparar com a meta cheia."
        )
    elif any(
        alerta["tipo"] == "abaixo_da_meta"
        for alerta in (painel.get("alertas") or [])
    ):
        recomendacoes.append(
            "Priorizar o acompanhamento das lojas ou vendedores com menor atingimento."
        )

    if semana and semana["variacao"] is not None and semana["variacao"] < 0:
        recomendacoes.append(
            "Revisar com o time o que explica a queda da semana."
        )

    if not recomendacoes:
        recomendacoes.append(
            "Manter o acompanhamento semanal e reconhecer o resultado com o time."
        )
    return recomendacoes


def _indicador(painel: dict[str, Any], chave: str) -> dict[str, Any]:
    return next(item for item in painel["indicadores"] if item["chave"] == chave)


def _comparacao(painel: dict[str, Any], nome: str) -> dict[str, Any] | None:
    return next(
        (item for item in painel["comparacoes"] if item["nome"] == nome),
        None,
    )


def _descricao_escopo(painel: dict[str, Any]) -> str:
    tipo = painel["escopo"]["tipo"]
    valor = painel["escopo"]["valor"]
    if tipo == "rede":
        return "a rede"
    if tipo == "regional":
        return f"a regional {valor}"
    if tipo == "loja":
        return f"a loja {valor}"
    return "as lojas do escopo"
