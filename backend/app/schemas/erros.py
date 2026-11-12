"""Contrato de resposta de erro da API.

Todo erro devolvido pelo backend tem **o mesmo formato**, seja ele 400, 404, 422
ou 500::

    {
      "detail": "perfil desconhecido: 'carla'. Disponíveis: marcos, patricia, diego, bianca.",
      "codigo": "PERFIL_DESCONHECIDO",
      "requisicao_id": "9f3c1a2b7d10"
    }

Três decisões deliberadas:

1. **``detail`` é mantido** porque era a chave usada pelo formato padrão do
   FastAPI (``HTTPException``). Preservá-la garante que nada que já consumia a
   API quebre — o formato anterior continua sendo um subconjunto deste.
2. **``codigo`` é o campo que o frontend deve testar.** Texto de mensagem muda
   com a redação; código estável, não.
3. **``requisicao_id``** liga a resposta ao log do servidor. É o que permite
   investigar um 500 relatado pelo usuário sem expor stack trace no cliente.

Em erro de validação (422), ``detail`` é a lista de problemas de campo — mesmo
tipo que o FastAPI já devolvia.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class RespostaErro(BaseModel):
    """Corpo padrão de qualquer resposta de erro."""

    detail: str | list[dict[str, Any]]
    codigo: str
    requisicao_id: str | None = None
