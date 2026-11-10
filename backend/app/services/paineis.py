"""Montagem do payload de dashboard por perfil.

Este módulo não calcula indicador nenhum: ele apenas organiza o que
`app.services.metricas` já calculou. A separação é intencional:

- `metricas.py` é a única fonte das fórmulas do `LEIAME.md`;
- `paineis.py` decide o que cada perfil vê, monta ranking, destaques, alertas e
  o `meta_info`;
- `routes/dashboards.py` é só a camada HTTP.

Regras de conteúdo fixadas para a demo:

- o mês padrão é o último mês completo (outubro), nunca novembro aberto;
- a semana é a de 26/10 a 01/11 comparada a 19/25/10;
- o domingo entra como nota, porque as lojas de rua não abrem;
- a comparação ano a ano usa 364 dias (mesmo dia da semana);
- a comissão de terceiros não é exibida; só a do próprio perfil.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from app.data.loader import DadosAurora
from app.services import metricas
from app.services.perfis import Perfil

# Limites de leitura usados nos destaques e alertas. São decisões de produto,
# não fórmulas do dicionário: 90% é o corte de "precisa de atenção".
LIMITE_ATENCAO = 0.90
MAXIMO_ALERTAS = 5
MAXIMO_DESTAQUES = 3


def validar_mes(dados: DadosAurora, mes: str) -> None:
    """Garante que o mês pedido existe na base de metas.

    A API não aceita qualquer mês: fora da base não há meta nem venda, e
    devolver zero seria pior do que recusar.
    """
    meses = set(dados.metas_loja["mes"].unique())
    if mes not in meses:
        disponiveis = ", ".join(sorted(meses))
        raise ValueError(f"mês fora da base: {mes!r}. Disponíveis: {disponiveis}.")


def montar_painel(
    dados: DadosAurora,
    perfil: Perfil,
    *,
    mes: str,
    data_limite: date,
    data_referencia: date,
) -> dict[str, Any]:
    """Monta o payload completo do perfil para o mês pedido.

    O recorte de lojas vem do perfil (resolvido no servidor). Para a rede,
    `lojas=None` evita filtrar 120 códigos em cada consulta; para regional e
    loja, a tupla do perfil é usada em todos os cálculos.
    """
    lojas_do_recorte = None if perfil.tipo_escopo == "rede" else perfil.lojas

    periodo = metricas.resumo_do_periodo(
        dados, mes, data_limite, lojas=lojas_do_recorte
    )
    totais = metricas.totais(dados, mes, data_limite, lojas=lojas_do_recorte)
    meta = metricas.meta_do_escopo(dados, mes, lojas=lojas_do_recorte)
    atingimento = metricas.atingimento(totais.valor_vendido, meta)

    # O ranking é a base de destaques e alertas. Para rede e regional ele é de
    # lojas; para a loja, de vendedores (o gerente fica de fora porque não tem
    # meta individual).
    ranking = _montar_ranking(dados, perfil, mes, data_limite)

    comparacoes = _montar_comparacoes(
        dados, perfil, mes, data_limite, bool(periodo["parcial"])
    )

    # Em mês parcial, ranking e destaques de atingimento seriam lidos como se o
    # mês estivesse fechado. O ranking continua disponível, mas os destaques são
    # suprimidos e o alerta de mês parcial assume o lugar dos alertas de meta.
    destaques = [] if periodo["parcial"] else _montar_destaques(ranking)
    alertas = _montar_alertas(ranking, periodo)

    return {
        "perfil": {
            "identificador": perfil.identificador,
            "usuario_id": perfil.usuario_id,
            "nome": perfil.nome,
            "papel": perfil.papel,
            "escopo": perfil.escopo,
            "vendedor_id": perfil.vendedor_id,
        },
        "escopo": {
            "tipo": perfil.tipo_escopo,
            "valor": perfil.escopo,
            "quantidade_lojas": len(perfil.lojas),
        },
        "data_referencia": data_referencia.isoformat(),
        "periodo": periodo,
        "indicadores": _montar_indicadores(totais),
        "meta": {
            "valor": meta,
            "atingimento": atingimento,
            "observacao": (
                "Mês parcial; não comparar com a meta cheia."
                if periodo["parcial"]
                else "Mês fechado."
            ),
        },
        # A comissão é sempre a do próprio perfil. Para Marcos e Patrícia,
        # `vendedor_id` é nulo e o campo fica nulo.
        "comissao_propria": _comissao_propria(dados, perfil, mes, data_limite),
        "comparacoes": comparacoes,
        "ranking": ranking,
        "destaques": destaques,
        "alertas": alertas,
        "meta_info": _montar_meta_info(dados, perfil, periodo, comparacoes),
    }


def _montar_indicadores(totais: metricas.Indicadores) -> list[dict[str, object]]:
    """Lista os indicadores com rótulo, unidade e fórmula de origem.

    A fórmula acompanha o número para que a interface possa explicar de onde
    ele veio sem recalcular nada. `unidade="fracao"` significa que 0,3571 deve
    ser exibido como 35,71%.
    """
    return [
        {
            "chave": "valor_vendido",
            "rotulo": "Valor vendido",
            "valor": totais.valor_vendido,
            "unidade": "BRL",
            "formula": "soma de valor_vendido",
        },
        {
            "chave": "vendas",
            "rotulo": "Vendas",
            "valor": totais.vendas,
            "unidade": "unidade",
            "formula": "soma de vendas",
        },
        {
            "chave": "pecas",
            "rotulo": "Peças",
            "valor": totais.pecas,
            "unidade": "unidade",
            "formula": "soma de pecas",
        },
        {
            "chave": "atendimentos",
            "rotulo": "Atendimentos",
            "valor": totais.atendimentos,
            "unidade": "unidade",
            "formula": "soma de atendimentos",
        },
        {
            "chave": "ticket_medio",
            "rotulo": "Ticket médio",
            "valor": totais.ticket_medio,
            "unidade": "BRL",
            "formula": "valor_vendido ÷ vendas",
        },
        {
            # O dicionário de dados define P.A. como peças ÷ vendas. O nome
            # completo "peças por atendimento" é ambíguo; por isso a métrica
            # separada aparece logo abaixo.
            "chave": "pa",
            "rotulo": "P.A.",
            "valor": totais.pa,
            "unidade": "razao",
            "formula": "pecas ÷ vendas",
        },
        {
            "chave": "pecas_por_atendimento",
            "rotulo": "Peças por atendimento",
            "valor": totais.pecas_por_atendimento,
            "unidade": "razao",
            "formula": "pecas ÷ atendimentos",
        },
        {
            "chave": "preco_medio",
            "rotulo": "Preço médio",
            "valor": totais.preco_medio,
            "unidade": "BRL",
            "formula": "valor_vendido ÷ pecas",
        },
        {
            "chave": "conversao",
            "rotulo": "Taxa de conversão",
            "valor": totais.conversao,
            "unidade": "fracao",
            "formula": "vendas ÷ atendimentos",
        },
    ]


def _montar_ranking(
    dados: DadosAurora, perfil: Perfil, mes: str, data_limite: date
) -> list[dict[str, object]]:
    """Ranking de lojas (rede/regional) ou de vendedores (loja).

    Para a loja, só entram vendedores com meta individual. O gerente vende, mas
    não tem meta; incluí-lo no ranking de atingimento misturaria conceitos.
    """
    if perfil.tipo_escopo in ("rede", "regional", "lojas"):
        linhas = metricas.por_loja(dados, mes, data_limite)
        if perfil.tipo_escopo in ("regional", "lojas"):
            permitidas = set(perfil.lojas)
            linhas = [linha for linha in linhas if linha["loja_id"] in permitidas]
        linhas = [linha for linha in linhas if linha["atingimento"] is not None]
        linhas.sort(
            key=lambda linha: (linha["atingimento"], linha["valor_vendido"]),
            reverse=True,
        )
        return [
            {
                "posicao": posicao,
                "tipo": "loja",
                "referencia": linha["loja_id"],
                "nome": linha["nome"],
                "valor_vendido": linha["valor_vendido"],
                "meta_valor": linha["meta_valor"],
                "atingimento": linha["atingimento"],
                "dias_com_dados": linha["dias_com_dados"],
                "dias_escalados": None,
            }
            for posicao, linha in enumerate(linhas, start=1)
        ]

    linhas = metricas.por_vendedor(dados, perfil.lojas[0], mes, data_limite)
    linhas = [
        linha
        for linha in linhas
        if linha["cargo"] == "vendedor" and linha["meta_valor"] is not None
    ]
    linhas.sort(
        key=lambda linha: (linha["atingimento"], linha["valor_vendido"]),
        reverse=True,
    )
    return [
        {
            "posicao": posicao,
            "tipo": "vendedor",
            "referencia": linha["vendedor_id"],
            "nome": linha["nome"],
            "valor_vendido": linha["valor_vendido"],
            "meta_valor": linha["meta_valor"],
            "atingimento": linha["atingimento"],
            "dias_com_dados": linha["dias_com_dados"],
            "dias_escalados": linha["dias_escalados"],
        }
        for posicao, linha in enumerate(linhas, start=1)
    ]


def _montar_comparacoes(
    dados: DadosAurora,
    perfil: Perfil,
    mes: str,
    data_limite: date,
    parcial: bool,
) -> list[dict[str, object]]:
    """Comparações que sustentam o resumo de segunda-feira."""
    return [
        _comparar_semana(dados, perfil, data_limite),
        _comparar_domingo(dados, perfil, data_limite),
        _comparar_ano_anterior(dados, perfil, mes, data_limite, parcial),
    ]


def _comparar_semana(
    dados: DadosAurora, perfil: Perfil, data_limite: date
) -> dict[str, object]:
    """Últimos sete dias contra os sete anteriores (26/10–01/11 vs 19–25/10)."""
    lojas = _lojas_do_recorte(dados, perfil)
    fim = data_limite
    inicio = fim - timedelta(days=6)
    anterior_fim = inicio - timedelta(days=1)
    anterior_inicio = anterior_fim - timedelta(days=6)

    atual = _somar_serie(
        metricas.serie_diaria(dados, lojas=lojas, inicio=inicio, fim=fim)
    )
    anterior = _somar_serie(
        metricas.serie_diaria(
            dados, lojas=lojas, inicio=anterior_inicio, fim=anterior_fim
        )
    )

    observacao = "Sete dias."
    if not _lojas_de_rua(dados, perfil).empty:
        observacao = "Sete dias; lojas de rua não abrem aos domingos."

    return {
        "nome": "semana",
        "periodo_atual": f"{inicio.isoformat()} a {fim.isoformat()}",
        "periodo_anterior": f"{anterior_inicio.isoformat()} a {anterior_fim.isoformat()}",
        "valor_atual": atual,
        "valor_anterior": anterior,
        "variacao": _variacao(atual, anterior),
        "observacao": observacao,
    }


def _comparar_domingo(
    dados: DadosAurora, perfil: Perfil, data_limite: date
) -> dict[str, object]:
    """Domingo mais recente contra o domingo anterior.

    É uma nota de rodapé: em 01/11 as lojas de rua estão fechadas, então o
    número não deve ser lido como queda de venda.
    """
    lojas = _lojas_do_recorte(dados, perfil)
    domingo = _ultimo_domingo(data_limite)
    anterior = domingo - timedelta(days=7)
    serie = metricas.serie_diaria(
        dados, lojas=lojas, inicio=anterior, fim=domingo
    )
    atual = _valor_no_dia(serie, domingo)
    valor_anterior = _valor_no_dia(serie, anterior)

    ruas = _lojas_de_rua(dados, perfil)
    if ruas.empty:
        observacao = "Domingo: loja de shopping; leitura apenas indicativa."
    else:
        observacao = (
            f"Domingo: {len(ruas)} loja(s) de rua não abrem; "
            "leitura apenas indicativa."
        )

    return {
        "nome": "domingo",
        "periodo_atual": domingo.isoformat(),
        "periodo_anterior": anterior.isoformat(),
        "valor_atual": atual,
        "valor_anterior": valor_anterior,
        "variacao": _variacao(atual, valor_anterior),
        "observacao": observacao,
    }


def _comparar_ano_anterior(
    dados: DadosAurora,
    perfil: Perfil,
    mes: str,
    data_limite: date,
    parcial: bool,
) -> dict[str, object]:
    """Mesmo mês contra a janela de 364 dias antes (mesmo dia da semana).

    Em mês parcial a comparação é omitida: um dia de novembro contra um dia de
    novembro do ano anterior não sustenta conclusão de tendência.
    """
    if parcial:
        return {
            "nome": "ano_anterior",
            "periodo_atual": mes,
            "periodo_anterior": "mesma janela de 364 dias antes",
            "valor_atual": None,
            "valor_anterior": None,
            "variacao": None,
            "observacao": "Mês parcial: comparação ano a ano não é exibida.",
        }

    permitidas = set(_lojas_do_recorte(dados, perfil))
    linhas = [
        linha
        for linha in metricas.comparar_ano_anterior(dados, mes, data_limite)
        if linha["loja_id"] in permitidas
    ]
    comparaveis = [
        linha for linha in linhas if linha["valor_anterior"] is not None
    ]
    sem_base = sorted(
        linha["loja_id"] for linha in linhas if linha["valor_anterior"] is None
    )

    if not comparaveis:
        return {
            "nome": "ano_anterior",
            "periodo_atual": mes,
            "periodo_anterior": "mesma janela de 364 dias antes",
            "valor_atual": None,
            "valor_anterior": None,
            "variacao": None,
            "observacao": "Nenhuma loja do escopo tem base no ano anterior.",
        }

    atual = round(sum(float(linha["valor_atual"]) for linha in comparaveis), 2)
    anterior = round(
        sum(float(linha["valor_anterior"]) for linha in comparaveis), 2
    )

    observacao = (
        "Janela deslocada em 364 dias (mesmo dia da semana); "
        f"{len(comparaveis)} loja(s) comparável(is)."
    )
    if sem_base:
        observacao += (
            f" {len(sem_base)} loja(s) sem base no ano anterior: "
            f"{', '.join(sem_base)}."
        )
    observacao += (
        " A base anterior não tem atendimentos, então não há conversão no ano anterior."
    )

    return {
        "nome": "ano_anterior",
        "periodo_atual": mes,
        "periodo_anterior": "mesma janela de 364 dias antes",
        "valor_atual": atual,
        "valor_anterior": anterior,
        "variacao": _variacao(atual, anterior),
        "observacao": observacao,
    }


def _montar_destaques(
    ranking: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Até três melhores e três piores do ranking, sem repetir item."""
    if not ranking:
        return []

    selecionados: list[tuple[str, dict[str, object]]] = []
    vistos: set[int] = set()

    for item in ranking[:MAXIMO_DESTAQUES]:
        selecionados.append(("positivo", item))
        vistos.add(int(item["posicao"]))

    # O ranking está em ordem decrescente; por isso o "pior" está no fim.
    for item in reversed(ranking[-MAXIMO_DESTAQUES:]):
        if int(item["posicao"]) not in vistos:
            selecionados.append(("atencao", item))
            vistos.add(int(item["posicao"]))

    return [
        {
            "tipo": tipo,
            "titulo": "Melhor desempenho" if tipo == "positivo" else "Ponto de atenção",
            "descricao": _descricao_destaque(tipo, item),
            "referencia": item["referencia"],
        }
        for tipo, item in selecionados
    ]


