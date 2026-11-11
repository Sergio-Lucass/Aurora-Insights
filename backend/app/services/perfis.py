"""Resolução de perfil e escopo de acesso.

O frontend escolhe apenas o identificador do perfil. Quem decide o que aquele
perfil pode ver é o servidor: o ``escopo`` é lido de ``usuarios.csv``, conforme o
dicionário de dados do desafio.

A demo expõe quatro perfis fixos (``marcos``, ``patricia``, ``diego`` e
``bianca``). O mapa de identificadores é fixo, mas o escopo não é duplicado no
código: ele vem do CSV. Assim, se o cadastro mudar, a API acompanha sem editar
duas fontes de verdade.

A conversão de ``escopo`` em lista de lojas **não** acontece mais aqui: cada
forma de escopo é uma classe em ``app/services/escopos.py`` (polimorfismo). Este
módulo só orquestra: acha o usuário, delega o escopo e monta o ``Perfil``.

Encapsulamento
--------------
``Perfil`` é imutável (``frozen``) e expõe ``como_dicionario()``. Quem precisa da
representação pública do perfil — a rota ``/api/profiles`` e o payload do
dashboard — pede ao próprio objeto, em vez de cada um repetir a lista de campos.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import pandas as pd

from app.data.loader import DadosAurora

# Reexportados de propósito: `app.services.perfis` continua sendo a porta de
# entrada pública dos erros de perfil (as rotas e os testes importam daqui).
from app.erros import EscopoInvalido, PerfilDesconhecido
from app.services.escopos import resolver_escopo

__all__ = [
    "PERFIS_DA_DEMO",
    "EscopoInvalido",
    "Perfil",
    "PerfilDesconhecido",
    "listar_perfis",
    "resolver_perfil",
]

# Identificador usado na URL -> usuario_id em usuarios.csv.
# A lista é fechada porque a demo tem quatro pessoas; qualquer outro
# identificador é recusado antes de calcular qualquer número.
#
# `bianca` é a visão do próprio vendedor: o briefing do Desafio 2 pede que o
# vendedor saiba quanto falta para a meta e que não veja a comissão do colega.
PERFIS_DA_DEMO: Final[tuple[tuple[str, str], ...]] = (
    ("marcos", "U0001"),
    ("patricia", "U0003"),
    ("diego", "U0075"),
    ("bianca", "U0076"),
)


@dataclass(frozen=True)
class Perfil:
    """Perfil autorizado e o recorte de lojas que ele pode ver."""

    identificador: str
    usuario_id: str
    nome: str
    papel: str
    escopo: str
    tipo_escopo: str  # "rede", "regional", "lojas", "loja" ou "vendedor"
    lojas: tuple[str, ...]
    vendedor_id: str | None

    @property
    def visao_propria(self) -> bool:
        """A pessoa está olhando para os próprios números, não para os de outros.

        Existe como propriedade para que os módulos de apresentação não comparem
        texto de ``tipo_escopo``. É a diferença que decide três coisas no painel:
        não há ranking de colegas, o alerta é sobre a própria meta e a comissão é
        a sua.
        """
        return self.tipo_escopo == "vendedor"

    def como_dicionario(self) -> dict[str, str | None]:
        """Representação pública do perfil (o que pode sair na resposta HTTP).

        Existe para não haver duas listas de campos: a rota ``/api/profiles`` e o
        payload do dashboard usam esta mesma função. Se um campo novo entrar no
        perfil, ele aparece nos dois lugares sem edição extra.
        """
        return {
            "identificador": self.identificador,
            "usuario_id": self.usuario_id,
            "nome": self.nome,
            "papel": self.papel,
            "escopo": self.escopo,
            # O cliente precisa saber o *tipo* do escopo para rotular a tela:
            # "C0031" sozinho não diz nada a quem lê o cabeçalho do chat.
            "escopo_tipo": self.tipo_escopo,
            "vendedor_id": self.vendedor_id,
        }


def listar_perfis(dados: DadosAurora) -> list[Perfil]:
    """Resolve os perfis da demo, na ordem em que aparecem na URL."""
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
        # Isso só acontece se a base for trocada por outra sem os perfis da demo.
        raise EscopoInvalido(f"usuário {usuario_id} não encontrado em usuarios.csv")

    linha = cadastro.iloc[0]
    escopo = str(linha["escopo"])

    # Despacho polimórfico: a classe certa decide como o escopo vira lojas.
    # Nenhum `if` sobre o formato do escopo vive mais neste módulo.
    lojas, tipo_escopo = resolver_escopo(dados, escopo)

    # `vendedor_id` só existe para quem também vende (o gerente Diego e a
    # vendedora Bianca, por exemplo). É usado exclusivamente para mostrar a
    # comissão do próprio perfil e, na visão própria, para recortar as vendas.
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
