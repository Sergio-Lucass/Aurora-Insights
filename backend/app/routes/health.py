"""Health check da API.

Confirma que o processo subiu e expõe a data de referência da demo, sem tocar
nos arquivos de dados (o carregamento da base entra na próxima tarefa).
"""

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import settings

router = APIRouter(prefix="/api", tags=["health"])


class HealthResponse(BaseModel):
    status: str
    as_of_date: str
    data_cutoff: str
    data_dir_found: bool


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        as_of_date=settings.as_of_date.isoformat(),
        data_cutoff=settings.data_cutoff.isoformat(),
        data_dir_found=settings.data_dir.is_dir(),
    )
