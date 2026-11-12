"""Limite de chamadas pagas à IA, por origem.

Só ``POST /api/insights`` gasta crédito da DeepSeek. Este módulo é a política
que impede uma origem (IP) de consumir a chave emprestada em rajada.

Decisões:

- **Janela deslizante em memória.** Não há banco nem dependência nova. O estado
  vive no processo e zera quando o servidor reinicia — suficiente para uma demo
  local.
- **Por origem, não global.** Uma pessoa não consome a cota das outras.
- **A origem é ``request.client.host``.** Cabeçalho ``X-Forwarded-For`` não é
  lido de propósito: sem um proxy confiável, ele é falsificável e viraria
  bypass. Atrás de um proxy, todos os clientes compartilham o IP do proxy e o
  limite passa a ser efetivamente global — falha fechado.
- **Quem estoura não recebe erro.** O orquestrador responde com o fallback
  determinístico e um aviso; a conversa continua, sem gastar crédito.
"""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable
from typing import Final

MAXIMO_POR_MINUTO: Final[int] = 10
JANELA_SEGUNDOS: Final[int] = 60


class LimiteDeInsights:
    """Janela deslizante de chamadas permitidas por origem.

    ``relogio`` existe para o teste controlar o tempo sem ``sleep``: em
    produção é ``time.monotonic``, que não sofre ajuste de relógio.
    """

    def __init__(
        self,
        maximo: int = MAXIMO_POR_MINUTO,
        janela_segundos: int = JANELA_SEGUNDOS,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        self._maximo = maximo
        self._janela = janela_segundos
        self._relogio = relogio
        self._registros: dict[str, deque[float]] = {}

    def permitir(self, origem: str) -> bool:
        """Registra a tentativa e diz se ela pode chamar a IA.

        A tentativa só é registrada quando permitida: uma origem bloqueada não
        estende o próprio bloqueio ao continuar tentando.
        """
        agora = self._relogio()
        limite = agora - self._janela

        historico = self._registros.setdefault(origem, deque())
        while historico and historico[0] <= limite:
            historico.popleft()

        if len(historico) >= self._maximo:
            return False

        historico.append(agora)
        return True
