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


def sample_state():
    return {
        "next_id": 5,
        "todos": [
            {"id": 1, "text": "a", "done": False, "priority": "high"},
            {"id": 2, "text": "b", "done": True,  "priority": "med"},
            {"id": 3, "text": "c", "done": False, "priority": "low"},
            {"id": 4, "text": "d", "done": True,  "priority": "high"},
        ],
    }


def test_filter_default_is_open_only():
    todos = commands.filter_todos(sample_state())
    assert [t["id"] for t in todos] == [1, 3]


def test_filter_open_explicit():
    todos = commands.filter_todos(sample_state(), status="open")
    assert [t["id"] for t in todos] == [1, 3]


def test_filter_done_only():
    todos = commands.filter_todos(sample_state(), status="done")
    assert [t["id"] for t in todos] == [2, 4]


def test_filter_by_priority_defaults_to_open():
    todos = commands.filter_todos(sample_state(), priority="high")
    assert [t["id"] for t in todos] == [1]


def test_filter_done_and_priority_combined():
    todos = commands.filter_todos(sample_state(), status="done", priority="high")
    assert [t["id"] for t in todos] == [4]


def test_filter_empty_state():
    todos = commands.filter_todos({"next_id": 1, "todos": []})
    assert todos == []


def test_mark_done_marks_todos_by_id():
    state = sample_state()

    new_state, marked = commands.mark_done(state, ids=[1, 3])

    assert [t["id"] for t in marked] == [1, 3]
    new_ids_done = {t["id"]: t["done"] for t in new_state["todos"]}
    assert new_ids_done == {1: True, 2: True, 3: True, 4: True}


def test_mark_done_already_done_is_silent_noop():
    state = sample_state()

    new_state, marked = commands.mark_done(state, ids=[2])

    assert [t["id"] for t in marked] == [2]
    assert [t for t in new_state["todos"] if t["id"] == 2][0]["done"] is True


def test_mark_done_unknown_id_raises_and_does_not_mutate():
    state = sample_state()
    original = {t["id"]: t["done"] for t in state["todos"]}

    with pytest.raises(KeyError, match="no todo with id 99"):
        commands.mark_done(state, ids=[1, 99])

    assert {t["id"]: t["done"] for t in state["todos"]} == original


def test_mark_done_validates_all_ids_before_mutating():
    state = sample_state()

    with pytest.raises(KeyError, match="no todo with id 99"):
        commands.mark_done(state, ids=[99, 1])


def test_remove_deletes_todos_by_id():
    state = sample_state()

    new_state, removed = commands.remove(state, ids=[2, 4])

    assert [t["id"] for t in removed] == [2, 4]
    assert [t["id"] for t in new_state["todos"]] == [1, 3]


def test_remove_unknown_id_raises_and_does_not_mutate():
    state = sample_state()
    original_ids = [t["id"] for t in state["todos"]]

    with pytest.raises(KeyError, match="no todo with id 99"):
        commands.remove(state, ids=[1, 99])

    assert [t["id"] for t in state["todos"]] == original_ids


def test_remove_preserves_next_id():
    state = sample_state()

    new_state, _ = commands.remove(state, ids=[1, 2, 3, 4])

    assert new_state["next_id"] == 5
    assert new_state["todos"] == []


def test_edit_updates_text_only():
    state = sample_state()

    new_state, updated = commands.edit(state, id=1, text="new text")

    assert updated["text"] == "new text"
    assert updated["priority"] == "high"  # unchanged


def test_edit_updates_priority_only():
    state = sample_state()

    new_state, updated = commands.edit(state, id=1, priority="low")

    assert updated["priority"] == "low"
    assert updated["text"] == "a"  # unchanged


def test_edit_updates_both():
    state = sample_state()

    _, updated = commands.edit(state, id=3, text="x", priority="high")

    assert updated["text"] == "x"
    assert updated["priority"] == "high"


def test_edit_requires_at_least_one_change():
    with pytest.raises(ValueError, match="edit requires --text or --priority"):
        commands.edit(sample_state(), id=1)


def test_edit_rejects_empty_text():
    with pytest.raises(ValueError, match="text cannot be empty"):
        commands.edit(sample_state(), id=1, text="")


def test_edit_unknown_id_raises():
    with pytest.raises(KeyError, match="no todo with id 99"):
        commands.edit(sample_state(), id=99, text="x")


def test_edit_does_not_mutate_original_state():
    state = sample_state()
    original_text = state["todos"][0]["text"]

    commands.edit(state, id=1, text="changed")

    assert state["todos"][0]["text"] == original_text