def _descricao_destaque(tipo: str, item: dict[str, object]) -> str:
    """Texto determinístico do destaque; nenhuma IA participa desta frase."""
    percentual = _formatar_percentual(item["atingimento"])
    if tipo == "positivo":
        return (
            f"{item['nome']} está em {percentual} da meta, "
            f"com {_formatar_moeda(item['valor_vendido'])} vendidos."
        )

    meta = item["meta_valor"]
    falta = (
        max(float(meta) - float(item["valor_vendido"]), 0.0)
        if meta is not None
        else None
    )
    return (
        f"{item['nome']} está em {percentual} da meta; "
        f"faltam {_formatar_moeda(falta)}."
    )


def _montar_alertas(
    ranking: list[dict[str, object]], periodo: dict[str, object]
) -> list[dict[str, object]]:
    """Alertas de meta. Em mês parcial, só o alerta de leitura parcial."""
    if periodo["parcial"]:
        return [
            {
                "tipo": "mes_parcial",
                "mensagem": (
                    f"Mês parcial: {periodo['dias_com_dados']} de "
                    f"{periodo['dias_no_mes']} dias com dados. "
                    "Não leia o atingimento como se o mês estivesse fechado."
                ),
                "referencia": None,
                "falta_para_meta": None,
            }
        ]

    abaixo = [
        item
        for item in ranking
        if item["atingimento"] is not None
        and float(item["atingimento"]) < LIMITE_ATENCAO
    ]
    # O pior primeiro: o ranking está em ordem decrescente de atingimento.
    abaixo.sort(key=lambda item: float(item["atingimento"]))

    alertas: list[dict[str, object]] = []
    for item in abaixo[:MAXIMO_ALERTAS]:
        meta = item["meta_valor"]
        falta = (
            max(float(meta) - float(item["valor_vendido"]), 0.0)
            if meta is not None
            else None
        )
        alertas.append(
            {
                "tipo": "abaixo_da_meta",
                "mensagem": (
                    f"{item['nome']} está em "
                    f"{_formatar_percentual(item['atingimento'])} da meta; "
                    f"faltam {_formatar_moeda(falta)}."
                ),
                "referencia": item["referencia"],
                "falta_para_meta": round(falta, 2) if falta is not None else None,
            }
        )
    return alertas


