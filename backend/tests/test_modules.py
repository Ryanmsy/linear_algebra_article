import json
from collections.abc import Callable
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.models import ModuleId
from app.repository import ContentError, ModuleRepository


@pytest.mark.parametrize("module_id", list(ModuleId))
def test_each_module_endpoint_returns_its_payload(client: TestClient, module_id: ModuleId) -> None:
    response = client.get(f"/api/modules/{module_id.value}")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == module_id.value
    assert set(body) == {"id", "title", "strang_definition", "analogy", "application"}


def test_list_modules_follows_roadmap_order(client: TestClient) -> None:
    response = client.get("/api/modules")
    assert response.status_code == 200
    assert [module["id"] for module in response.json()] == [m.value for m in ModuleId]


def test_unknown_module_is_rejected(client: TestClient) -> None:
    assert client.get("/api/modules/not-a-module").status_code == 422


def test_health(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_cors_allows_configured_origin_only(make_client: Callable[..., TestClient]) -> None:
    client = make_client(allowed_origins="https://site.vercel.app")
    allowed = client.get("/health", headers={"Origin": "https://site.vercel.app"})
    blocked = client.get("/health", headers={"Origin": "https://evil.example"})
    assert allowed.headers.get("access-control-allow-origin") == "https://site.vercel.app"
    assert "access-control-allow-origin" not in blocked.headers


def test_missing_file_fails_at_startup(data_dir: Path) -> None:
    (data_dir / "pca.json").unlink()
    with pytest.raises(ContentError, match="pca.json: file not found"):
        ModuleRepository.from_directory(data_dir)


def test_unknown_key_fails_at_startup(data_dir: Path) -> None:
    path = data_dir / "svd.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["analogy"]["targt_frame"] = "typo"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ContentError, match="svd.json"):
        ModuleRepository.from_directory(data_dir)


def test_mismatched_id_fails_at_startup(data_dir: Path) -> None:
    path = data_dir / "svd.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["id"] = "pca"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ContentError, match="expected 'svd'"):
        ModuleRepository.from_directory(data_dir)
