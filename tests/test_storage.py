from pathlib import Path

import pytest

from todo import storage


def test_load_returns_empty_state_when_file_missing(tmp_path, monkeypatch):
    missing = tmp_path / "todos.json"
    monkeypatch.setattr(storage, "DEFAULT_PATH", missing)

    state = storage.load()

    assert state == {"next_id": 1, "todos": []}
    assert not missing.exists()  # load() does not create the file