def _montar_meta_info(
    dados: DadosAurora,
    perfil: Perfil,
    periodo: dict[str, object],
    comparacoes: list[dict[str, object]],
) -> list[str]:
    """Declara o que não está disponível ou não é exibido naquele perfil."""
    info: list[str] = []

    def adicionar(texto: str) -> None:
        if texto not in info:
            info.append(texto)

    adicionar(
        "A base não tem margem, lucro, estoque, tráfego, devoluções ou custo de pessoal."
    )

    if periodo["parcial"]:
        adicionar(
            f"Mês parcial: {periodo['dias_com_dados']} de "
            f"{periodo['dias_no_mes']} dias com dados; não leia o atingimento "
            "como se o mês estivesse fechado."
        )

    if _tem_loja_de_rua(dados, perfil):
        adicionar("Lojas de rua não abrem aos domingos.")

    ano_anterior = next(
        (item for item in comparacoes if item["nome"] == "ano_anterior"), None
    )
    if ano_anterior is not None and ano_anterior["valor_atual"] is not None:
        adicionar(
            "A comparação ano a ano usa a janela deslocada em 364 dias "
            "(mesmo dia da semana); a base anterior não tem atendimentos, "
            "então não há conversão no ano anterior."
        )

    if perfil.identificador == "marcos":
        adicionar(
            "A visão é da rede inteira; o detalhe individual de vendedor não é exibido."
        )
    elif perfil.identificador == "patricia":
        adicionar("O desempenho individual de vendedores não é exibido nesta visão.")
        adicionar("A base não tem motivo da queda (clima, reforma, férias).")
    elif perfil.identificador == "diego":
        adicionar(
            f"A visão cobre apenas a loja {perfil.lojas[0]} e não compara com outras lojas."
        )
        adicionar(
            "A comissão de outros vendedores não é exibida; apenas a do próprio perfil."
        )
        adicionar(
            "O gerente vende, mas não tem meta individual; o atingimento da loja inclui as vendas dele."
        )
        adicionar(
            "Vendedores sem nenhuma linha de venda no período não aparecem no ranking."
        )

    return info


