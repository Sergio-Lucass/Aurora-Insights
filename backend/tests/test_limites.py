"""Testes da janela deslizante que limita chamadas pagas à IA.

O limite é a proteção da chave emprestada: a unidade testada aqui é a regra de
contagem (quem pode, quando libera e se uma origem afeta a outra).
"""

from __future__ import annotations

from app.limites import JANELA_SEGUNDOS, MAXIMO_POR_MINUTO, LimiteDeInsights


class RelogioFalso:
    """Relógio controlável: os testes não esperam o minuto real passar."""

    def __init__(self) -> None:
        self.agora = 0.0

    def __call__(self) -> float:
        return self.agora

    def avancar(self, segundos: float) -> None:
        self.agora += segundos


def test_permite_ate_o_maximo_e_bloqueia_a_seguinte() -> None:
    limite = LimiteDeInsights(relogio=RelogioFalso())

    assert all(limite.permitir("10.0.0.1") for _ in range(MAXIMO_POR_MINUTO))
    assert limite.permitir("10.0.0.1") is False


def test_janela_libera_a_cota_quando_o_tempo_passa() -> None:
    relogio = RelogioFalso()
    limite = LimiteDeInsights(relogio=relogio)
    for _ in range(MAXIMO_POR_MINUTO):
        assert limite.permitir("10.0.0.1")

    relogio.avancar(JANELA_SEGUNDOS + 0.1)

    assert limite.permitir("10.0.0.1") is True


def test_tentativa_bloqueada_nao_estende_o_bloqueio() -> None:
    relogio = RelogioFalso()
    limite = LimiteDeInsights(relogio=relogio)
    for _ in range(MAXIMO_POR_MINUTO):
        limite.permitir("10.0.0.1")

    for _ in range(5):
        assert limite.permitir("10.0.0.1") is False

    relogio.avancar(JANELA_SEGUNDOS + 0.1)

    assert limite.permitir("10.0.0.1") is True


def test_origens_tem_cotas_independentes() -> None:
    limite = LimiteDeInsights(relogio=RelogioFalso())
    for _ in range(MAXIMO_POR_MINUTO):
        limite.permitir("10.0.0.1")

    assert limite.permitir("10.0.0.1") is False
    assert limite.permitir("10.0.0.2") is True
