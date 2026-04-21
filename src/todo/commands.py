"""Pure-logic operations over todo state dicts.

No I/O here. Each function takes a state dict and returns the new state
(plus any data the caller needs, such as the newly-added todo).
"""
from __future__ import annotations

from copy import deepcopy

Priority = str  # one of "low" | "med" | "high"
VALID_PRIORITIES = ("low", "med", "high")


def add_todo(state: dict, *, text: str, priority: Priority = "med") -> tuple[dict, dict]:
    if not text or not text.strip():
        raise ValueError("text cannot be empty")
    new_state = deepcopy(state)
    todo = {
        "id": new_state["next_id"],
        "text": text,
        "done": False,
        "priority": priority,
    }
    new_state["next_id"] += 1
    new_state["todos"].append(todo)
    return new_state, todo


def filter_todos(
    state: dict,
    *,
    status: str = "open",   # "open" | "done"
    priority: Priority | None = None,
) -> list[dict]:
    """Return todos matching the given filters. Does NOT mutate state."""
    want_done = status == "done"
    result = [t for t in state["todos"] if t["done"] == want_done]
    if priority is not None:
        result = [t for t in result if t["priority"] == priority]
    return result


def _todos_by_id(state: dict) -> dict[int, dict]:
    return {t["id"]: t for t in state["todos"]}


def _require_ids_exist(state: dict, ids: list[int]) -> None:
    existing = _todos_by_id(state)
    for i in ids:
        if i not in existing:
            raise KeyError(f"no todo with id {i}")


def mark_done(state: dict, *, ids: list[int]) -> tuple[dict, list[dict]]:
    _require_ids_exist(state, ids)
    new_state = deepcopy(state)
    by_id = _todos_by_id(new_state)
    touched = []
    for i in ids:
        todo = by_id[i]
        todo["done"] = True
        touched.append(todo)
    return new_state, touched


def remove(state: dict, *, ids: list[int]) -> tuple[dict, list[dict]]:
    _require_ids_exist(state, ids)
    new_state = deepcopy(state)
    by_id = _todos_by_id(new_state)
    removed = [by_id[i] for i in ids]
    ids_set = set(ids)
    new_state["todos"] = [t for t in new_state["todos"] if t["id"] not in ids_set]
    return new_state, removed


def edit(
    state: dict,
    *,
    id: int,
    text: str | None = None,
    priority: Priority | None = None,
) -> tuple[dict, dict]:
    if text is None and priority is None:
        raise ValueError("edit requires --text or --priority")
    if text is not None and (not text or not text.strip()):
        raise ValueError("text cannot be empty")
    _require_ids_exist(state, [id])
    new_state = deepcopy(state)
    todo = _todos_by_id(new_state)[id]
    if text is not None:
        todo["text"] = text
    if priority is not None:
        todo["priority"] = priority
    return new_state, todo
