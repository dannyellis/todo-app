import json

import pytest

from todo import cli, storage


@pytest.fixture
def isolated_todo_file(tmp_path, monkeypatch):
    target = tmp_path / "todos.json"
    monkeypatch.setattr(storage, "DEFAULT_PATH", target)
    return target


def test_cli_add_writes_file_and_prints_added_line(isolated_todo_file, capsys):
    exit_code = cli.main(["add", "ship the report", "--priority", "high"])

    assert exit_code == 0
    out = capsys.readouterr().out
    assert out == "added: 1 ship the report\n"

    data = json.loads(isolated_todo_file.read_text())
    assert data["next_id"] == 2
    assert data["todos"] == [
        {"id": 1, "text": "ship the report", "done": False, "priority": "high"},
    ]


def test_cli_add_default_priority_is_med(isolated_todo_file, capsys):
    exit_code = cli.main(["add", "no priority"])

    assert exit_code == 0
    data = json.loads(isolated_todo_file.read_text())
    assert data["todos"][0]["priority"] == "med"


def test_cli_add_empty_text_exits_2(isolated_todo_file, capsys):
    exit_code = cli.main(["add", ""])

    assert exit_code == 2
    err = capsys.readouterr().err
    assert "text cannot be empty" in err
