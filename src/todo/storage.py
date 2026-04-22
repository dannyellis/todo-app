"""Filesystem I/O for the todo list.

Only this module touches the disk. All other modules operate on plain dicts
with shape ``{"next_id": int, "todos": [ {...}, ... ]}``.
"""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT_PATH: Path = Path.home() / ".todo" / "todos.json"


class CorruptTodoFile(Exception):
    """Raised when the todo JSON file is missing required shape or is invalid."""


def _empty_state() -> dict:
    return {"next_id": 1, "todos": []}


def load(path: Path | None = None) -> dict:
    path = path if path is not None else DEFAULT_PATH
    if not path.exists():
        return _empty_state()
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise CorruptTodoFile(f"{path}: {e}") from e
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("next_id"), int)
        or not isinstance(data.get("todos"), list)
    ):
        raise CorruptTodoFile(f"{path}: unexpected structure")
    return data


def save(state: dict, path: Path | None = None) -> None:
    path = path if path is not None else DEFAULT_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, sort_keys=True)
        f.write("\n")
    tmp.replace(path)
