"""Resolução de perfil e escopo de acesso.

O frontend escolhe apenas o identificador do perfil. Quem decide o que aquele
perfil pode ver é o servidor: o `escopo` é lido de `usuarios.csv`, conforme o
dicionário de dados do desafio.

A demo expõe três perfis fixos (`marcos`, `patricia`, `diego`). O mapa de
identificadores é fixo, mas o escopo não é duplicado no código: ele vem do CSV.
Assim, se o cadastro mudar, a API acompanha sem editar duas fontes de verdade.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import pandas as pd

from app.data.loader import DadosAurora

# Identificador usado na URL -> usuario_id em usuarios.csv.
# A lista é fechada porque a demo tem três pessoas; qualquer outro identificador
# é recusado antes de calcular qualquer número.
PERFIS_DA_DEMO: Final[tuple[tuple[str, str], ...]] = (
    ("marcos", "U0001"),
    ("patricia", "U0003"),
    ("diego", "U0075"),
)


class PerfilDesconhecido(ValueError):
    """O identificador de perfil não está na lista da demo."""


class EscopoInvalido(ValueError):
    """O escopo cadastrado não pôde ser convertido em uma lista de lojas."""


@dataclass(frozen=True)
class Perfil:
    """Perfil autorizado e o recorte de lojas que ele pode ver."""

    identificador: str
    usuario_id: str
    nome: str
    papel: str
    escopo: str
    tipo_escopo: str  # "rede", "regional", "lojas" ou "loja"
    lojas: tuple[str, ...]
    vendedor_id: str | None


def listar_perfis(dados: DadosAurora) -> list[Perfil]:
    """Resolve os três perfis da demo, na ordem em que aparecem na URL."""
    return [resolver_perfil(dados, identificador) for identificador, _ in PERFIS_DA_DEMO]


def resolver_perfil(dados: DadosAurora, identificador: str) -> Perfil:
    """Devolve o perfil pedido ou levanta erro se ele não estiver no mapa.

    O erro é intencional: sem perfil válido não há escopo, e sem escopo não há
    número. Não existe caminho em que o cliente informe a lista de lojas.
    """
    mapa = dict(PERFIS_DA_DEMO)
    usuario_id = mapa.get(identificador)
    if usuario_id is None:
        disponiveis = ", ".join(mapa)
        raise PerfilDesconhecido(
            f"perfil desconhecido: {identificador!r}. Disponíveis: {disponiveis}."
        )

    cadastro = dados.usuarios[dados.usuarios["usuario_id"] == usuario_id]
    if cadastro.empty:
        # Isso só acontece se a base for trocada por outra sem os três usuários.
        raise EscopoInvalido(f"usuário {usuario_id} não encontrado em usuarios.csv")

    linha = cadastro.iloc[0]
    escopo = str(linha["escopo"])
    lojas, tipo_escopo = _lojas_do_escopo(dados, escopo)

    # `vendedor_id` só existe para quem também vende (o gerente Diego, por
    # exemplo). É usado exclusivamente para mostrar a comissão do próprio perfil.
    vendedor_id = None if pd.isna(linha["vendedor_id"]) else str(linha["vendedor_id"])

    return Perfil(
        identificador=identificador,
        usuario_id=usuario_id,
        nome=str(linha["nome"]),
        papel=str(linha["papel"]),
        escopo=escopo,
        tipo_escopo=tipo_escopo,
        lojas=lojas,
        vendedor_id=vendedor_id,
    )


def _lojas_do_escopo(
    dados: DadosAurora, escopo: str
) -> tuple[tuple[str, ...], str]:
    """Converte a semântica de `usuarios.escopo` em lojas e tipo de recorte.

    O dicionário de dados define cinco formas: `rede`, um código de regional
    (`R1`), uma lista (`L004,L011,L017`), uma loja (`L004`) ou o código do
    próprio vendedor (`C0003`). As quatro primeiras são suportadas; a última
    ainda não é exposta na demo.
    """
    if escopo == "rede":
        return tuple(sorted(dados.lojas["loja_id"])), "rede"

    if escopo.startswith("R") and escopo[1:].isdigit():
        lojas = dados.lojas.loc[dados.lojas["regional_id"] == escopo, "loja_id"]
        if lojas.empty:
            raise EscopoInvalido(f"regional sem lojas cadastradas: {escopo}")
        return tuple(sorted(lojas)), "regional"

    if "," in escopo:
        lojas = tuple(item.strip() for item in escopo.split(",") if item.strip())
        _validar_lojas(dados, lojas, escopo)
        return lojas, "lojas"

    if escopo.startswith("L"):
        _validar_lojas(dados, (escopo,), escopo)
        return (escopo,), "loja"

    if escopo.startswith("C"):
        # O vendedor vê apenas o próprio desempenho; essa visão não faz parte
        # dos três perfis da demo e fica para uma tarefa futura.
        raise EscopoInvalido(
            f"escopo de vendedor ainda não exposto na demo: {escopo}"
        )

    raise EscopoInvalido(f"escopo não reconhecido: {escopo!r}")


def _validar_lojas(
    dados: DadosAurora, lojas: tuple[str, ...], escopo: str
) -> None:
    """Falha fechado se o escopo apontar para loja que não existe no cadastro."""
    existentes = set(dados.lojas["loja_id"])
    invalidas = [loja for loja in lojas if loja not in existentes]
    if invalidas:
        raise EscopoInvalido(
            f"escopo {escopo!r} aponta loja(s) inexistente(s): {invalidas}"
        )
