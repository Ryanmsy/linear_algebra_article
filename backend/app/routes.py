from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.models import ModuleId, ModulePayload, ModuleSummary
from app.repository import ModuleRepository

router = APIRouter(prefix="/api/modules", tags=["modules"])


def get_repository(request: Request) -> ModuleRepository:
    """Dependency provider. Tests can swap it via ``app.dependency_overrides``."""
    repository: ModuleRepository = request.app.state.repository
    return repository


RepositoryDep = Annotated[ModuleRepository, Depends(get_repository)]


@router.get("", response_model=list[ModuleSummary])
def list_modules(repository: RepositoryDep) -> list[ModuleSummary]:
    return repository.list_summaries()


@router.get("/{module_id}", response_model=ModulePayload)
def get_module(module_id: ModuleId, repository: RepositoryDep) -> ModulePayload:
    # Typing the path parameter as the Enum makes FastAPI reject unknown ids with 422
    # and list the 9 valid values in the OpenAPI docs: no manual validation code.
    return repository.get(module_id)
