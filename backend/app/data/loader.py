"""Carga da base da Aurora em memória.

Os sete CSVs de `dados/desafio-2-dashboards/` são lidos uma única vez, no
startup, e mantidos em memória. A leitura é falha-fechada: arquivo ausente,
coluna inesperada, valor fora do tipo declarado ou chave duplicada interrompem a
inicialização com mensagem que nomeia o arquivo e a coluna.

Todas as colunas são lidas como texto e convertidas explicitamente, para que
nenhuma inferência do pandas transforme um dado inválido em valor plausível.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from app.erros import ErroDeAplicacao

CODIFICACAO = "utf-8"


class ErroDeCarga(ErroDeAplicacao, RuntimeError):
    """A base não pôde ser lida com a estrutura esperada.

    Entra na hierarquia de ``ErroDeAplicacao`` (503, dados indisponíveis) e
    mantém ``RuntimeError`` como base para preservar o contrato anterior.
    """


@dataclass(frozen=True)
class EspecificacaoArquivo:
    """Estrutura esperada de um arquivo da base."""

    nome_arquivo: str
    tabela: str
    colunas: tuple[str, ...]
    chave: tuple[str, ...]
    datas: tuple[str, ...] = ()
    inteiros: tuple[str, ...] = ()
    decimais: tuple[str, ...] = ()
    opcionais: tuple[str, ...] = ()

    @property
    def colunas_texto(self) -> tuple[str, ...]:
        convertido = set(self.datas) | set(self.inteiros) | set(self.decimais)
        return tuple(coluna for coluna in self.colunas if coluna not in convertido)

    @property
    def colunas_obrigatorias(self) -> tuple[str, ...]:
        return tuple(coluna for coluna in self.colunas if coluna not in self.opcionais)


ARQUIVOS_ESPERADOS: tuple[EspecificacaoArquivo, ...] = (
    EspecificacaoArquivo(
        nome_arquivo="lojas.csv",
        tabela="lojas",
        colunas=(
            "loja_id",
            "nome",
            "cidade",
            "uf",
            "regional_id",
            "regional",
            "gerente_regional",
            "franqueado",
            "tipo",
            "gerente_loja",
            "inauguracao",
            "abre_domingo",
        ),
        chave=("loja_id",),
        datas=("inauguracao",),
    ),
    EspecificacaoArquivo(
        nome_arquivo="vendedores.csv",
        tabela="vendedores",
        colunas=(
            "vendedor_id",
            "nome",
            "loja_id",
            "cargo",
            "data_admissao",
            "data_desligamento",
        ),
        chave=("vendedor_id",),
        datas=("data_admissao", "data_desligamento"),
        opcionais=("data_desligamento",),
    ),
    EspecificacaoArquivo(
        nome_arquivo="usuarios.csv",
        tabela="usuarios",
        colunas=("usuario_id", "nome", "papel", "escopo", "vendedor_id", "whatsapp", "email"),
        chave=("usuario_id",),
        opcionais=("vendedor_id",),
    ),
    EspecificacaoArquivo(
        nome_arquivo="vendas_diarias_vendedor.csv",
        tabela="vendas_diarias_vendedor",
        colunas=("data", "loja_id", "vendedor_id", "valor_vendido", "vendas", "pecas", "atendimentos"),
        chave=("data", "vendedor_id"),
        datas=("data",),
        inteiros=("vendas", "pecas", "atendimentos"),
        decimais=("valor_vendido",),
    ),
    EspecificacaoArquivo(
        nome_arquivo="metas_loja.csv",
        tabela="metas_loja",
        colunas=("loja_id", "mes", "meta_valor"),
        chave=("loja_id", "mes"),
        decimais=("meta_valor",),
    ),
    EspecificacaoArquivo(
        nome_arquivo="metas_vendedor.csv",
        tabela="metas_vendedor",
        colunas=("vendedor_id", "loja_id", "mes", "dias_escalados", "meta_valor"),
        chave=("vendedor_id", "mes"),
        inteiros=("dias_escalados",),
        decimais=("meta_valor",),
    ),
    EspecificacaoArquivo(
        nome_arquivo="vendas_loja_ano_anterior.csv",
        tabela="vendas_loja_ano_anterior",
        colunas=("data", "loja_id", "valor_vendido", "vendas", "pecas"),
        chave=("data", "loja_id"),
        datas=("data",),
        inteiros=("vendas", "pecas"),
        decimais=("valor_vendido",),
    ),
)


@dataclass(frozen=True)
class DadosAurora:
    """Base da Aurora já convertida.

    Os DataFrames são tratados como somente leitura: a carga acontece uma vez e
    nenhum serviço os altera.
    """

    lojas: pd.DataFrame
    vendedores: pd.DataFrame
    usuarios: pd.DataFrame
    vendas_diarias_vendedor: pd.DataFrame
    metas_loja: pd.DataFrame
    metas_vendedor: pd.DataFrame
    vendas_loja_ano_anterior: pd.DataFrame
    hash_conteudo: str

    def tabelas(self) -> dict[str, pd.DataFrame]:
        return {
            "lojas": self.lojas,
            "vendedores": self.vendedores,
            "usuarios": self.usuarios,
            "vendas_diarias_vendedor": self.vendas_diarias_vendedor,
            "metas_loja": self.metas_loja,
            "metas_vendedor": self.metas_vendedor,
            "vendas_loja_ano_anterior": self.vendas_loja_ano_anterior,
        }


def carregar_dados_aurora(diretorio_dados: Path) -> DadosAurora:
    """Lê e valida a estrutura dos sete arquivos da base."""
    if not diretorio_dados.is_dir():
        raise ErroDeCarga(f"diretório da base não encontrado: {diretorio_dados}")

    quadros: dict[str, pd.DataFrame] = {}
    resumos: list[str] = []

    for especificacao in ARQUIVOS_ESPERADOS:
        caminho = diretorio_dados / especificacao.nome_arquivo
        if not caminho.is_file():
            raise ErroDeCarga(f"arquivo da base não encontrado: {caminho}")

        resumos.append(hashlib.sha256(caminho.read_bytes()).hexdigest())

        quadro = pd.read_csv(caminho, dtype=str, encoding=CODIFICACAO)
        _verificar_colunas(especificacao, quadro)
        quadro = quadro.apply(
            lambda coluna: coluna.str.strip() if coluna.dtype == object else coluna
        )
        _verificar_chave(especificacao, quadro)
        quadros[especificacao.tabela] = _converter(especificacao, quadro)

    hash_conteudo = hashlib.sha256("".join(resumos).encode(CODIFICACAO)).hexdigest()[:16]

    return DadosAurora(
        lojas=quadros["lojas"],
        vendedores=quadros["vendedores"],
        usuarios=quadros["usuarios"],
        vendas_diarias_vendedor=quadros["vendas_diarias_vendedor"],
        metas_loja=quadros["metas_loja"],
        metas_vendedor=quadros["metas_vendedor"],
        vendas_loja_ano_anterior=quadros["vendas_loja_ano_anterior"],
        hash_conteudo=hash_conteudo,
    )


def _verificar_colunas(especificacao: EspecificacaoArquivo, quadro: pd.DataFrame) -> None:
    faltando = [coluna for coluna in especificacao.colunas if coluna not in quadro.columns]
    inesperadas = [coluna for coluna in quadro.columns if coluna not in especificacao.colunas]
    if faltando or inesperadas:
        parts = []
        if faltando:
            parts.append(f"faltando {', '.join(faltando)}")
        if inesperadas:
            parts.append(f"inesperadas {', '.join(inesperadas)}")
        raise ErroDeCarga(f"{especificacao.nome_arquivo}: colunas divergentes ({'; '.join(parts)})")


def _verificar_chave(especificacao: EspecificacaoArquivo, quadro: pd.DataFrame) -> None:
    duplicadas = int(quadro.duplicated(subset=list(especificacao.chave)).sum())
    if duplicadas:
        chave = ", ".join(especificacao.chave)
        raise ErroDeCarga(f"{especificacao.nome_arquivo}: {duplicadas} chave(s) duplicada(s) em ({chave})")


def _converter(especificacao: EspecificacaoArquivo, quadro: pd.DataFrame) -> pd.DataFrame:
    convertido = quadro.copy()

    for coluna in especificacao.datas:
        try:
            convertido[coluna] = pd.to_datetime(
                convertido[coluna], format="%Y-%m-%d", errors="raise"
            )
        except (TypeError, ValueError) as error:
            raise ErroDeCarga(
                f"{especificacao.nome_arquivo}: coluna '{coluna}' não é data AAAA-MM-DD válida ({error})"
            ) from error

    for coluna in especificacao.inteiros:
        convertido[coluna] = _converter_numero(especificacao, convertido[coluna], coluna, inteiro=True)

    for coluna in especificacao.decimais:
        convertido[coluna] = _converter_numero(especificacao, convertido[coluna], coluna, inteiro=False)

    for coluna in especificacao.colunas_obrigatorias:
        vazios = int(convertido[coluna].isna().sum())
        if vazios:
            raise ErroDeCarga(f"{especificacao.nome_arquivo}: coluna '{coluna}' tem {vazios} valor(es) vazio(s)")

    for coluna in especificacao.inteiros:
        convertido[coluna] = convertido[coluna].astype("int64")

    return convertido


def _converter_numero(especificacao: EspecificacaoArquivo, serie: pd.Series, coluna: str, *, inteiro: bool) -> pd.Series:
    try:
        valores = pd.to_numeric(serie, errors="raise")
    except (TypeError, ValueError) as error:
        raise ErroDeCarga(
            f"{especificacao.nome_arquivo}: coluna '{coluna}' tem valor não numérico ({error})"
        ) from error

    if not inteiro:
        return valores.astype("float64")

    com_valor = valores.dropna()
    if not (com_valor % 1 == 0).all():
        raise ErroDeCarga(f"{especificacao.nome_arquivo}: coluna '{coluna}' deveria conter apenas inteiros")
    return valores.astype("Int64")
