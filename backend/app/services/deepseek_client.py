"""Cliente HTTP da DeepSeek.

A chave é lida do ambiente pelo `config.py` e passada ao cliente; ela nunca é
impressa, registrada ou incluída em mensagem de erro. O cliente tem timeout
configurável e no máximo duas tentativas, apenas para falhas transitórias
(timeout, conexão, HTTP 429 e HTTP 5xx).

O endpoint é o compatível com OpenAI: `POST /chat/completions`.
"""

from __future__ import annotations

import json
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.erros import ErroDeIA

URL_DEEPSEEK = "https://api.deepseek.com/chat/completions"

# Limite de tentativas totais. Não há retry infinito: uma falha persistente
# vira fallback determinístico na camada de insights.
TENTATIVAS = 2


class ClienteDeIA(Protocol):
    """Contrato mínimo do cliente de IA.

    Fica ao lado da implementação concreta, e não no serviço que a consome:
    assim o fake de teste e o cliente real cumprem o mesmo contrato sem que
    ``provedores`` precise importar ``insights`` (o que criaria ciclo).
    """

    def consultar(self, mensagens: list[dict[str, str]]) -> str: ...


class ErroDeepSeek(ErroDeIA):
    """Falha controlada na chamada da IA (o chamador decide usar fallback).

    Herda de ``ErroDeIA`` para que o handler global reconheça o erro como falha
    de integração (503), sem que ``app/erros.py`` precise importar este módulo.
    """


class _ErroTransitorio(Exception):
    """Falha que vale uma nova tentativa."""


class ClienteDeepSeek:
    """Cliente mínimo, síncrono e sem dependência externa."""

    def __init__(self, chave: str, modelo: str, tempo_limite_ms: int) -> None:
        if not chave:
            raise ValueError("chave da DeepSeek vazia")
        self._chave = chave
        self._modelo = modelo
        # O timeout mínimo evita uma configuração acidental de 0 ms.
        self._tempo_limite_s = max(int(tempo_limite_ms), 1000) / 1000.0

    def consultar(self, mensagens: list[dict[str, str]]) -> str:
        """Envia as mensagens e devolve o texto da primeira escolha."""
        corpo = {
            "model": self._modelo,
            "messages": mensagens,
            "temperature": 0.2,
            "max_tokens": 800,
            "stream": False,
            # A DeepSeek é compatível com o parâmetro da OpenAI; o prompt
            # também pede JSON, então o fallback cobre qualquer recusa.
            "response_format": {"type": "json_object"},
        }
        dados = json.dumps(corpo).encode("utf-8")

        ultima_falha: Exception | None = None
        for _ in range(TENTATIVAS):
            try:
                return self._requisitar(dados)
            except _ErroTransitorio as erro:
                ultima_falha = erro

        raise ErroDeepSeek(
            "serviço da DeepSeek indisponível após duas tentativas"
        ) from ultima_falha

    def _requisitar(self, dados: bytes) -> str:
        requisicao = Request(
            URL_DEEPSEEK,
            data=dados,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                # A chave fica só neste header; não entra em log nem em erro.
                "Authorization": f"Bearer {self._chave}",
            },
            method="POST",
        )

        try:
            with urlopen(requisicao, timeout=self._tempo_limite_s) as resposta:
                texto = resposta.read().decode("utf-8")
        except HTTPError as erro:
            # HTTPError é subclasse de URLError; precisa vir primeiro.
            if erro.code == 429 or 500 <= erro.code < 600:
                raise _ErroTransitorio(f"HTTP {erro.code}") from erro
            raise ErroDeepSeek(self._mensagem_http(erro.code)) from erro
        except (URLError, TimeoutError, OSError) as erro:
            raise _ErroTransitorio("falha de conexão com a DeepSeek") from erro

        try:
            payload = json.loads(texto)
            conteudo = payload["choices"][0]["message"]["content"]
        except (json.JSONDecodeError, KeyError, IndexError, TypeError) as erro:
            raise ErroDeepSeek(
                "resposta da DeepSeek fora do formato esperado"
            ) from erro

        if not isinstance(conteudo, str) or not conteudo.strip():
            raise ErroDeepSeek("resposta da DeepSeek vazia")
        return conteudo

    @staticmethod
    def _mensagem_http(codigo: int) -> str:
        """Mensagem sanitizada: nunca inclui a chave nem o corpo do erro."""
        if codigo == 401:
            return "não autorizado (verifique a chave da DeepSeek)"
        if codigo == 402:
            return "saldo insuficiente na conta da DeepSeek"
        if codigo == 403:
            return "acesso negado pela DeepSeek"
        if codigo == 404:
            return "endpoint da DeepSeek não encontrado"
        if codigo == 422:
            return "requisição recusada pela DeepSeek"
        return f"erro HTTP {codigo} na DeepSeek"
