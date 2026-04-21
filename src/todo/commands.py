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
