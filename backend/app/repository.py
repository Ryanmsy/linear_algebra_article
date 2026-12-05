"""Data access layer (Repository pattern).

Routes ask the repository for modules and never touch the filesystem directly.
When we later move content to a database, only this file changes.
"""

from pathlib import Path
from typing import Self

from pydantic import ValidationError

from app.models import ModuleId, ModulePayload, ModuleSummary


class ContentError(Exception):
    """A content file is missing or does not match the schema."""


class ModuleRepository:
    def __init__(self, modules: dict[ModuleId, ModulePayload]) -> None:
        self._modules = modules

    @classmethod
    def from_directory(cls, data_dir: Path) -> Self:
        """Load and validate every module eagerly.

        Fail fast: a broken JSON file stops the server at startup (and fails the
        deploy) instead of surfacing as a 500 error for a reader later.
        """
        modules: dict[ModuleId, ModulePayload] = {}
        problems: list[str] = []
        for module_id in ModuleId:
            path = data_dir / f"{module_id.value}.json"
            try:
                payload = ModulePayload.model_validate_json(path.read_text(encoding="utf-8"))
            except FileNotFoundError:
                problems.append(f"{path.name}: file not found")
                continue
            except ValidationError as error:
                problems.append(f"{path.name}: {error}")
                continue
            if payload.id != module_id:
                problems.append(f"{path.name}: id is '{payload.id}', expected '{module_id}'")
                continue
            modules[module_id] = payload
        if problems:
            raise ContentError("Invalid content in " + str(data_dir) + ":\n" + "\n".join(problems))
        return cls(modules)

    def get(self, module_id: ModuleId) -> ModulePayload:
        return self._modules[module_id]

    def list_summaries(self) -> list[ModuleSummary]:
        # Iterate the Enum (not the dict) so output always follows roadmap order.
        return [self._modules[module_id].to_summary() for module_id in ModuleId]
