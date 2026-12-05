import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.models import ModuleId


def sample_payload(module_id: ModuleId) -> dict[str, Any]:
    def tier(name: str) -> dict[str, Any]:
        return {"text": f"{name} for {module_id.value}", "target_frame": f"{module_id}-{name}"}

    return {
        "id": module_id.value,
        "title": module_id.value.replace("-", " ").title(),
        "strang_definition": tier("strang"),
        "analogy": tier("analogy"),
        "application": tier("application"),
    }


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    """A complete, valid content directory (one JSON file per ModuleId)."""
    for module_id in ModuleId:
        (tmp_path / f"{module_id.value}.json").write_text(
            json.dumps(sample_payload(module_id)), encoding="utf-8"
        )
    return tmp_path


@pytest.fixture
def make_client(data_dir: Path) -> Callable[..., TestClient]:
    def factory(**settings_overrides: Any) -> TestClient:
        settings = Settings(data_dir=data_dir, **settings_overrides)
        return TestClient(create_app(settings))

    return factory


@pytest.fixture
def client(make_client: Callable[..., TestClient]) -> TestClient:
    return make_client()
