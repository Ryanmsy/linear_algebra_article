"""Produce a publish-safe copy of an Excalidraw scene.

Why this exists:
    Excalidraw "soft-deletes" elements: deleting a shape on the canvas only sets
    ``isDeleted: true`` and the original text stays in the JSON. Anything placed in
    ``frontend/public`` is downloadable by every visitor, so we must strip those
    tombstones (and anything the author marks as private) before publishing.

Pipeline (each step is a small pure function, so it is easy to unit-test):
    1. drop soft-deleted elements
    2. drop frames named "private" and everything inside them
    3. cascade: drop text bound to removed containers
    4. scrub dangling references (boundElements, arrow bindings, frameId)
    5. keep only referenced binary files and a minimal appState
    6. fail-safe: refuse to write if any deny-listed term survives

Usage:
    python tools/clean_excalidraw.py design/math_v1.excalidraw \
        frontend/public/assets/roadmap.excalidraw --denylist design/denylist.txt
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

Element = dict[str, Any]
Scene = dict[str, Any]

PRIVATE_FRAME_NAME = "private"
APP_STATE_KEYS_TO_KEEP = ("viewBackgroundColor", "gridSize", "gridStep")


class DenylistViolation(Exception):
    """Raised when a forbidden term is still present in the cleaned scene."""


def drop_soft_deleted(elements: list[Element]) -> list[Element]:
    return [element for element in elements if not element.get("isDeleted", False)]


def drop_private_frames(elements: list[Element]) -> list[Element]:
    private_frame_ids = {
        element["id"]
        for element in elements
        if element.get("type") in {"frame", "magicframe"}
        and (element.get("name") or "").strip().lower() == PRIVATE_FRAME_NAME
    }
    return [
        element
        for element in elements
        if element["id"] not in private_frame_ids
        and element.get("frameId") not in private_frame_ids
    ]


def drop_orphaned_bound_text(elements: list[Element]) -> list[Element]:
    """Remove text whose container (e.g. a rectangle label's box) no longer exists."""
    remaining_ids = {element["id"] for element in elements}
    return [
        element
        for element in elements
        if element.get("containerId") is None or element["containerId"] in remaining_ids
    ]


def scrub_dangling_references(elements: list[Element]) -> list[Element]:
    """Remove pointers to elements that were dropped, so Excalidraw loads cleanly."""
    remaining_ids = {element["id"] for element in elements}
    scrubbed: list[Element] = []
    for element in elements:
        cleaned = dict(element)
        if cleaned.get("boundElements"):
            cleaned["boundElements"] = [
                bound for bound in cleaned["boundElements"] if bound.get("id") in remaining_ids
            ]
        for binding_key in ("startBinding", "endBinding"):
            binding = cleaned.get(binding_key)
            if binding and binding.get("elementId") not in remaining_ids:
                cleaned[binding_key] = None
        if cleaned.get("frameId") and cleaned["frameId"] not in remaining_ids:
            cleaned["frameId"] = None
        scrubbed.append(cleaned)
    return scrubbed


def keep_referenced_files(files: dict[str, Any], elements: Iterable[Element]) -> dict[str, Any]:
    referenced_file_ids = {element.get("fileId") for element in elements if element.get("fileId")}
    return {file_id: data for file_id, data in files.items() if file_id in referenced_file_ids}


def find_denylisted_terms(serialized_scene: str, denylist: Iterable[str]) -> list[str]:
    haystack = serialized_scene.lower()
    return [term for term in denylist if term and term.lower() in haystack]


def clean_scene(scene: Scene, denylist: Iterable[str] = ()) -> Scene:
    elements: list[Element] = scene.get("elements", [])
    elements = drop_soft_deleted(elements)
    elements = drop_private_frames(elements)
    elements = drop_orphaned_bound_text(elements)
    elements = scrub_dangling_references(elements)

    app_state = scene.get("appState", {})
    cleaned: Scene = {
        "type": scene.get("type", "excalidraw"),
        "version": scene.get("version", 2),
        "source": scene.get("source", "https://excalidraw.com"),
        "elements": elements,
        "appState": {key: app_state[key] for key in APP_STATE_KEYS_TO_KEEP if key in app_state},
        "files": keep_referenced_files(scene.get("files", {}), elements),
    }

    violations = find_denylisted_terms(json.dumps(cleaned), denylist)
    if violations:
        raise DenylistViolation(
            f"{len(violations)} deny-listed term(s) still present in visible elements. "
            "Delete them on the canvas or move them into a frame named 'private'."
        )
    return cleaned


def load_denylist(path: Path | None) -> list[str]:
    if path is None or not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--denylist", type=Path, default=None)
    args = parser.parse_args(argv)

    denylist = load_denylist(args.denylist)
    if not denylist:
        print("WARNING: no deny-list loaded; only structural cleaning applied.", file=sys.stderr)

    scene = json.loads(args.source.read_text(encoding="utf-8"))
    try:
        cleaned = clean_scene(scene, denylist)
    except DenylistViolation as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    args.destination.parent.mkdir(parents=True, exist_ok=True)
    args.destination.write_text(json.dumps(cleaned, ensure_ascii=False), encoding="utf-8")
    removed_count = len(scene.get("elements", [])) - len(cleaned["elements"])
    print(f"Wrote {args.destination} ({len(cleaned['elements'])} elements, {removed_count} removed).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
