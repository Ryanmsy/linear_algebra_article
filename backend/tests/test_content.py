"""Integration test: the real content files in data/ must load and be well-formed."""

import re

import pytest

from app.config import DEFAULT_DATA_DIR
from app.models import ModuleId, ModulePayload
from app.repository import ModuleRepository

TIER_NAMES = ("strang_definition", "analogy", "application")
FRAME_SUFFIX = {"strang_definition": "strang", "analogy": "analogy", "application": "application"}


@pytest.fixture(scope="module")
def repository() -> ModuleRepository:
    return ModuleRepository.from_directory(DEFAULT_DATA_DIR)


@pytest.mark.parametrize("module_id", list(ModuleId))
def test_target_frames_follow_naming_convention(
    repository: ModuleRepository, module_id: ModuleId
) -> None:
    payload: ModulePayload = repository.get(module_id)
    for tier_name in TIER_NAMES:
        tier = getattr(payload, tier_name)
        assert tier.target_frame == f"{module_id.value}-{FRAME_SUFFIX[tier_name]}"


@pytest.mark.parametrize("module_id", list(ModuleId))
def test_math_delimiters_are_balanced(repository: ModuleRepository, module_id: ModuleId) -> None:
    """An odd number of '$' means a formula will render as raw text (or swallow a paragraph)."""
    payload = repository.get(module_id)
    for tier_name in TIER_NAMES:
        text = getattr(payload, tier_name).text
        without_display_math = re.sub(r"\$\$.*?\$\$", "", text, flags=re.DOTALL)
        assert without_display_math.count("$") % 2 == 0, f"{module_id}.{tier_name}"
