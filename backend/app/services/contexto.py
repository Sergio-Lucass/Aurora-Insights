"""Contexto curado para a IA e validação do que ela pode citar.

A IA nunca recebe a base inteira nem calcula indicador. Ela recebe um recorte
pequeno do payload já calculado pelo backend:

- perfil, escopo, período, indicadores, meta e comparações;
- apenas as primeiras e as últimas posições do ranking (não as 120 lojas);
- destaques, alertas e `meta_info`.

Depois da resposta, duas barreiras impedem alucinação:

1. **Allowlist numérica:** todo número citado precisa existir no contexto.
2. **Allowlist de referências:** toda loja/vendedor/regional citada precisa
   existir no contexto.

Quando uma barreira falha, `insights.py` descarta a resposta da IA e usa o
fallback determinístico.
"""

from __future__ import annotations

import json
import re
from typing import Any

from app.services.formatacao import (
    formatar_inteiro,
    formatar_moeda,
    formatar_percentual,
    formatar_razao,
    formatar_variacao,
)

# Máscaras aplicadas antes de extrair números. Elas evitam que um ID (L004),
# uma data (2026-10-01, 26/10) ou um horário (9h) sejam confundidos com
# indicador. Datas e IDs podem ser citados pela IA; eles simplesmente não
# entram na validação numérica.
_MASCARAS = (
    re.compile(r"\b[LCR]\d{1,4}\b"),
    re.compile(r"\b\d{4}-\d{2}(?:-\d{2})?\b"),
    re.compile(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b"),
    re.compile(r"\b\d{1,2}h(?:\d{2})?\b"),
)

# Aceita 33.866.189,59 (pt-BR), 33866189.59 (en) e 96,4%.
_NUMERO = re.compile(
    r"(?<![\w.])(?:\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)(?![\w])"
)

# Quantidades por extenso são proibidas quando contam itens de dados:
# "três lojas" é uma contagem que a IA inferiu, não um número do contexto.
# "um/uma" ficam de fora porque também são artigos ("uma loja"), e a regex exige
# um substantivo contável depois do número para não rejeitar "duas casas
# decimais" (formatação, não contagem de dados).
_QUANTIDADE_EXTENSO = re.compile(
    r"\b(dois|duas|três|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|"
    r"quinze|vinte|trinta|cem|mil|milhão|milhões)\s+"
    r"(lojas?|vendedores?|vendas?|itens?|pontos?|destaques?|semanas?|dias?|"
    r"meses?|regionais?|pessoas?|colaboradores?)\b",
    re.IGNORECASE,
)

_REFERENCIA = re.compile(r"\b[LCR]\d{1,4}\b")
_ANO = re.compile(r"\b(20\d{2})\b")


def montar_contexto(painel: dict[str, Any]) -> dict[str, Any]:
    """Recorta o payload para o que a IA precisa saber.

    O ranking completo fica no payload do dashboard; para a IA bastam as
    primeiras e as últimas posições. Isso reduz token, latência e o risco de a
    IA citar uma loja que não está no recorte.
    """
    ranking = list(painel.get("ranking") or [])
    selecionados: list[dict[str, Any]] = []
    vistos: set[tuple[object, object]] = set()

    for item in ranking[:5] + list(reversed(ranking[-5:])):
        chave = (item.get("tipo"), item.get("referencia"))
        if chave not in vistos:
            selecionados.append(item)
            vistos.add(chave)

    # Os campos `*_formatado` existem para a IA copiar valores legíveis sem
    # recalcular: dinheiro com duas casas, proporção como percentual e P.A. como
    # razão. Os valores crus continuam no contexto para rastreabilidade.
    comissao = painel.get("comissao_propria")
    return {
        "perfil": painel["perfil"],
        "escopo": painel["escopo"],
        "data_referencia": painel["data_referencia"],
        "periodo": painel["periodo"],
        "indicadores": [
            _formatar_indicador(item) for item in painel["indicadores"]
        ],
        "meta": _formatar_meta(painel["meta"]),
        "comissao_propria": comissao,
        "comissao_propria_formatada": (
            formatar_moeda(comissao) if comissao is not None else None
        ),
        "comparacoes": [
            _formatar_comparacao(item) for item in painel["comparacoes"]
        ],
        "ranking": [_formatar_ranking(item) for item in selecionados],
        "destaques": painel["destaques"],
        "alertas": painel["alertas"],
        "meta_info": painel["meta_info"],
    }


def _formatar_indicador(item: dict[str, Any]) -> dict[str, Any]:
    copia = dict(item)
    copia["valor_formatado"] = _formatar_valor(
        item.get("valor"), item.get("unidade")
    )
    return copia


def _formatar_valor(valor: Any, unidade: Any) -> str | None:
    if valor is None:
        return None
    if unidade == "BRL":
        return formatar_moeda(valor)
    if unidade == "unidade":
        return formatar_inteiro(valor)
    if unidade == "razao":
        return formatar_razao(valor)
    return formatar_percentual(valor)


def _formatar_meta(meta: dict[str, Any]) -> dict[str, Any]:
    copia = dict(meta)
    atingimento = meta.get("atingimento")
    copia["atingimento_formatado"] = (
        formatar_percentual(atingimento) if atingimento is not None else None
    )
    return copia


def _formatar_comparacao(item: dict[str, Any]) -> dict[str, Any]:
    copia = dict(item)
    variacao = item.get("variacao")
    copia["variacao_formatada"] = (
        formatar_variacao(variacao) if variacao is not None else None
    )
    return copia


def _formatar_ranking(item: dict[str, Any]) -> dict[str, Any]:
    copia = dict(item)
    copia["valor_vendido_formatado"] = formatar_moeda(item.get("valor_vendido"))
    meta = item.get("meta_valor")
    copia["meta_valor_formatado"] = (
        formatar_moeda(meta) if meta is not None else None
    )
    atingimento = item.get("atingimento")
    copia["atingimento_formatado"] = (
        formatar_percentual(atingimento) if atingimento is not None else None
    )
    return copia


def texto_do_contexto(contexto: dict[str, Any]) -> str:
    """Serializa o contexto em JSON compacto (menos tokens)."""
    return json.dumps(contexto, ensure_ascii=False, separators=(",", ":"))


def extrair_numeros(texto: str) -> list[tuple[str, set[float]]]:
    """Extrai números do texto e devolve as leituras possíveis de cada token.

    Um token como `1.234` pode ser milhar (1234) ou decimal (1,234). Devolver
    as duas leituras evita rejeitar uma resposta correta por causa do formato.
    """
    limpo = _mascarar(texto)
    saida: list[tuple[str, set[float]]] = []
    for encontrado in _NUMERO.finditer(limpo):
        token = encontrado.group(0)
        valores = _possiveis_valores(token)
        if valores:
            saida.append((token, valores))
    return saida


def numeros_do_contexto(contexto: dict[str, Any]) -> set[float]:
    """Conjunto de números que a IA pode citar, com arredondamentos aceitos."""
    permitidos: set[float] = set()
    _coletar_numeros(contexto, permitidos)
    return permitidos


def validar_numeros(texto: str, permitidos: set[float]) -> list[str]:
    """Devolve os tokens numéricos que não existem no contexto."""
    invalidos: list[str] = []
    for token, possiveis in extrair_numeros(texto):
        if not any(_bate(valor, permitidos) for valor in possiveis):
            invalidos.append(token)
    return invalidos


def referencias_do_contexto(contexto: dict[str, Any]) -> set[str]:
    """IDs de loja, vendedor e regional presentes no contexto."""
    referencias: set[str] = set()
    _coletar_referencias(contexto, referencias)
    return referencias


def validar_referencias(texto: str, permitidas: set[str]) -> list[str]:
    """Devolve os IDs citados que não existem no contexto."""
    return [
        referencia
        for referencia in _REFERENCIA.findall(texto)
        if referencia not in permitidas
    ]


def quantidades_por_extenso(texto: str) -> list[str]:
    """Devolve quantidades escritas por extenso (ex.: "três lojas").

    A IA não deve contar itens de lista. Como a allowlist numérica não vê
    palavras, esta checagem fecha essa brecha.
    """
    return _QUANTIDADE_EXTENSO.findall(texto)


def _mascarar(texto: str) -> str:
    for padrao in _MASCARAS:
        texto = padrao.sub(" ", texto)
    return texto


def _possiveis_valores(token: str) -> set[float]:
    """Converte um token em uma ou mais leituras numéricas."""
    limpo = token.replace("R$", "").replace("%", "").replace(" ", "")
    if not limpo:
        return set()

    valores: set[float] = set()
    try:
        if "," in limpo and "." in limpo:
            # pt-BR: ponto é milhar e vírgula é decimal.
            valores.add(float(limpo.replace(".", "").replace(",", ".")))
        elif "," in limpo:
            # Pode ser decimal pt-BR (96,4) ou milhar inglês (1,234).
            valores.add(float(limpo.replace(",", ".")))
            valores.add(float(limpo.replace(",", "")))
        elif "." in limpo:
            valores.add(float(limpo))
            if limpo.count(".") == 1 and len(limpo.split(".")[-1]) == 3:
                # 1.234 pode ser milhar; 0.9638 é decimal.
                valores.add(float(limpo.replace(".", "")))
        else:
            valores.add(float(limpo))
    except ValueError:
        return set()
    return valores


def _bate(valor: float, permitidos: set[float]) -> bool:
    """Compara com tolerância de arredondamento (dinheiro e proporção)."""
    for casas in (0, 1, 2, 4):
        if round(valor, casas) in permitidos:
            return True
    return False


def _coletar_numeros(objeto: Any, permitidos: set[float]) -> None:
    """Percorre o contexto e registra todos os números citáveis."""
    if isinstance(objeto, bool):
        return
    if isinstance(objeto, (int, float)):
        _adicionar_valor(permitidos, float(objeto))
        return
    if isinstance(objeto, str):
        # Anos aparecem em datas; a IA pode citá-los sem que sejam indicador.
        for ano in _ANO.findall(objeto):
            permitidos.add(float(ano))
        for _, possiveis in extrair_numeros(objeto):
            for valor in possiveis:
                _adicionar_valor(permitidos, valor)
        return
    if isinstance(objeto, dict):
        for valor in objeto.values():
            _coletar_numeros(valor, permitidos)
        return
    if isinstance(objeto, (list, tuple, set)):
        # O tamanho da lista NÃO entra na allowlist: contar itens seria uma
        # inferência da IA, não um número do contexto. Se ela disser "três
        # lojas", isso não pode ser validado por um número que só existe porque
        # a lista tem três itens.
        for valor in objeto:
            _coletar_numeros(valor, permitidos)


def _adicionar_valor(permitidos: set[float], valor: float) -> None:
    """Registra o valor, o percentual correspondente e a magnitude."""
    for base in (valor, abs(valor)):
        for casas in (0, 1, 2, 4):
            permitidos.add(round(base, casas))
        for casas in (0, 1, 2, 4):
            permitidos.add(round(base * 100, casas))


def _coletar_referencias(objeto: Any, referencias: set[str]) -> None:
    if isinstance(objeto, str):
        referencias.update(_REFERENCIA.findall(objeto))
        return
    if isinstance(objeto, dict):
        for valor in objeto.values():
            _coletar_referencias(valor, referencias)
        return
    if isinstance(objeto, (list, tuple, set)):
        for valor in objeto:
            _coletar_referencias(valor, referencias)
