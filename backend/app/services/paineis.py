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
- a comissão de terceiros não é exibida; só a do próprio perfil;
- a visão do próprio vendedor mostra só os números da pessoa: sem ranking de
  colegas, sem comparação ano a ano (a base anterior é por loja) e com a comissão
  própria no lugar do ranking.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from app.data.loader import DadosAurora
from app.erros import MesForaDaBase
from app.services import metricas, rankings
from app.services.formatacao import formatar_moeda, formatar_percentual
from app.services.perfis import Perfil

# Limites de leitura usados nos destaques e alertas. São decisões de produto,
# não fórmulas do dicionário: 90% é o corte de "precisa de atenção".
LIMITE_ATENCAO = 0.90
MAXIMO_ALERTAS = 5
MAXIMO_DESTAQUES = 3
MAXIMO_LACUNAS = 5


def validar_mes(dados: DadosAurora, mes: str) -> None:
    """Garante que o mês pedido existe na base de metas.

    A API não aceita qualquer mês: fora da base não há meta nem venda, e
    devolver zero seria pior do que recusar.
    """
    meses = set(dados.metas_loja["mes"].unique())
    if mes not in meses:
        disponiveis = ", ".join(sorted(meses))
        raise MesForaDaBase(
            f"mês fora da base: {mes!r}. Disponíveis: {disponiveis}."
        )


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
    # O filtro é a única definição de "de quem são os números": a rede inteira,
    # as lojas do perfil ou uma pessoa. Na visão do próprio vendedor o recorte é o
    # `vendedor_id`, não a loja — somar a loja entregaria o resultado do time.
    filtro = _filtro_do_recorte(perfil)

    periodo = metricas.resumo_do_periodo(dados, mes, data_limite, **filtro)
    totais = metricas.totais(dados, mes, data_limite, **filtro)
    meta = metricas.meta_do_escopo(dados, mes, **filtro)
    atingimento = metricas.atingimento(totais.valor_vendido, meta)

    # O ranking é delegado ao construtor do tipo de escopo: lojas para rede e
    # regional, vendedores para loja única. A escolha é polimórfica, não um `if`
    # aqui dentro (ver `app/services/rankings.py`).
    ranking = rankings.construir_ranking(dados, perfil, mes, data_limite)

    comparacoes = _montar_comparacoes(
        dados, perfil, mes, data_limite, bool(periodo["parcial"])
    )

    # Em mês parcial, ranking e destaques de atingimento seriam lidos como se o
    # mês estivesse fechado. O ranking continua disponível, mas os destaques são
    # suprimidos e o alerta de mês parcial assume o lugar dos alertas de meta.
    destaques = [] if periodo["parcial"] else _montar_destaques(ranking)

    # Os alertas nascem do ranking (quem está abaixo de 90% no recorte). Sem
    # ranking — a visão do próprio vendedor — o alerta é sobre a própria meta.
    alertas = _montar_alertas(ranking, periodo) or _alerta_da_propria_meta(
        perfil, meta, atingimento, totais.valor_vendido
    )

    return {
        # `Perfil.como_dicionario()` é a única definição dos campos públicos do
        # perfil: a rota /api/profiles usa a mesma função.
        "perfil": perfil.como_dicionario(),
        "escopo": {
            "tipo": perfil.tipo_escopo,
            "valor": perfil.escopo,
            "quantidade_lojas": len(perfil.lojas),
        },
        "data_referencia": data_referencia.isoformat(),
        # Último dia com venda na base. Sem ele, a interface não consegue
        # responder "e hoje?" sem supor que a data de referência é o último dia.
        "data_limite": data_limite.isoformat(),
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
        # A comissão é sempre a do próprio perfil. Marcos e Patrícia não têm
        # `vendedor_id` e o campo fica nulo; Diego e Bianca recebem a sua.
        "comissao_propria": _comissao_propria(
            dados, perfil, mes, data_limite, totais=totais, meta=meta
        ),
        "comparacoes": comparacoes,
        "ranking": ranking,
        "destaques": destaques,
        "alertas": alertas,
        "meta_info": _montar_meta_info(
            dados, perfil, periodo, comparacoes, mes=mes, data_limite=data_limite
        ),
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
    filtro = _filtro_do_recorte(perfil)
    fim = data_limite
    inicio = fim - timedelta(days=6)
    anterior_fim = inicio - timedelta(days=1)
    anterior_inicio = anterior_fim - timedelta(days=6)

    atual = _somar_serie(
        metricas.serie_diaria(dados, **filtro, inicio=inicio, fim=fim)
    )
    anterior = _somar_serie(
        metricas.serie_diaria(
            dados, **filtro, inicio=anterior_inicio, fim=anterior_fim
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
    domingo = _ultimo_domingo(data_limite)
    anterior = domingo - timedelta(days=7)
    serie = metricas.serie_diaria(
        dados, **_filtro_do_recorte(perfil), inicio=anterior, fim=domingo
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

    if perfil.visao_propria:
        # `vendas_loja_ano_anterior.csv` é agregado por loja: não existe versão por
        # vendedor. Usar a da loja atribuiria a esta pessoa o resultado do time.
        return {
            "nome": "ano_anterior",
            "periodo_atual": mes,
            "periodo_anterior": "mesma janela de 364 dias antes",
            "valor_atual": None,
            "valor_anterior": None,
            "variacao": None,
            "observacao": (
                "A base do ano anterior é por loja: não há comparação por vendedor."
            ),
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
    percentual = formatar_percentual(item["atingimento"])
    if tipo == "positivo":
        return (
            f"{item['nome']} está em {percentual} da meta, "
            f"com {formatar_moeda(item['valor_vendido'])} vendidos."
        )

    meta = item["meta_valor"]
    falta = (
        max(float(meta) - float(item["valor_vendido"]), 0.0)
        if meta is not None
        else None
    )
    return (
        f"{item['nome']} está em {percentual} da meta; "
        f"faltam {formatar_moeda(falta)}."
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
                    f"{formatar_percentual(item['atingimento'])} da meta; "
                    f"faltam {formatar_moeda(falta)}."
                ),
                "referencia": item["referencia"],
                "falta_para_meta": round(falta, 2) if falta is not None else None,
            }
        )
    return alertas


def _alerta_da_propria_meta(
    perfil: Perfil,
    meta: float | None,
    atingimento: float | None,
    valor_vendido: float,
) -> list[dict[str, object]]:
    """Alerta da própria meta, para a visão que não tem ranking.

    Só existe abaixo do limite de atenção: acima dele não há ponto de atenção a
    destacar, e um alerta de "faltam R$ 0,00" seria ruído.
    """
    if not perfil.visao_propria or meta is None or atingimento is None:
        return []
    if atingimento >= LIMITE_ATENCAO:
        return []

    falta = max(float(meta) - float(valor_vendido), 0.0)
    return [
        {
            "tipo": "abaixo_da_meta",
            "mensagem": (
                f"Você está em {formatar_percentual(atingimento)} da sua meta; "
                f"faltam {formatar_moeda(falta)}."
            ),
            "referencia": perfil.vendedor_id,
            "falta_para_meta": round(falta, 2),
        }
    ]


def _montar_meta_info(
    dados: DadosAurora,
    perfil: Perfil,
    periodo: dict[str, object],
    comparacoes: list[dict[str, object]],
    *,
    mes: str,
    data_limite: date,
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

    # Lacuna de cobertura: a loja tem menos dias com venda que as lojas do
    # mesmo regime (abre ou não aos domingos). A data ausente não vira venda
    # zero e precisa ser declarada no painel, não só no relatório de validação.
    # A visão individual é de uma pessoa: a lacuna de loja não se aplica.
    if not perfil.visao_propria:
        lacunas = _lacunas_de_cobertura(dados, perfil, mes, data_limite)
        if lacunas:
            listadas = "; ".join(lacunas[:MAXIMO_LACUNAS])
            if len(lacunas) > MAXIMO_LACUNAS:
                listadas += f"; e mais {len(lacunas) - MAXIMO_LACUNAS} loja(s)"
            adicionar(
                f"Lacuna de dados: {listadas}. As datas sem linha não entram "
                "como venda zero."
            )

    if perfil.visao_propria:
        adicionar(
            f"A visão é individual: cobre apenas as suas vendas na loja "
            f"{perfil.lojas[0]}. O desempenho e a meta dos colegas não são exibidos."
        )
        adicionar(
            "Não há ranking nesta visão: comparar vendedores exporia o resultado deles."
        )
        adicionar(
            "A comissão exibida é a sua: 3% do valor vendido, mais o prêmio quando "
            "a meta do mês é batida."
        )
        adicionar(
            "A comparação ano a ano é por loja; não existe versão por vendedor na base."
        )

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
    dados: DadosAurora,
    perfil: Perfil,
    mes: str,
    data_limite: date,
    *,
    totais: metricas.Indicadores,
    meta: float | None,
) -> float | None:
    """Comissão do próprio perfil, nunca de terceiros.

    Marcos e Patrícia não têm `vendedor_id` e ficam sem o campo. Diego (gerente,
    C0030) e Bianca (vendedora, C0031) têm: a comissão é a da própria linha de
    venda no mês, com a meta que aquele perfil persegue.
    """
    if perfil.vendedor_id is None:
        return None

    # Visão própria: os totais já são só da pessoa; não há por que varrer a loja.
    if perfil.visao_propria:
        return metricas.comissao(totais.valor_vendido, meta)

    if perfil.tipo_escopo != "loja":
        return None

    for linha in metricas.por_vendedor(
        dados, perfil.lojas[0], mes, data_limite
    ):
        if linha["vendedor_id"] == perfil.vendedor_id:
            return float(linha["comissao"])
    return None


def _filtro_do_recorte(perfil: Perfil) -> dict[str, object]:
    """De quem são os números: a rede inteira, as lojas do perfil ou uma pessoa.

    Devolve sempre as duas chaves para poder ser usado como ``**filtro`` nas
    funções de `metricas`, que aceitam `lojas` e `vendedor` opcionais.
    """
    if perfil.visao_propria:
        return {"lojas": None, "vendedor": perfil.vendedor_id}
    return {
        "lojas": None if perfil.tipo_escopo == "rede" else perfil.lojas,
        "vendedor": None,
    }


def _lojas_do_recorte(dados: DadosAurora, perfil: Perfil) -> list[str]:
    """Lista de lojas para as funções de série diária."""
    if perfil.tipo_escopo == "rede":
        return list(dados.lojas["loja_id"])
    return list(perfil.lojas)


def _lacunas_de_cobertura(
    dados: DadosAurora,
    perfil: Perfil,
    mes: str,
    data_limite: date,
) -> list[str]:
    """Lojas do escopo com menos dias de venda que as do mesmo regime.

    A referência é o maior número de dias entre as lojas que abrem ou não aos
    domingos: o fechamento dominical da loja de rua é regra, não lacuna. Só a
    diferença dentro do regime indica data faltando.
    """
    cobertura = metricas.cobertura_por_loja(
        dados, mes, data_limite, lojas=_lojas_do_recorte(dados, perfil)
    )
    regime = dict(zip(dados.lojas["loja_id"], dados.lojas["abre_domingo"]))
    referencia: dict[str, int] = {}
    for loja, dias in cobertura.items():
        regime_da_loja = str(regime.get(loja, "sim"))
        referencia[regime_da_loja] = max(referencia.get(regime_da_loja, 0), dias)
    return [
        f"{loja} ({dias} de {referencia[str(regime.get(loja, 'sim'))]} dias)"
        for loja, dias in sorted(cobertura.items())
        if dias < referencia[str(regime.get(loja, "sim"))]
    ]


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



