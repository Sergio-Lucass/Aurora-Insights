"""Configuração e nomes dos registradores de log da aplicação.

Centralizar aqui evita que cada módulo invente o seu ``logging.getLogger`` com
um nome diferente, e deixa explícito quais são os dois canais de log:

- ``aurora``: eventos da aplicação (startup, validação da base, erros tratados);
- ``aurora.requisicao``: uma linha por requisição HTTP, com id, status e tempo.

Nível configurável por ``NIVEL_DE_LOG`` (padrão ``INFO``). Não há dependência
externa: é a biblioteca padrão.
"""

from __future__ import annotations

import logging
import os

# Nomes públicos dos canais. Quem registra importa a constante daqui para que
# um rename não deixe linhas de log órfãs.
REGISTRADOR_APLICACAO = "aurora"
REGISTRADOR_REQUISICAO = "aurora.requisicao"

FORMATO = "%(asctime)s %(levelname)-8s %(name)s | %(message)s"
FORMATO_DATA = "%H:%M:%S"


def obter_registrador(nome: str) -> logging.Logger:
    """Devolve o registrador pedido (nome já qualificado)."""
    return logging.getLogger(nome)


def configurar_registro() -> None:
    """Configura o log da aplicação uma única vez.

    Se o processo já configurou o log raiz (o caso do ``uvicorn``), nada é
    feito: sobrescrever os handlers do servidor apagaria as linhas de acesso
    dele. Quando roda direto (``pytest``, ``python -m``), a configuração é feita
    aqui.
    """
    if logging.getLogger().handlers:
        return

    nivel = os.getenv("NIVEL_DE_LOG", "INFO").upper()
    # `getLevelName` devolve um inteiro para nível válido e uma string
    # ("Level FOO") para inválido; assim um valor errado no ambiente não
    # derruba o startup.
    if not isinstance(logging.getLevelName(nivel), int):
        nivel = "INFO"

    logging.basicConfig(level=nivel, format=FORMATO, datefmt=FORMATO_DATA)
