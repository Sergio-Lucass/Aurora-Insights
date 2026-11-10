"""Testes do cliente HTTP da DeepSeek, sem chamada real.

O cliente é testado com `urlopen` mockado. Os testes cobrem sucesso, erro de
autenticação, retry em falha transitória e resposta fora do formato.
"""

from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from unittest.mock import patch

import pytest

from app.services.deepseek_client import ClienteDeepSeek, ErroDeepSeek

CHAVE_FALSA = "sk-teste-nao-e-chave-real"


class RespostaFalsa:
    """Context manager mínimo que imita a resposta do urllib."""

    def __init__(self, corpo: bytes) -> None:
        self._corpo = corpo

    def __enter__(self) -> "RespostaFalsa":
        return self

    def __exit__(self, *args: object) -> bool:
        return False

    def read(self) -> bytes:
        return self._corpo


def _corpo_com_conteudo(conteudo: str) -> bytes:
    return json.dumps(
        {"choices": [{"message": {"content": conteudo}}]},
        ensure_ascii=False,
    ).encode("utf-8")


def test_consultar_devolve_o_conteudo() -> None:
    cliente = ClienteDeepSeek(CHAVE_FALSA, "deepseek-chat", 5000)

    with patch(
        "app.services.deepseek_client.urlopen",
        return_value=RespostaFalsa(_corpo_com_conteudo('{"resumo":"ok"}')),
    ) as mock:
        resultado = cliente.consultar([{"role": "user", "content": "oi"}])

    assert resultado == '{"resumo":"ok"}'
    assert mock.call_count == 1


def test_erro_401_nao_vaza_a_chave() -> None:
    cliente = ClienteDeepSeek(CHAVE_FALSA, "deepseek-chat", 5000)
    erro = HTTPError(
        "https://api.deepseek.com/chat/completions",
        401,
        "unauthorized",
        hdrs=None,
        fp=None,
    )

    with patch("app.services.deepseek_client.urlopen", side_effect=erro):
        with pytest.raises(ErroDeepSeek) as capturado:
            cliente.consultar([{"role": "user", "content": "oi"}])

    assert CHAVE_FALSA not in str(capturado.value)
    assert "não autorizado" in str(capturado.value)


def test_falha_transitoria_tenta_duas_vezes() -> None:
    cliente = ClienteDeepSeek(CHAVE_FALSA, "deepseek-chat", 5000)

    with patch(
        "app.services.deepseek_client.urlopen",
        side_effect=[
            URLError("timeout"),
            RespostaFalsa(_corpo_com_conteudo('{"resumo":"ok"}')),
        ],
    ) as mock:
        resultado = cliente.consultar([{"role": "user", "content": "oi"}])

    assert resultado == '{"resumo":"ok"}'
    assert mock.call_count == 2


def test_falha_persistente_esgota_as_duas_tentativas() -> None:
    cliente = ClienteDeepSeek(CHAVE_FALSA, "deepseek-chat", 5000)

    with patch(
        "app.services.deepseek_client.urlopen",
        side_effect=[URLError("timeout"), URLError("timeout")],
    ) as mock:
        with pytest.raises(ErroDeepSeek, match="indisponível"):
            cliente.consultar([{"role": "user", "content": "oi"}])

    assert mock.call_count == 2


def test_resposta_fora_do_formato_vira_erro_controlado() -> None:
    cliente = ClienteDeepSeek(CHAVE_FALSA, "deepseek-chat", 5000)

    with patch(
        "app.services.deepseek_client.urlopen",
        return_value=RespostaFalsa(b"isto nao e json"),
    ):
        with pytest.raises(ErroDeepSeek, match="formato"):
            cliente.consultar([{"role": "user", "content": "oi"}])
