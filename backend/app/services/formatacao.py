"""Formatação de números no padrão brasileiro.

Centralizado porque o painel (T4) e o fallback da IA (T5) escrevem os mesmos
tipos de número: moeda, percentual e variação. A regra é simples e determinística
— nenhuma IA participa da formatação.
"""

from __future__ import annotations


def formatar_moeda(valor: float | None) -> str:
    """Formata 326697.48 como R$ 326.697,48."""
    if valor is None:
        return "sem valor"
    texto = f"{float(valor):,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_percentual(valor: float | None) -> str:
    """Formata 0.9638 como 96,4%."""
    if valor is None:
        return "sem meta"
    return f"{float(valor) * 100:.1f}%".replace(".", ",")


def formatar_variacao(valor: float | None) -> str:
    """Formata 0.0291 como +2,9% e -0.031 como -3,1%."""
    if valor is None:
        return "sem base"
    return f"{float(valor) * 100:+.1f}%".replace(".", ",")


def formatar_razao(valor: float | None, casas: int = 2) -> str:
    """Formata 1.8845 como 1,88 (P.A., peças por atendimento)."""
    if valor is None:
        return "sem valor"
    return f"{float(valor):.{casas}f}".replace(".", ",")


def formatar_inteiro(valor: float | None) -> str:
    """Formata 108492 como 108.492 (contagens)."""
    if valor is None:
        return "sem valor"
    return f"{int(valor):,}".replace(",", ".")


def formatar_por_unidade(valor: float | None, unidade: str | None) -> str | None:
    """Formata um indicador conforme a unidade que o backend declarou.

    Existe porque duas camadas precisam da mesma regra: o contexto enviado à IA
    (que copia o texto pronto) e o fallback (que escreve a resposta sem IA).
    Repetir a regra nos dois lugares faria o mesmo número sair com formatos
    diferentes conforme quem respondeu.

    `unidade` desconhecida cai em percentual de propósito: `fracao` é o caso
    restante do contrato e é o único que só faz sentido como percentual.
    """
    if valor is None:
        return None
    if unidade == "BRL":
        return formatar_moeda(valor)
    if unidade == "unidade":
        return formatar_inteiro(valor)
    if unidade == "razao":
        return formatar_razao(valor)
    return formatar_percentual(valor)
