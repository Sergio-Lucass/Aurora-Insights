"""Resolução polimórfica do campo ``usuarios.escopo``.

O problema que este módulo resolve
----------------------------------
A semântica de ``escopo`` tem cinco formas, definidas no dicionário de dados:

======  ==========================================  ==========================
valor   significado                                 recorte devolvido
======  ==========================================  ==========================
``rede``  toda a rede                                120 lojas, tipo ``rede``
``R1``    uma regional                               as lojas da regional
``L004,L011,L017``  lista explícita de lojas        exatamente essas lojas
``L004``  uma loja                                   uma loja
``C0031`` o próprio vendedor                        a loja onde a pessoa trabalha,
                                                    tipo ``vendedor``
======  ==========================================  ==========================

Na versão anterior isso era uma cadeia de ``if/elif`` dentro de uma função só.
Cada nova forma exigia editar a função, e a ordem dos testes importava de forma
implícita (uma lista ``"L004,L011"`` começa com ``L``, então tinha de ser testada
antes da forma de loja única).

Agora cada forma é uma classe com duas responsabilidades explícitas:

- ``reconhece(escopo)`` — "esta forma é minha?";
- ``resolver(dados, escopo)`` — "então devolva as lojas e o tipo do recorte".

O catálogo ``RESOLVEDORES`` define a ordem de precedência de forma **visível**,
e ``resolver_escopo`` apenas percorre a lista. Adicionar uma forma nova é
adicionar uma classe e registrá-la: nenhuma classe existente muda.

Isso é polimorfismo de verdade, não herança para agrupar arquivos: quem chama
executa ``resolvedor.resolver(...)`` sem saber qual das classes vai responder.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Final

import pandas as pd

from app.data.loader import DadosAurora
from app.erros import EscopoInvalido


class ResolvedorDeEscopo(ABC):
    """Contrato comum das formas de escopo.

    ``tipo`` é o valor que aparece em ``Perfil.tipo_escopo`` e no payload
    (``escopo.tipo``): ``rede``, ``regional``, ``lojas``, ``loja`` ou
    ``vendedor``.
    """

    tipo: str

    @abstractmethod
    def reconhece(self, escopo: str) -> bool:
        """Diz se este resolvedor sabe tratar o texto recebido."""

    @abstractmethod
    def resolver(
        self, dados: DadosAurora, escopo: str
    ) -> tuple[tuple[str, ...], str]:
        """Devolve ``(lojas, tipo)``; levanta ``EscopoInvalido`` se não fechar."""


class EscopoRede(ResolvedorDeEscopo):
    """``rede``: todas as lojas do cadastro."""

    tipo = "rede"

    def reconhece(self, escopo: str) -> bool:
        return escopo == "rede"

    def resolver(
        self, dados: DadosAurora, escopo: str
    ) -> tuple[tuple[str, ...], str]:
        # Ordenado para o payload ser estável entre execuções.
        return tuple(sorted(dados.lojas["loja_id"])), self.tipo


class EscopoRegional(ResolvedorDeEscopo):
    """``R1``: todas as lojas daquela regional."""

    tipo = "regional"

    def reconhece(self, escopo: str) -> bool:
        return len(escopo) > 1 and escopo[0] == "R" and escopo[1:].isdigit()

    def resolver(
        self, dados: DadosAurora, escopo: str
    ) -> tuple[tuple[str, ...], str]:
        lojas = dados.lojas.loc[dados.lojas["regional_id"] == escopo, "loja_id"]
        if lojas.empty:
            raise EscopoInvalido(f"regional sem lojas cadastradas: {escopo}")
        return tuple(sorted(lojas)), self.tipo


class EscopoListaDeLojas(ResolvedorDeEscopo):
    """``L004,L011,L017``: lista explícita (o caso dos franqueados)."""

    tipo = "lojas"

    def reconhece(self, escopo: str) -> bool:
        return "," in escopo

    def resolver(
        self, dados: DadosAurora, escopo: str
    ) -> tuple[tuple[str, ...], str]:
        lojas = tuple(item.strip() for item in escopo.split(",") if item.strip())
        if not lojas:
            raise EscopoInvalido(f"escopo {escopo!r} não contém nenhuma loja")
        _validar_lojas(dados, lojas, escopo)
        return lojas, self.tipo


class EscopoLoja(ResolvedorDeEscopo):
    """``L004``: uma loja (o caso do gerente)."""

    tipo = "loja"

    def reconhece(self, escopo: str) -> bool:
        return len(escopo) > 1 and escopo[0] == "L"

    def resolver(
        self, dados: DadosAurora, escopo: str
    ) -> tuple[tuple[str, ...], str]:
        _validar_lojas(dados, (escopo,), escopo)
        return (escopo,), self.tipo


class EscopoVendedor(ResolvedorDeEscopo):
    """``C0031``: o próprio vendedor.

    O recorte devolvido é a loja onde a pessoa trabalha, porque as comparações de
    semana e domingo são consultadas por loja. O que limita a visão **não** é essa
    tupla: é o filtro por ``vendedor_id`` que ``paineis`` aplica quando o perfil é
    de visão própria. Assim a pessoa vê os próprios números, nunca os do time.

    Falha fechado em dois casos: vendedor fora do cadastro e vendedor desligado
    da rede (que continua na lista, mas não deve receber número).
    """

    tipo = "vendedor"

    def reconhece(self, escopo: str) -> bool:
        return len(escopo) > 1 and escopo[0] == "C"

    def resolver(
        self, dados: DadosAurora, escopo: str
    ) -> tuple[tuple[str, ...], str]:
        pessoa = dados.vendedores[dados.vendedores["vendedor_id"] == escopo]
        if pessoa.empty:
            raise EscopoInvalido(f"vendedor não encontrado no cadastro: {escopo}")

        linha = pessoa.iloc[0]
        if not pd.isna(linha["data_desligamento"]):
            raise EscopoInvalido(f"vendedor desligado da rede: {escopo}")

        return (str(linha["loja_id"]),), self.tipo


# Ordem de precedência. A lista vem antes da loja única porque "L004,L011"
# também começa com "L".
RESOLVEDORES: Final[tuple[ResolvedorDeEscopo, ...]] = (
    EscopoRede(),
    EscopoRegional(),
    EscopoListaDeLojas(),
    EscopoLoja(),
    EscopoVendedor(),
)


def resolver_escopo(
    dados: DadosAurora, escopo: str
) -> tuple[tuple[str, ...], str]:
    """Encontra o resolvedor do escopo e devolve ``(lojas, tipo)``.

    Percorre o catálogo e delega ao primeiro que reconhece o texto. Se nenhum
    reconhece, falha fechado: sem escopo válido não existe recorte, e servir
    "todas as lojas" por omissão seria vazamento de dados.
    """
    for resolvedor in RESOLVEDORES:
        if resolvedor.reconhece(escopo):
            return resolvedor.resolver(dados, escopo)
    raise EscopoInvalido(f"escopo não reconhecido: {escopo!r}")


def _validar_lojas(
    dados: DadosAurora, lojas: tuple[str, ...], escopo: str
) -> None:
    """Falha fechado se o escopo apontar para loja fora do cadastro.

    Função de módulo (e não método da base) porque é comportamento compartilhado
    por duas classes, não um passo variável do algoritmo — composição evita uma
    herança que existiria só para reutilizar três linhas.
    """
    existentes = set(dados.lojas["loja_id"])
    invalidas = [loja for loja in lojas if loja not in existentes]
    if invalidas:
        raise EscopoInvalido(
            f"escopo {escopo!r} aponta loja(s) inexistente(s): {invalidas}"
        )
