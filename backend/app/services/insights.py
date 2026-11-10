"""Serviço de insights: IA com validação e fallback determinístico.

Fluxo:

1. monta o painel do perfil (números já calculados);
2. monta um contexto curado e o resumo de fallback;
3. se houver cliente de IA, chama a DeepSeek;
4. valida o JSON de resposta, os números e as referências;
5. qualquer falha cai no fallback, sem interromper a demo.

A IA não calcula nada. Ela só transforma o contexto em texto; o backend continua
sendo a fonte única dos indicadores.
"""

from __future__ import annotations

import json
from datetime import date
from typing import Any, Protocol

from app.config import configuracao
from app.data.loader import DadosAurora
from app.services import contexto, fallback, paineis
from app.services.deepseek_client import ClienteDeepSeek, ErroDeepSeek
from app.services.perfis import Perfil

SISTEMA = """Você é o assistente Aurora Insights. Sua função é explicar os números que o backend já calculou.

Regras obrigatórias:
1. Use exclusivamente o contexto JSON recebido. Não invente, não estime e não calcule novos números.
2. Cite os números exatamente como aparecem no contexto. Quando houver um campo terminado em `_formatado`, copie esse texto; não recalcule percentual, não converta proporção e não acrescente casas decimais.
3. Se a informação não estiver no contexto, escreva "não há dado no contexto".
4. Não cite nome de loja, regional ou vendedor que não esteja no contexto.
5. Não mencione comissão de terceiros. O contexto só traz a comissão do próprio perfil, quando existir.
6. Não invente causas (clima, reforma, férias); a base não tem esses dados.
7. Responda em português do Brasil, em JSON válido, com exatamente estas chaves: resumo, destaques_positivos, pontos_de_atencao, recomendacoes.
8. resumo: até 3 frases. Cada lista: até 3 itens curtos.
9. Não conte itens de lista e não escreva quantidades por extenso ("três lojas", "dois vendedores"). Cite apenas quantidades que apareçam explicitamente no contexto.

Glossário:
- Ticket médio = valor_vendido ÷ vendas.
- P.A. = peças ÷ vendas.
- Preço médio = valor_vendido ÷ peças.
- Conversão = vendas ÷ atendimentos.
- Atingimento = valor_vendido ÷ meta do mês.
"""


class ClienteDeIA(Protocol):
    """Contrato mínimo do cliente de IA (permite fake nos testes)."""

    def consultar(self, mensagens: list[dict[str, str]]) -> str: ...


def gerar_insights(
    dados: DadosAurora,
    perfil: Perfil,
    *,
    mes: str,
    pergunta: str | None,
    data_limite: date,
    data_referencia: date,
    cliente: ClienteDeIA | None = None,
) -> dict[str, Any]:
    """Gera o resumo do perfil, usando IA quando possível e fallback sempre."""
    painel = paineis.montar_painel(
        dados,
        perfil,
        mes=mes,
        data_limite=data_limite,
        data_referencia=data_referencia,
    )
    ctx = contexto.montar_contexto(painel)
    resumo_fallback = fallback.gerar_resumo(painel)

    if cliente is None:
        if not configuracao.chave_deepseek:
            return _resposta_fallback(
                perfil,
                resumo_fallback,
                "Chave da DeepSeek não configurada; usando resumo determinístico.",
            )
        cliente = ClienteDeepSeek(
            configuracao.chave_deepseek,
            configuracao.modelo_deepseek,
            configuracao.tempo_limite_deepseek_ms,
        )

    try:
        texto = cliente.consultar(_mensagens(ctx, pergunta))
    except ErroDeepSeek as erro:
        return _resposta_fallback(
            perfil,
            resumo_fallback,
            f"IA indisponível: {erro}. Usando resumo determinístico.",
        )

    try:
        dados_ia = _interpretar(texto)
    except ValueError:
        return _resposta_fallback(
            perfil,
            resumo_fallback,
            "A IA respondeu fora do formato esperado; usando resumo determinístico.",
        )

    texto_validavel = _texto_para_validar(dados_ia)

    # Barreira 1: nenhum número pode existir fora do contexto.
    invalidos = contexto.validar_numeros(
        texto_validavel, contexto.numeros_do_contexto(ctx)
    )
    if invalidos:
        return _resposta_fallback(
            perfil,
            resumo_fallback,
            f"A IA citou {len(invalidos)} número(s) fora do contexto; "
            "usando resumo determinístico.",
        )

    # Barreira 2: nenhuma loja/vendedor/regional fora do contexto.
    referencias_invalidas = contexto.validar_referencias(
        texto_validavel, contexto.referencias_do_contexto(ctx)
    )
    if referencias_invalidas:
        return _resposta_fallback(
            perfil,
            resumo_fallback,
            f"A IA citou {len(referencias_invalidas)} referência(s) fora do "
            "contexto; usando resumo determinístico.",
        )

    # Barreira 3: a IA não pode contar itens de lista por extenso.
    if contexto.quantidades_por_extenso(texto_validavel):
        return _resposta_fallback(
            perfil,
            resumo_fallback,
            "A IA citou quantidade por extenso; usando resumo determinístico.",
        )

    return {
        "perfil": perfil.identificador,
        "origem": "ia",
        "resumo": dados_ia["resumo"],
        "destaques_positivos": dados_ia["destaques_positivos"],
        "pontos_de_atencao": dados_ia["pontos_de_atencao"],
        "recomendacoes": dados_ia["recomendacoes"],
        "numeros_citados": _unicos(
            token for token, _ in contexto.extrair_numeros(texto_validavel)
        ),
        "aviso": None,
    }


