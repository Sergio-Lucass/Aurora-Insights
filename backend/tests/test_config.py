"""Testes da leitura de configuração por variável de ambiente.

Nenhum valor inválido em variável opcional pode derrubar o startup: o padrão
assume o lugar. Estes testes protegem essa decisão em ``config.py``.
"""

from __future__ import annotations

import pytest

from app.config import _inteiro_do_ambiente

VARIAVEL = "AURORA_TESTE_INTEIRO"


def test_le_inteiro_valido(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(VARIAVEL, "2500")

    assert _inteiro_do_ambiente(VARIAVEL, 15000) == 2500


def test_valor_invalido_usa_o_padrao(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(VARIAVEL, "quinze")

    assert _inteiro_do_ambiente(VARIAVEL, 15000) == 15000


def test_variavel_ausente_ou_vazia_usa_o_padrao(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(VARIAVEL, raising=False)
    assert _inteiro_do_ambiente(VARIAVEL, 15000) == 15000

    monkeypatch.setenv(VARIAVEL, "   ")
    assert _inteiro_do_ambiente(VARIAVEL, 15000) == 15000
