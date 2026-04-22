from pathlib import Path

import pytest

from todo import storage


def test_load_returns_empty_state_when_file_missing(tmp_path, monkeypatch):
    missing = tmp_path / "todos.json"
    monkeypatch.setattr(storage, "DEFAULT_PATH", missing)

    state = storage.load()

    assert state == {"next_id": 1, "todos": []}
    assert not missing.exists()  # load() does not create the file


def test_save_then_load_round_trips(tmp_path, monkeypatch):
    target = tmp_path / "nested" / "todos.json"
    monkeypatch.setattr(storage, "DEFAULT_PATH", target)

    state = {
        "next_id": 3,
        "todos": [
            {"id": 1, "text": "ship report", "done": False, "priority": "high"},
            {"id": 2, "text": "review PR",   "done": True,  "priority": "med"},
        ],
    }

    storage.save(state)

    assert target.exists()
    assert storage.load() == state


def test_save_is_atomic_and_leaves_no_tmp_file(tmp_path, monkeypatch):
    target = tmp_path / "todos.json"
    monkeypatch.setattr(storage, "DEFAULT_PATH", target)

    storage.save({"next_id": 1, "todos": []})

    # After a successful save, only the target file should remain.
    leftovers = [p.name for p in tmp_path.iterdir()]
    assert leftovers == ["todos.json"]


def test_load_raises_on_corrupt_json(tmp_path, monkeypatch):
    target = tmp_path / "todos.json"
    target.write_text("{ not json")
    monkeypatch.setattr(storage, "DEFAULT_PATH", target)

    with pytest.raises(storage.CorruptTodoFile) as excinfo:
        storage.load()

    assert str(target) in str(excinfo.value)


def test_load_raises_on_wrong_shape_json(tmp_path, monkeypatch):
    target = tmp_path / "todos.json"
    target.write_text('{"foo": 1}')
    monkeypatch.setattr(storage, "DEFAULT_PATH", target)

    with pytest.raises(storage.CorruptTodoFile, match="unexpected structure"):
        storage.load()
