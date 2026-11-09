"""Health check da API.

Confirma que o processo subiu e que a base da Aurora foi carregada no startup.
O relatório completo de validação fica disponível em `python -m
app.data.validation`; aqui vai apenas o resumo e o hash da base, para rastrear
qual conjunto de arquivos está em uso.
"""

from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.config import settings

router = APIRouter(prefix="/api", tags=["health"])


class ValidationSummary(BaseModel):
    errors: int
    warnings: int
    notes: int


class HealthResponse(BaseModel):
    status: str
    as_of_date: str
    data_cutoff: str
    data_dir_found: bool
    data_loaded: bool
    data_hash: str | None
    row_counts: dict[str, int]
    validation: ValidationSummary | None


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    data = getattr(request.app.state, "aurora", None)
    report = getattr(request.app.state, "validation", None)

    return HealthResponse(
        status="ok" if data is not None else "degraded",
        as_of_date=settings.as_of_date.isoformat(),
        data_cutoff=settings.data_cutoff.isoformat(),
        data_dir_found=settings.data_dir.is_dir(),
        data_loaded=data is not None,
        data_hash=data.content_hash if data is not None else None,
        row_counts=report.row_counts if report is not None else {},
        validation=ValidationSummary(**report.summary()) if report is not None else None,
    )
