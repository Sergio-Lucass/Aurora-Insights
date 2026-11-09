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

ENCODING = "utf-8"


class DataLoadError(RuntimeError):
    """A base não pôde ser lida com a estrutura esperada."""


@dataclass(frozen=True)
class FileSpec:
    """Estrutura esperada de um arquivo da base."""

    filename: str
    table: str
    columns: tuple[str, ...]
    key: tuple[str, ...]
    dates: tuple[str, ...] = ()
    integers: tuple[str, ...] = ()
    floats: tuple[str, ...] = ()
    nullable: tuple[str, ...] = ()

    @property
    def text_columns(self) -> tuple[str, ...]:
        converted = set(self.dates) | set(self.integers) | set(self.floats)
        return tuple(column for column in self.columns if column not in converted)

    @property
    def required_columns(self) -> tuple[str, ...]:
        return tuple(column for column in self.columns if column not in self.nullable)


FILE_SPECS: tuple[FileSpec, ...] = (
    FileSpec(
        filename="lojas.csv",
        table="lojas",
        columns=(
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
        key=("loja_id",),
        dates=("inauguracao",),
    ),
    FileSpec(
        filename="vendedores.csv",
        table="vendedores",
        columns=(
            "vendedor_id",
            "nome",
            "loja_id",
            "cargo",
            "data_admissao",
            "data_desligamento",
        ),
        key=("vendedor_id",),
        dates=("data_admissao", "data_desligamento"),
        nullable=("data_desligamento",),
    ),
    FileSpec(
        filename="usuarios.csv",
        table="usuarios",
        columns=("usuario_id", "nome", "papel", "escopo", "vendedor_id", "whatsapp", "email"),
        key=("usuario_id",),
        nullable=("vendedor_id",),
    ),
    FileSpec(
        filename="vendas_diarias_vendedor.csv",
        table="vendas_diarias_vendedor",
        columns=("data", "loja_id", "vendedor_id", "valor_vendido", "vendas", "pecas", "atendimentos"),
        key=("data", "vendedor_id"),
        dates=("data",),
        integers=("vendas", "pecas", "atendimentos"),
        floats=("valor_vendido",),
    ),
    FileSpec(
        filename="metas_loja.csv",
        table="metas_loja",
        columns=("loja_id", "mes", "meta_valor"),
        key=("loja_id", "mes"),
        floats=("meta_valor",),
    ),
    FileSpec(
        filename="metas_vendedor.csv",
        table="metas_vendedor",
        columns=("vendedor_id", "loja_id", "mes", "dias_escalados", "meta_valor"),
        key=("vendedor_id", "mes"),
        integers=("dias_escalados",),
        floats=("meta_valor",),
    ),
    FileSpec(
        filename="vendas_loja_ano_anterior.csv",
        table="vendas_loja_ano_anterior",
        columns=("data", "loja_id", "valor_vendido", "vendas", "pecas"),
        key=("data", "loja_id"),
        dates=("data",),
        integers=("vendas", "pecas"),
        floats=("valor_vendido",),
    ),
)


@dataclass(frozen=True)
class AuroraData:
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
    content_hash: str

    def tables(self) -> dict[str, pd.DataFrame]:
        return {
            "lojas": self.lojas,
            "vendedores": self.vendedores,
            "usuarios": self.usuarios,
            "vendas_diarias_vendedor": self.vendas_diarias_vendedor,
            "metas_loja": self.metas_loja,
            "metas_vendedor": self.metas_vendedor,
            "vendas_loja_ano_anterior": self.vendas_loja_ano_anterior,
        }


def load_aurora_data(data_dir: Path) -> AuroraData:
    """Lê e valida a estrutura dos sete arquivos da base."""
    if not data_dir.is_dir():
        raise DataLoadError(f"diretório da base não encontrado: {data_dir}")

    frames: dict[str, pd.DataFrame] = {}
    digests: list[str] = []

    for spec in FILE_SPECS:
        path = data_dir / spec.filename
        if not path.is_file():
            raise DataLoadError(f"arquivo da base não encontrado: {path}")

        digests.append(hashlib.sha256(path.read_bytes()).hexdigest())

        frame = pd.read_csv(path, dtype=str, encoding=ENCODING)
        _check_columns(spec, frame)
        frame = frame.apply(
            lambda column: column.str.strip() if column.dtype == object else column
        )
        _check_keys(spec, frame)
        frames[spec.table] = _convert(spec, frame)

    content_hash = hashlib.sha256("".join(digests).encode(ENCODING)).hexdigest()[:16]

    return AuroraData(
        lojas=frames["lojas"],
        vendedores=frames["vendedores"],
        usuarios=frames["usuarios"],
        vendas_diarias_vendedor=frames["vendas_diarias_vendedor"],
        metas_loja=frames["metas_loja"],
        metas_vendedor=frames["metas_vendedor"],
        vendas_loja_ano_anterior=frames["vendas_loja_ano_anterior"],
        content_hash=content_hash,
    )


def _check_columns(spec: FileSpec, frame: pd.DataFrame) -> None:
    missing = [column for column in spec.columns if column not in frame.columns]
    unexpected = [column for column in frame.columns if column not in spec.columns]
    if missing or unexpected:
        parts = []
        if missing:
            parts.append(f"faltando {', '.join(missing)}")
        if unexpected:
            parts.append(f"inesperadas {', '.join(unexpected)}")
        raise DataLoadError(f"{spec.filename}: colunas divergentes ({'; '.join(parts)})")


def _check_keys(spec: FileSpec, frame: pd.DataFrame) -> None:
    duplicated = int(frame.duplicated(subset=list(spec.key)).sum())
    if duplicated:
        key = ", ".join(spec.key)
        raise DataLoadError(f"{spec.filename}: {duplicated} chave(s) duplicada(s) em ({key})")


def _convert(spec: FileSpec, frame: pd.DataFrame) -> pd.DataFrame:
    converted = frame.copy()

    for column in spec.dates:
        try:
            converted[column] = pd.to_datetime(
                converted[column], format="%Y-%m-%d", errors="raise"
            )
        except (TypeError, ValueError) as error:
            raise DataLoadError(
                f"{spec.filename}: coluna '{column}' não é data AAAA-MM-DD válida ({error})"
            ) from error

    for column in spec.integers:
        converted[column] = _to_numeric(spec, converted[column], column, integer=True)

    for column in spec.floats:
        converted[column] = _to_numeric(spec, converted[column], column, integer=False)

    for column in spec.required_columns:
        empty = int(converted[column].isna().sum())
        if empty:
            raise DataLoadError(f"{spec.filename}: coluna '{column}' tem {empty} valor(es) vazio(s)")

    for column in spec.integers:
        converted[column] = converted[column].astype("int64")

    return converted


def _to_numeric(spec: FileSpec, series: pd.Series, column: str, *, integer: bool) -> pd.Series:
    try:
        values = pd.to_numeric(series, errors="raise")
    except (TypeError, ValueError) as error:
        raise DataLoadError(
            f"{spec.filename}: coluna '{column}' tem valor não numérico ({error})"
        ) from error

    if not integer:
        return values.astype("float64")

    with_value = values.dropna()
    if not (with_value % 1 == 0).all():
        raise DataLoadError(f"{spec.filename}: coluna '{column}' deveria conter apenas inteiros")
    return values.astype("Int64")
