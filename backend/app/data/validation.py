"""Validação da base da Aurora.

Três níveis, com consequências diferentes:

- `error`: a base não pode ser usada (referência quebrada, valor impossível,
  contagem fora do contrato ou dado posterior à data da demo). Interrompe o
  startup.
- `warning`: situação inesperada que não impede a demo, mas precisa ser vista.
- `info`: característica conhecida da base, que os payloads vão declarar em
  `meta_info` (dias sem venda, lojas sem base no ano anterior etc.).

Execução direta, para inspeção do relatório:
    python -m app.data.validation
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

import pandas as pd

from app.data.loader import AuroraData, load_aurora_data

Severity = Literal["error", "warning", "info"]

# Contrato da base do desafio. Se algum arquivo for trocado por outro conjunto,
# o startup falha em vez de servir números de uma base diferente.
EXPECTED_ROWS: dict[str, int] = {
    "lojas": 120,
    "vendedores": 1095,
    "usuarios": 1101,
    "vendas_diarias_vendedor": 80136,
    "metas_loja": 480,
    "metas_vendedor": 3750,
    "vendas_loja_ano_anterior": 10262,
}

# Diferença tolerada entre o rateio das metas por vendedor e a meta da loja
# (arredondamento de centavos na geração da base).
META_TOLERANCE = 0.05

MONTH_PATTERN = re.compile(r"^\d{4}-\d{2}$")


class DataValidationError(RuntimeError):
    """A base carregada não passou nas verificações obrigatórias."""


@dataclass(frozen=True)
class Issue:
    severity: Severity
    code: str
    detail: str


@dataclass(frozen=True)
class ValidationReport:
    row_counts: dict[str, int]
    issues: tuple[Issue, ...]

    @property
    def errors(self) -> tuple[Issue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "error")

    @property
    def warnings(self) -> tuple[Issue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "warning")

    @property
    def notes(self) -> tuple[Issue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "info")

    def summary(self) -> dict[str, int]:
        return {
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "notes": len(self.notes),
        }


def validate_aurora_data(
    data: AuroraData, *, as_of_date: date, data_cutoff: date
) -> ValidationReport:
    """Verifica integridade, consistência e características conhecidas da base."""
    issues: list[Issue] = []
    row_counts = {name: len(frame) for name, frame in data.tables().items()}

    issues.extend(_check_row_counts(row_counts))
    issues.extend(_check_references(data))
    issues.extend(_check_month_format(data))
    issues.extend(_check_ranges(data))
    issues.extend(_check_sale_consistency(data))
    issues.extend(_check_goal_split(data))
    issues.extend(_check_employment_window(data))
    issues.extend(_check_chronology(data, as_of_date=as_of_date, data_cutoff=data_cutoff))
    issues.extend(_describe_known_characteristics(data))

    return ValidationReport(row_counts=row_counts, issues=tuple(issues))


def ensure_valid(report: ValidationReport) -> None:
    """Interrompe a execução quando a base tem erro."""
    if not report.errors:
        return

    details = "\n".join(f"- [{issue.code}] {issue.detail}" for issue in report.errors)
    raise DataValidationError(f"a base da Aurora falhou na validação:\n{details}")


def _check_row_counts(row_counts: dict[str, int]) -> list[Issue]:
    issues: list[Issue] = []
    for table, expected in EXPECTED_ROWS.items():
        actual = row_counts.get(table)
        if actual != expected:
            issues.append(
                Issue(
                    "error",
                    "CONTAGEM_INESPERADA",
                    f"{table}: {actual} linhas, esperado {expected}",
                )
            )
    return issues


def _check_references(data: AuroraData) -> list[Issue]:
    checks = (
        ("vendedores", "loja_id", data.lojas, "loja_id"),
        ("vendas_diarias_vendedor", "loja_id", data.lojas, "loja_id"),
        ("vendas_diarias_vendedor", "vendedor_id", data.vendedores, "vendedor_id"),
        ("metas_loja", "loja_id", data.lojas, "loja_id"),
        ("metas_vendedor", "vendedor_id", data.vendedores, "vendedor_id"),
        ("metas_vendedor", "loja_id", data.lojas, "loja_id"),
        ("usuarios", "vendedor_id", data.vendedores, "vendedor_id"),
        ("vendas_loja_ano_anterior", "loja_id", data.lojas, "loja_id"),
    )

    issues: list[Issue] = []
    for table, column, parent, parent_key in checks:
        child = data.tables()[table]
        known = parent[parent_key]
        orphans = int((~child[column].dropna().isin(known)).sum())
        if orphans:
            issues.append(
                Issue(
                    "error",
                    "REFERENCIA_INVALIDA",
                    f"{table}.{column}: {orphans} valor(es) sem correspondência em {parent_key}",
                )
            )
    return issues


def _check_month_format(data: AuroraData) -> list[Issue]:
    issues: list[Issue] = []
    for table in (data.metas_loja, data.metas_vendedor):
        invalid = int((~table["mes"].astype(str).str.match(MONTH_PATTERN)).sum())
        if invalid:
            issues.append(
                Issue("error", "MES_INVALIDO", f"{invalid} valor(es) de 'mes' fora de AAAA-MM")
            )
    return issues


def _check_ranges(data: AuroraData) -> list[Issue]:
    def negative(frame: pd.DataFrame, column: str, label: str) -> Issue | None:
        count = int((frame[column] < 0).sum())
        if not count:
            return None
        return Issue("error", "VALOR_NEGATIVO", f"{label}.{column}: {count} valor(es) negativo(s)")

    targets = (
        (data.vendas_diarias_vendedor, "valor_vendido", "vendas_diarias_vendedor"),
        (data.vendas_diarias_vendedor, "vendas", "vendas_diarias_vendedor"),
        (data.vendas_diarias_vendedor, "pecas", "vendas_diarias_vendedor"),
        (data.vendas_diarias_vendedor, "atendimentos", "vendas_diarias_vendedor"),
        (data.vendas_loja_ano_anterior, "valor_vendido", "vendas_loja_ano_anterior"),
        (data.vendas_loja_ano_anterior, "vendas", "vendas_loja_ano_anterior"),
        (data.vendas_loja_ano_anterior, "pecas", "vendas_loja_ano_anterior"),
    )

    issues = [issue for frame, column, label in targets if (issue := negative(frame, column, label))]

    non_positive_goals = int((data.metas_loja["meta_valor"] <= 0).sum())
    if non_positive_goals:
        issues.append(
            Issue(
                "error",
                "META_INVALIDA",
                f"metas_loja.meta_valor: {non_positive_goals} meta(s) não positiva(s)",
            )
        )

    non_positive_scales = int((data.metas_vendedor["dias_escalados"] <= 0).sum())
    if non_positive_scales:
        issues.append(
            Issue(
                "error",
                "ESCALA_INVALIDA",
                f"metas_vendedor.dias_escalados: {non_positive_scales} valor(es) não positivo(s)",
            )
        )
    return issues


def _check_sale_consistency(data: AuroraData) -> list[Issue]:
    issues: list[Issue] = []
    sales = data.vendas_diarias_vendedor

    more_sales_than_visits = int((sales["vendas"] > sales["atendimentos"]).sum())
    if more_sales_than_visits:
        issues.append(
            Issue(
                "error",
                "VENDAS_MAIOR_QUE_ATENDIMENTOS",
                f"{more_sales_than_visits} dia(s) com vendas acima dos atendimentos",
            )
        )

    fewer_pieces_than_sales = int((sales["pecas"] < sales["vendas"]).sum())
    if fewer_pieces_than_sales:
        issues.append(
            Issue(
                "error",
                "PECAS_MENOR_QUE_VENDAS",
                f"{fewer_pieces_than_sales} dia(s) com peças abaixo das vendas",
            )
        )

    revenue_without_sale = int(
        ((sales["vendas"] == 0) & (sales["valor_vendido"] > 0)).sum()
    )
    if revenue_without_sale:
        issues.append(
            Issue(
                "error",
                "VALOR_SEM_VENDA",
                f"{revenue_without_sale} dia(s) com valor vendido e nenhuma venda",
            )
        )
    return issues


def _check_goal_split(data: AuroraData) -> list[Issue]:
    issues: list[Issue] = []

    seller_totals = (
        data.metas_vendedor.groupby(["loja_id", "mes"], as_index=False)["meta_valor"]
        .sum()
        .rename(columns={"meta_valor": "rateio"})
    )
    comparison = seller_totals.merge(data.metas_loja, on=["loja_id", "mes"], how="outer")
    unmatched = int(comparison["rateio"].isna().sum() + comparison["meta_valor"].isna().sum())
    if unmatched:
        issues.append(
            Issue(
                "error",
                "META_SEM_RATEIO",
                f"{unmatched} loja-mês sem correspondência entre meta da loja e metas de vendedor",
            )
        )

    compared = comparison.dropna(subset=["rateio", "meta_valor"])
    divergent = compared[(compared["rateio"] - compared["meta_valor"]).abs() > META_TOLERANCE]
    if len(divergent):
        sample = ", ".join(
            f"{row.loja_id}/{row.mes} (diferença {row.rateio - row.meta_valor:+.2f})"
            for row in divergent.head(3).itertuples()
        )
        issues.append(
            Issue(
                "error",
                "RATEIO_DIVERGENTE",
                f"{len(divergent)} loja-mês com rateio fora da tolerância de "
                f"R$ {META_TOLERANCE:.2f} — {sample}",
            )
        )
    return issues


def _check_employment_window(data: AuroraData) -> list[Issue]:
    merged = data.vendas_diarias_vendedor.merge(
        data.vendedores[["vendedor_id", "data_admissao", "data_desligamento"]],
        on="vendedor_id",
        how="left",
    )

    before_hiring = int((merged["data"] < merged["data_admissao"]).sum())
    after_dismissal = int(
        (merged["data_desligamento"].notna() & (merged["data"] > merged["data_desligamento"])).sum()
    )

    issues: list[Issue] = []
    if before_hiring:
        issues.append(
            Issue("error", "VENDA_ANTES_DA_ADMISSAO", f"{before_hiring} venda(s) antes da admissão")
        )
    if after_dismissal:
        issues.append(
            Issue("error", "VENDA_APOS_DESLIGAMENTO", f"{after_dismissal} venda(s) após o desligamento")
        )
    return issues


def _check_chronology(
    data: AuroraData, *, as_of_date: date, data_cutoff: date
) -> list[Issue]:
    issues: list[Issue] = []
    last_sale = data.vendas_diarias_vendedor["data"].max().date()
    last_previous_year = data.vendas_loja_ano_anterior["data"].max().date()

    if last_sale > data_cutoff:
        issues.append(
            Issue(
                "error",
                "DADO_POSTERIOR_A_DEMO",
                f"última venda em {last_sale}, depois do corte {data_cutoff}",
            )
        )
    if last_previous_year > data_cutoff:
        issues.append(
            Issue(
                "error",
                "DADO_POSTERIOR_A_DEMO",
                f"base do ano anterior termina em {last_previous_year}, depois do corte {data_cutoff}",
            )
        )
    if data_cutoff >= as_of_date:
        issues.append(
            Issue(
                "error",
                "CORTE_INVALIDO",
                f"o corte dos dados ({data_cutoff}) deveria ser anterior à data da demo ({as_of_date})",
            )
        )
    return issues


def _describe_known_characteristics(data: AuroraData) -> list[Issue]:
    sales = data.vendas_diarias_vendedor
    issues: list[Issue] = []

    first_day = sales["data"].min().date()
    last_day = sales["data"].max().date()
    day_count = int(sales["data"].nunique())
    # Só o mês inteiramente anterior ao último dia com dados está fechado.
    last_complete_month = (last_day.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
    issues.append(
        Issue(
            "info",
            "PERIODO_BASE",
            f"vendas de {first_day} a {last_day} ({day_count} dias); "
            f"último mês completo: {last_complete_month}",
        )
    )

    days_per_store = sales.groupby("loja_id")["data"].nunique()
    distribution = ", ".join(
        f"{count} loja(s) com {days} dias"
        for days, count in days_per_store.value_counts().sort_index(ascending=False).items()
    )
    short_coverage = sorted(
        days_per_store[days_per_store < days_per_store.max()].index.tolist()
    )
    issues.append(
        Issue(
            "info",
            "COBERTURA_LOJA_DIA",
            f"{distribution}; lojas com cobertura menor: {', '.join(short_coverage)}",
        )
    )

    without_sale = int((sales["valor_vendido"] == 0).sum())
    issues.append(
        Issue(
            "info",
            "DIAS_SEM_VENDA",
            f"{without_sale} dia(s) de escala sem venda — contam como dia trabalhado e "
            f"entram na conversão",
        )
    )

    without_visit = int((sales["atendimentos"] == 0).sum())
    issues.append(
        Issue(
            "info",
            "DIAS_SEM_ATENDIMENTO",
            f"{without_visit} dia(s) sem atendimento — conversão indefinida nesses dias",
        )
    )

    managers = data.vendedores.loc[data.vendedores["cargo"] == "gerente", "vendedor_id"]
    managers_without_goal = int((~managers.isin(data.metas_vendedor["vendedor_id"])).sum())
    issues.append(
        Issue(
            "info",
            "GERENTES_SEM_META",
            f"{managers_without_goal} gerente(s) vendem mas não têm meta individual; "
            f"o atingimento da loja inclui as vendas deles",
        )
    )

    stores = set(data.lojas["loja_id"])
    stores_with_previous_year = set(data.vendas_loja_ano_anterior["loja_id"])
    without_previous_year = sorted(stores - stores_with_previous_year)
    issues.append(
        Issue(
            "info",
            "LOJAS_SEM_BASE_ANTERIOR",
            f"{len(without_previous_year)} loja(s) sem base no ano anterior: "
            f"{', '.join(without_previous_year)}",
        )
    )

    previous_year_without_visits = not {"atendimentos"} <= set(
        data.vendas_loja_ano_anterior.columns
    )
    if previous_year_without_visits:
        issues.append(
            Issue(
                "info",
                "ANO_ANTERIOR_SEM_ATENDIMENTOS",
                "a base do ano anterior não tem atendimentos: comparação ano a ano "
                "cobre valor, volume e preço médio, não conversão",
            )
        )

    return issues


def _main() -> int:
    from app.config import settings

    data = load_aurora_data(settings.data_dir)
    report = validate_aurora_data(
        data, as_of_date=settings.as_of_date, data_cutoff=settings.data_cutoff
    )

    print(f"base: {settings.data_dir}")
    print(f"hash: {data.content_hash}")
    for name, count in report.row_counts.items():
        print(f"  {name}: {count} linhas")
    summary = report.summary()
    print(
        f"erros: {summary['errors']} | avisos: {summary['warnings']} | "
        f"observacoes: {summary['notes']}"
    )
    for issue in report.issues:
        print(f"  [{issue.severity}] {issue.code}: {issue.detail}")

    return 1 if report.errors else 0


if __name__ == "__main__":
    raise SystemExit(_main())
