"""Resposta determinística para quando a IA não está disponível.

O fallback usa exatamente o mesmo payload do dashboard. Ele não inventa causa,
não projeta e não calcula indicador novo: apenas transforma números já
calculados em frases curtas. É a garantia de que a demo nunca fica sem conteúdo.

Três entradas, um contrato só:

- ``gerar_resumo(painel)`` — o resumo de segunda-feira, sem pergunta;
- ``responder(painel, pergunta)`` — escolhe o recorte da resposta pela pergunta
  (meta, comissão, semana, domingo, ano anterior, indicador, pior/melhor);
- ``_sem_dado()`` — declara que a pergunta não tem resposta no contexto, em vez
  de devolver um resumo que não responde ao que foi perguntado.

A pergunta muda **o que é citado**, nunca o valor citado: todo número sai do
painel calculado pelo backend.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Callable, Sequence
from datetime import date, timedelta
from typing import Any, Final

from app.services.formatacao import (
    formatar_moeda,
    formatar_percentual,
    formatar_por_unidade,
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
    if tipo == "vendedor":
        # Visão individual: "as lojas do escopo" atribuiria à pessoa a venda da
        # loja, que é exatamente o que o recorte por vendedor evita.
        return str(painel["perfil"]["nome"])
    return "as lojas do escopo"


def responder(
    painel: dict[str, Any], pergunta: str | None
) -> dict[str, list[str] | str]:
    """Responde à pergunta usando só o painel já calculado.

    Antes, a pergunta era ignorada e toda resposta livre devolvia o resumo de
    segunda-feira. Isso deixava a demo sem resposta quando a IA estava fora:
    "quem está mal?" recebia o fechamento de outubro.

    A pergunta escolhe **o recorte da resposta**, nunca o número. Pergunta vazia,
    pedido de resumo ou texto não reconhecido caem em caminhos explícitos: o
    resumo de segunda ou uma resposta que declara o que não existe no contexto.
    """
    texto = _normalizar(pergunta or "")
    if not texto:
        return gerar_resumo(painel)

    for palavras, montar in _INTENCOES:
        if any(palavra in texto for palavra in palavras):
            return montar(painel)

    if any(palavra in texto for palavra in _PEDIDOS_DE_RESUMO):
        return gerar_resumo(painel)

    return _sem_dado()


def _normalizar(texto: str) -> str:
    """Minúsculas e sem acento: "Comissão" e "comissao" são a mesma chave."""
    sem_acento = unicodedata.normalize("NFKD", texto.lower())
    return "".join(
        caracter for caracter in sem_acento if not unicodedata.combining(caracter)
    ).strip()


def _resposta(
    resumo: str,
    *,
    positivos: Sequence[str] = (),
    atencao: Sequence[str] = (),
    recomendacoes: Sequence[str] = (),
) -> dict[str, list[str] | str]:
    """Monta a mesma estrutura de quatro campos que a IA devolve.

    As listas ficam vazias na maioria das respostas diretas de propósito: a
    pergunta já foi respondida no `resumo`, e repetir o mesmo número em três
    seções é ruído na tela do celular.
    """
    return {
        "resumo": resumo,
        "destaques_positivos": list(positivos),
        "pontos_de_atencao": list(atencao),
        "recomendacoes": list(recomendacoes),
    }


def _sem_dado() -> dict[str, list[str] | str]:
    """Resposta honesta para pergunta fora do contexto — sem inventar causa."""
    return _resposta(
        "Não há dado no contexto para essa pergunta. Posso responder sobre meta e "
        "quanto falta, comissão própria, semana, domingo, comparação com o ano "
        "anterior, ticket médio, P.A., conversão, preço médio e volumes."
    )


def _resposta_de_meta(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    """Quanto falta para a meta, com o cuidado do mês parcial."""
    meta = painel["meta"]
    periodo = painel["periodo"]
    valor = _valor(painel, "valor_vendido")
    meta_valor = meta["valor"]
    atingimento = meta["atingimento"]

    if meta_valor is None or atingimento is None or valor is None:
        return _resposta(
            f"Não há meta em {_mes(painel)} neste recorte; sem meta não existe "
            "atingimento nem quanto falta."
        )

    # A meta é mensal. Em mês parcial, "quanto falta" contra a meta cheia é uma
    # leitura enganosa: o próprio painel marca `parcial` para impedir isso.
    if periodo["parcial"]:
        return _resposta(
            f"A base tem {periodo['dias_com_dados']} de {periodo['dias_no_mes']} "
            f"dias de {_mes(painel)} e a meta é do mês cheio "
            f"({formatar_moeda(meta_valor)}). Até aqui foram "
            f"{formatar_moeda(valor)}, {formatar_percentual(atingimento)} da meta; "
            "não leia como fechamento do mês."
        )

    if atingimento >= 1:
        excedente = max(float(valor) - float(meta_valor), 0.0)
        return _resposta(
            f"A meta de {formatar_moeda(meta_valor)} foi batida em "
            f"{_mes(painel)}: {formatar_percentual(atingimento)} de atingimento, "
            f"com {formatar_moeda(excedente)} acima dela.",
            positivos=[f"Meta de {_mes(painel)} batida."],
            recomendacoes=["Manter o ritmo até o fim do mês."],
        )

    falta = max(float(meta_valor) - float(valor), 0.0)
    return _resposta(
        f"Faltam {formatar_moeda(falta)} para a meta de "
        f"{formatar_moeda(meta_valor)}; o recorte está em "
        f"{formatar_percentual(atingimento)}.",
        recomendacoes=["Priorizar o que falta para fechar a meta do mês."],
    )


def _resposta_de_comissao(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    """Comissão do próprio perfil — nunca de terceiros."""
    comissao = painel.get("comissao_propria")
    if comissao is None:
        return _resposta(
            "Não há comissão neste recorte: este perfil não é de quem vende. "
            "A comissão de outras pessoas não é exibida."
        )

    resumo = f"Sua comissão em {_mes(painel)} é {formatar_moeda(comissao)}."
    if painel["meta"]["atingimento"] is not None:
        resumo += (
            " Ela usa o percentual de comissão sobre o valor vendido, e o prêmio "
            "só entra quando a meta do mês é batida; o atingimento está em "
            f"{formatar_percentual(painel['meta']['atingimento'])}."
        )
    return _resposta(resumo)


def _resposta_de_semana(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    """Últimos sete dias contra os sete anteriores."""
    semana = _comparacao(painel, "semana")
    if semana is None or semana["variacao"] is None:
        return _resposta("Não há base para comparar a semana neste recorte.")

    return _resposta(
        f"Na semana de {semana['periodo_atual']}, o valor vendido foi "
        f"{formatar_moeda(semana['valor_atual'])}, contra "
        f"{formatar_moeda(semana['valor_anterior'])} na semana anterior "
        f"({formatar_variacao(semana['variacao'])}). {semana['observacao']}"
    )


def _resposta_de_domingo(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    """Domingo mais recente contra o domingo anterior."""
    domingo = _comparacao(painel, "domingo")
    if domingo is None:
        return _resposta("Não há comparação de domingo neste recorte.")

    return _resposta(
        f"No domingo {domingo['periodo_atual']}, o valor vendido foi "
        f"{formatar_moeda(domingo['valor_atual'])}, contra "
        f"{formatar_moeda(domingo['valor_anterior'])} em "
        f"{domingo['periodo_anterior']} "
        f"({formatar_variacao(domingo['variacao'])}). {domingo['observacao']}"
    )


def _resposta_de_ontem(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    """"Como foi ontem?": o dia anterior à data de referência da demo.

    A base termina no dia anterior à referência, então "ontem" é justamente o
    último dia com venda — o mesmo que a comparação de domingo carrega. Se a
    referência deixar de ser uma segunda-feira, a resposta passa a declarar que
    o dia não está no payload, em vez de reaproveitar o número errado.
    """
    referencia = date.fromisoformat(str(painel["data_referencia"]))
    ontem = referencia - timedelta(days=1)
    domingo = _comparacao(painel, "domingo")

    if domingo is not None and domingo["periodo_atual"] == ontem.isoformat():
        return _resposta(
            f"Ontem ({_dia(ontem)}) o valor vendido foi "
            f"{formatar_moeda(domingo['valor_atual'])}, contra "
            f"{formatar_moeda(domingo['valor_anterior'])} no mesmo dia da semana "
            f"anterior ({formatar_variacao(domingo['variacao'])}). "
            f"{domingo['observacao']}"
        )

    return _resposta(
        f"A base vai até {_dia(date.fromisoformat(str(painel['data_limite'])))}, "
        f"então não há o dia {_dia(ontem)} para responder."
    )


def _resposta_de_hoje(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    """"Como está hoje?": declarar a ausência em vez de mostrar o mês fechado."""
    referencia = date.fromisoformat(str(painel["data_referencia"]))
    limite = date.fromisoformat(str(painel["data_limite"]))
    return _resposta(
        f"A base vai até {_dia(limite)} e hoje é {_dia(referencia)}: não há venda "
        "de hoje para mostrar. O último dia com dados é o da base."
    )


def _resposta_de_ano_anterior(
    painel: dict[str, Any],
) -> dict[str, list[str] | str]:
    """Mesmo mês contra a janela deslocada em 364 dias."""
    item = _comparacao(painel, "ano_anterior")
    if item is None:
        return _resposta("Não há comparação com o ano anterior neste recorte.")

    if item["valor_atual"] is None or item["variacao"] is None:
        return _resposta(str(item["observacao"]))

    return _resposta(
        f"Em {item['periodo_atual']}, o valor vendido foi "
        f"{formatar_moeda(item['valor_atual'])}, contra "
        f"{formatar_moeda(item['valor_anterior'])} na mesma janela de 364 dias "
        f"antes ({formatar_variacao(item['variacao'])}). {item['observacao']}"
    )


def _resposta_de_piores(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    """Quem está abaixo do limite de atenção, a partir dos alertas do painel."""
    alertas = [
        item
        for item in (painel.get("alertas") or [])
        if item["tipo"] == "abaixo_da_meta"
    ]
    if alertas:
        return _resposta(" ".join(str(item["mensagem"]) for item in alertas[:3]))

    if not (painel.get("ranking") or []):
        return _resposta(
            "Não há ranking nesta visão: o desempenho dos colegas não é exibido. "
            "Use a sua meta e os seus indicadores para ver como está."
        )

    return _resposta(
        "Nenhum item do recorte está abaixo do limite de atenção da meta."
    )


def _resposta_de_melhores(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    """O primeiro colocado do ranking — quando existe ranking."""
    ranking = painel.get("ranking") or []
    if not ranking:
        return _resposta(
            "Não há ranking nesta visão: o desempenho dos colegas não é exibido."
        )

    melhor = ranking[0]
    return _resposta(
        f"O melhor atingimento do recorte é {melhor['nome']}, com "
        f"{formatar_percentual(melhor['atingimento'])} da meta e "
        f"{formatar_moeda(melhor['valor_vendido'])} vendidos."
    )


def _resposta_de_indicador(
    painel: dict[str, Any], chave: str
) -> dict[str, list[str] | str]:
    """Um indicador específico, com a fórmula que o originou."""
    item = _indicador(painel, chave)
    formatado = formatar_por_unidade(item["valor"], item["unidade"])

    if formatado is None:
        return _resposta(
            f"{item['rotulo']} não existe em {_mes(painel)} neste recorte: o "
            f"denominador é zero ({item['formula']})."
        )

    return _resposta(
        f"{item['rotulo']} em {_mes(painel)}: {formatado}. "
        f"Conta: {item['formula']}."
    )


def _resposta_de_ticket(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    return _resposta_de_indicador(painel, "ticket_medio")


def _resposta_de_pa(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    return _resposta_de_indicador(painel, "pa")


def _resposta_de_conversao(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    return _resposta_de_indicador(painel, "conversao")


def _resposta_de_preco(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    return _resposta_de_indicador(painel, "preco_medio")


def _resposta_de_vendas(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    return _resposta_de_indicador(painel, "vendas")


def _resposta_de_pecas(painel: dict[str, Any]) -> dict[str, list[str] | str]:
    return _resposta_de_indicador(painel, "pecas")


def _resposta_de_atendimentos(
    painel: dict[str, Any],
) -> dict[str, list[str] | str]:
    return _resposta_de_indicador(painel, "atendimentos")


def _resposta_de_volumes(
    painel: dict[str, Any],
) -> dict[str, list[str] | str]:
    """Os três volumes do período, cada um com o próprio rótulo.

    Antes, "quantas peças?" e "quantos atendimentos?" caíam em `vendas` e
    devolviam o número de vendas como se fosse o pedido. A pergunta escolhe o
    indicador; este caminho responde os três quando o pedido é genérico
    ("volume").
    """
    partes = [
        f"{item['rotulo']}: {formatar_por_unidade(item['valor'], item['unidade'])}"
        for item in (
            _indicador(painel, chave)
            for chave in ("vendas", "pecas", "atendimentos")
        )
    ]
    return _resposta(f"Volumes em {_mes(painel)}: " + "; ".join(partes) + ".")


def _mes(painel: dict[str, Any]) -> str:
    return str(painel["periodo"]["mes"])


def _dia(data: date) -> str:
    return data.strftime("%d/%m/%Y")


def _valor(painel: dict[str, Any], chave: str) -> float | None:
    valor = _indicador(painel, chave)["valor"]
    return None if valor is None else float(valor)


# Ordem de precedência das intenções. O específico vem antes do genérico: "estamos
# melhor que o ano passado?" precisa cair em `ano_anterior`, não em "melhor".
# "p.a" é procurado com ponto porque o nome tem ponto; "pa" solto casaria com
# "para", "passado" e "parte".
_INTENCOES: Final[
    tuple[
        tuple[
            tuple[str, ...],
            Callable[[dict[str, Any]], dict[str, list[str] | str]],
        ],
        ...,
    ]
] = (
    (("comissao",), _resposta_de_comissao),
    (("hoje",), _resposta_de_hoje),
    (("ontem",), _resposta_de_ontem),
    (("domingo",), _resposta_de_domingo),
    (("ano anterior", "ano passado", "mesmo mes do ano"), _resposta_de_ano_anterior),
    (("semana",), _resposta_de_semana),
    (("meta", "falta", "atingi", "bati"), _resposta_de_meta),
    (("pior", "abaixo", "atencao", "esta mal", "preocupante"), _resposta_de_piores),
    (("melhor", "topo", "primeir", "destaque"), _resposta_de_melhores),
    (("ticket",), _resposta_de_ticket),
    (("p.a", "pecas por atendimento", "peca por atendimento"), _resposta_de_pa),
    (("conversao",), _resposta_de_conversao),
    (("preco",), _resposta_de_preco),
    (("quantas vendas",), _resposta_de_vendas),
    (("quantos atendimentos",), _resposta_de_atendimentos),
    (("quantas pecas",), _resposta_de_pecas),
    (("volume",), _resposta_de_volumes),
)

# Pedidos de visão geral. Não são intenção específica: caem no resumo de segunda.
_PEDIDOS_DE_RESUMO: Final[tuple[str, ...]] = (
    "resumo",
    "como foi",
    "como esta",
    "visao geral",
    "segunda",
    "fechamento",
    "geral",
)