def _comissao_propria(
    dados: DadosAurora, perfil: Perfil, mes: str, data_limite: date
) -> float | None:
    """Comissão do próprio perfil, nunca de terceiros.

    Marcos e Patrícia não têm `vendedor_id`; Diego tem (C0030). A função procura
    apenas a linha do próprio `vendedor_id` no recorte da loja.
    """
    if perfil.vendedor_id is None or perfil.tipo_escopo != "loja":
        return None

    for linha in metricas.por_vendedor(
        dados, perfil.lojas[0], mes, data_limite
    ):
        if linha["vendedor_id"] == perfil.vendedor_id:
            return float(linha["comissao"])
    return None


def _lojas_do_recorte(dados: DadosAurora, perfil: Perfil) -> list[str]:
    """Lista de lojas para as funções de série diária."""
    if perfil.tipo_escopo == "rede":
        return list(dados.lojas["loja_id"])
    return list(perfil.lojas)


def _lojas_de_rua(dados: DadosAurora, perfil: Perfil) -> Any:
    """Lojas de rua do escopo (fechadas aos domingos)."""
    lojas = _lojas_do_recorte(dados, perfil)
    return dados.lojas[
        dados.lojas["loja_id"].isin(lojas) & (dados.lojas["tipo"] == "rua")
    ]


