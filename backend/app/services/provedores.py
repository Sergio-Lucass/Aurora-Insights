"""Provedores de insight — duas implementações do mesmo contrato.

O que é um provedor
-------------------
"Produzir o resumo de um perfil" tem duas implementações legítimas e
mutuamente exclusivas:

- ``ProvedorIA``: chama a DeepSeek, recebe JSON e **só aceita** a resposta se ela
  passar nas barreiras de validação (contrato, allowlist numérica, allowlist de
  referências e proibição de contagem por extenso);
- ``ProvedorDeterministico``: monta o texto por template a partir do painel já
  calculado, sem IA.

Antes, essas duas formas estavam no mesmo arquivo de orquestração, com cinco
blocos repetidos de "deu errado, devolve o fallback". Agora:

- o contrato é ``ProvedorDeInsights.gerar`` — os dois provedores são
  intercambiáveis para quem chama;
- cada barreira de validação levanta ``RespostaDeIARejeitada`` com o motivo, e o
  orquestrador converte o motivo no mesmo ``aviso`` textual de antes;
- o fallback deixou de ser um "plano B" espalhado e passou a ser um provedor
  completo, com a mesma saída.

Por que isso é polimorfismo e não herança decorativa: ``insights.gerar_insights``
executa ``provedor.gerar(...)`` sem verificar qual classe está do outro lado. A
diferença de comportamento é decidida pelo objeto, não por um ``if`` no
orquestrador.

A IA continua sem calcular nada: ela recebe o contexto já calculado e só
transforma número em texto. Qualquer tentativa de citar número ou referência
fora do contexto é rejeitada.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from app.erros import RespostaDeIARejeitada
from app.services import contexto, fallback
from app.services.deepseek_client import ClienteDeIA

# Prompt de sistema fixo. Ordem das regras = ordem de importância: primeiro
# "não invente", depois "não recalcule", depois formato.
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


@dataclass(frozen=True)
class ResultadoInsights:
    """Saída comum dos provedores, já pronta para virar payload da API.

    ``origem`` diz de onde veio o texto (``ia`` ou ``fallback``), e é o que a
    interface usa para mostrar ao usuário que houve degradação.
    """

    origem: str
    resumo: str
    destaques_positivos: list[str]
    pontos_de_atencao: list[str]
    recomendacoes: list[str]
    numeros_citados: list[str]


class ProvedorDeInsights(ABC):
    """Contrato único: transformar contexto em texto estruturado."""

    nome: str

    @abstractmethod
    def gerar(
        self, contexto_ia: dict[str, Any], pergunta: str | None
    ) -> ResultadoInsights:
        """Devolve o resultado ou levanta erro previsto.

        ``ProvedorIA`` pode levantar ``ErroDeepSeek`` (serviço fora) ou
        ``RespostaDeIARejeitada`` (resposta inválida). O orquestrador trata os
        dois casos do mesmo jeito: usa o provedor determinístico.
        """


class ProvedorIA(ProvedorDeInsights):
    """Gera o texto com a DeepSeek, validando tudo antes de aceitar."""

    nome = "ia"

    def __init__(self, cliente: ClienteDeIA) -> None:
        # Dependência injetada: permite fake nos testes sem tocar em rede.
        self._cliente = cliente

    def gerar(
        self, contexto_ia: dict[str, Any], pergunta: str | None
    ) -> ResultadoInsights:
        texto = self._cliente.consultar(_mensagens(contexto_ia, pergunta))

        try:
            dados = _interpretar(texto)
        except ValueError as erro:
            raise RespostaDeIARejeitada(
                "A IA respondeu fora do formato esperado"
            ) from erro

        validavel = _texto_para_validar(dados)

        # Barreira 1: nenhum número pode existir fora do contexto.
        invalidos = contexto.validar_numeros(
            validavel, contexto.numeros_do_contexto(contexto_ia)
        )
        if invalidos:
            raise RespostaDeIARejeitada(
                f"A IA citou {len(invalidos)} número(s) fora do contexto"
            )

        # Barreira 2: nenhuma loja/vendedor/regional fora do contexto.
        referencias = contexto.validar_referencias(
            validavel, contexto.referencias_do_contexto(contexto_ia)
        )
        if referencias:
            raise RespostaDeIARejeitada(
                f"A IA citou {len(referencias)} referência(s) fora do contexto"
            )

        # Barreira 3: a IA não pode contar itens de lista por extenso.
        if contexto.quantidades_por_extenso(validavel):
            raise RespostaDeIARejeitada("A IA citou quantidade por extenso")

        return ResultadoInsights(
            origem=self.nome,
            resumo=dados["resumo"],
            destaques_positivos=dados["destaques_positivos"],
            pontos_de_atencao=dados["pontos_de_atencao"],
            recomendacoes=dados["recomendacoes"],
            numeros_citados=_unicos(
                token for token, _ in contexto.extrair_numeros(validavel)
            ),
        )


class ProvedorDeterministico(ProvedorDeInsights):
    """Monta o texto por template, sem IA, a partir do painel calculado.

    Recebe o painel no construtor porque é a única coisa de que precisa; assim o
    método ``gerar`` respeita o mesmo contrato do ``ProvedorIA``.
    """

    nome = "deterministico"

    def __init__(self, painel: dict[str, Any]) -> None:
        self._painel = painel

    def gerar(
        self, contexto_ia: dict[str, Any], pergunta: str | None
    ) -> ResultadoInsights:
        # O contexto curado não é usado: o template lê o painel completo, que é a
        # fonte dos números. A pergunta, sim: ela escolhe o recorte da resposta.
        resumo = fallback.responder(self._painel, pergunta)
        texto = _texto_para_validar(resumo)

        return ResultadoInsights(
            origem="fallback",
            resumo=str(resumo["resumo"]),
            destaques_positivos=list(resumo["destaques_positivos"]),
            pontos_de_atencao=list(resumo["pontos_de_atencao"]),
            recomendacoes=list(resumo["recomendacoes"]),
            numeros_citados=_unicos(
                token for token, _ in contexto.extrair_numeros(texto)
            ),
        )


def _mensagens(
    contexto_ia: dict[str, Any], pergunta: str | None
) -> list[dict[str, str]]:
    """Prompt fixo + contexto estável + pedido específico.

    A ordem é deliberada: o que é estável (sistema) vem antes do que muda por
    perfil (contexto) e do que muda por requisição (pergunta). Isso favorece o
    cache de prompt do provedor.
    """
    pedido = (pergunta or "").strip() or (
        "Gere o resumo de segunda-feira para este perfil."
    )
    return [
        {"role": "system", "content": SISTEMA},
        {
            "role": "user",
            "content": (
                "Contexto (JSON):\n"
                + contexto.texto_do_contexto(contexto_ia)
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
    """Concatena só os campos textuais, para as allowlists analisarem tudo."""
    partes = [str(dados["resumo"])]
    for chave in ("destaques_positivos", "pontos_de_atencao", "recomendacoes"):
        partes.extend(str(item) for item in dados[chave])
    return " ".join(partes)


def _unicos(itens: Any) -> list[str]:
    """Remove duplicatas preservando a ordem de citação."""
    vistos: set[str] = set()
    saida: list[str] = []
    for item in itens:
        if item not in vistos:
            vistos.add(item)
            saida.append(item)
    return saida
