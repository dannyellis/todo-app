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