def _mensagens(
    ctx: dict[str, Any], pergunta: str | None
) -> list[dict[str, str]]:
    """Prompt fixo + contexto estável + pedido específico."""
    pedido = (pergunta or "").strip() or (
        "Gere o resumo de segunda-feira para este perfil."
    )
    return [
        {"role": "system", "content": SISTEMA},
        {
            "role": "user",
            "content": (
                "Contexto (JSON):\n"
                + contexto.texto_do_contexto(ctx)
                + "\n\nPedido: "
                + pedido
            ),
        },
    ]


def _interpretar(texto: str) -> dict[str, Any]:
    """Extrai e valida o JSON da IA contra o contrato mínimo."""
    bruto = _extrair_json(texto)
    if not isinstance(bruto, dict):
        raise ValueError("resposta não é um objeto JSON")

    resumo = bruto.get("resumo")
    if not isinstance(resumo, str) or not resumo.strip():
        raise ValueError("campo resumo ausente ou vazio")

    resultado: dict[str, Any] = {"resumo": _limitar(resumo, 800)}
    for chave in ("destaques_positivos", "pontos_de_atencao", "recomendacoes"):
        valor = bruto.get(chave)
        if not isinstance(valor, list) or not all(
            isinstance(item, str) for item in valor
        ):
            raise ValueError(f"campo {chave} ausente ou inválido")
        resultado[chave] = [_limitar(item, 300) for item in valor][:5]
    return resultado


def _extrair_json(texto: str) -> Any:
    """Aceita JSON puro ou cercado por texto/markdown."""
    inicio = texto.find("{")
    fim = texto.rfind("}")
    if inicio < 0 or fim <= inicio:
        raise ValueError("nenhum objeto JSON encontrado")
    try:
        return json.loads(texto[inicio : fim + 1])
    except json.JSONDecodeError as erro:
        raise ValueError("JSON inválido") from erro


def _limitar(texto: str, limite: int) -> str:
    """Normaliza espaços e limita o tamanho para não inflar o payload."""
    return " ".join(str(texto).split())[:limite].rstrip()


def _texto_para_validar(dados: dict[str, Any]) -> str:
    partes = [dados["resumo"]]
    for chave in ("destaques_positivos", "pontos_de_atencao", "recomendacoes"):
        partes.extend(dados[chave])
    return " ".join(partes)


def _resposta_fallback(
    perfil: Perfil, resumo: dict[str, Any], aviso: str
) -> dict[str, Any]:
    texto = _texto_para_validar(resumo)
    return {
        "perfil": perfil.identificador,
        "origem": "fallback",
        "resumo": resumo["resumo"],
        "destaques_positivos": resumo["destaques_positivos"],
        "pontos_de_atencao": resumo["pontos_de_atencao"],
        "recomendacoes": resumo["recomendacoes"],
        "numeros_citados": _unicos(
            token for token, _ in contexto.extrair_numeros(texto)
        ),
        "aviso": aviso,
    }


def _unicos(itens: Any) -> list[str]:
    """Remove duplicatas preservando a ordem de citação."""
    vistos: set[str] = set()
    saida: list[str] = []
    for item in itens:
        if item not in vistos:
            vistos.add(item)
            saida.append(item)
    return saida
