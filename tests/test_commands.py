import pytest

from todo import commands


def empty_state():
    return {"next_id": 1, "todos": []}


def test_add_assigns_next_id_and_appends():
    state = empty_state()

    new_state, todo = commands.add_todo(state, text="ship report", priority="high")

    assert todo == {"id": 1, "text": "ship report", "done": False, "priority": "high"}
    assert new_state["next_id"] == 2
    assert new_state["todos"] == [todo]


def test_add_increments_next_id_across_calls():
    state = empty_state()
    state, _ = commands.add_todo(state, text="a", priority="med")
    state, second = commands.add_todo(state, text="b", priority="low")

    assert second["id"] == 2
    assert state["next_id"] == 3


def test_add_defaults_priority_to_med():
    state = empty_state()

    _, todo = commands.add_todo(state, text="no priority given")

    assert todo["priority"] == "med"


def test_add_rejects_empty_text():
    with pytest.raises(ValueError, match="text cannot be empty"):
        commands.add_todo(empty_state(), text="", priority="med")


def test_add_rejects_whitespace_only_text():
    with pytest.raises(ValueError, match="text cannot be empty"):
        commands.add_todo(empty_state(), text="   ", priority="med")
