import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clean_excalidraw import DenylistViolation, clean_scene  # noqa: E402


def make_element(element_id: str, **overrides: object) -> dict[str, object]:
    return {"id": element_id, "type": "rectangle", "isDeleted": False, **overrides}


def element_ids(scene: dict) -> set[str]:
    return {element["id"] for element in scene["elements"]}


def test_soft_deleted_elements_are_removed() -> None:
    scene = {
        "elements": [
            make_element("keep"),
            make_element("secret", type="text", text="hidden note", isDeleted=True),
        ]
    }
    cleaned = clean_scene(scene)
    assert element_ids(cleaned) == {"keep"}
    assert "hidden note" not in json.dumps(cleaned)


def test_private_frame_and_its_children_are_removed() -> None:
    scene = {
        "elements": [
            make_element("frame-1", type="frame", name="Private"),
            make_element("child", frameId="frame-1"),
            make_element("public"),
        ]
    }
    assert element_ids(clean_scene(scene)) == {"public"}


def test_bound_text_follows_its_removed_container() -> None:
    scene = {
        "elements": [
            make_element("box", isDeleted=True),
            make_element("label", type="text", text="x", containerId="box"),
        ]
    }
    assert element_ids(clean_scene(scene)) == set()


def test_dangling_references_are_scrubbed() -> None:
    scene = {
        "elements": [
            make_element("gone", isDeleted=True),
            make_element("box", boundElements=[{"id": "gone", "type": "arrow"}]),
            make_element(
                "arrow",
                type="arrow",
                startBinding={"elementId": "gone"},
                endBinding={"elementId": "box"},
            ),
        ]
    }
    elements = {element["id"]: element for element in clean_scene(scene)["elements"]}
    assert elements["box"]["boundElements"] == []
    assert elements["arrow"]["startBinding"] is None
    assert elements["arrow"]["endBinding"] == {"elementId": "box"}


def test_visible_denylisted_term_blocks_output() -> None:
    scene = {"elements": [make_element("note", type="text", text="My SECRET plan")]}
    with pytest.raises(DenylistViolation):
        clean_scene(scene, denylist=["secret"])


def test_denylisted_term_only_in_deleted_element_passes() -> None:
    scene = {
        "elements": [
            make_element("note", type="text", text="secret", isDeleted=True),
            make_element("ok", type="text", text="eigenvector"),
        ]
    }
    assert element_ids(clean_scene(scene, denylist=["secret"])) == {"ok"}