def _tem_loja_de_rua(dados: DadosAurora, perfil: Perfil) -> bool:
    return not _lojas_de_rua(dados, perfil).empty


def _ultimo_domingo(data: date) -> date:
    """Domingo mais recente na data ou antes dela (segunda = 0, domingo = 6)."""
    return data - timedelta(days=(data.weekday() + 1) % 7)


def _somar_serie(serie: list[dict[str, object]]) -> float:
    return round(sum(float(linha["valor_vendido"]) for linha in serie), 2)


def _valor_no_dia(serie: list[dict[str, object]], dia: date) -> float:
    """Valor do dia; zero quando não há linha (loja fechada)."""
    for linha in serie:
        if linha["data"] == dia.isoformat():
            return float(linha["valor_vendido"])
    return 0.0


def _variacao(atual: float, anterior: float) -> float | None:
    if not anterior:
        return None
    return round(atual / anterior - 1, metricas.CASAS_PROPORCAO)


def _formatar_moeda(valor: float | None) -> str:
    """Formata 326697.48 como R$ 326.697,48 (padrão brasileiro)."""
    if valor is None:
        return "sem valor"
    texto = f"{float(valor):,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _formatar_percentual(valor: float | None) -> str:
    """Formata 0.9638 como 96,4%."""
    if valor is None:
        return "sem meta"
    return f"{float(valor) * 100:.1f}%".replace(".", ",")
