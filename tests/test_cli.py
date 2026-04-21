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


def _seed(isolated_todo_file, todos, next_id=None):
    state = {
        "next_id": next_id if next_id is not None else max((t["id"] for t in todos), default=0) + 1,
        "todos": todos,
    }
    storage.save(state)


def test_cli_list_shows_open_by_default(isolated_todo_file, capsys):
    _seed(isolated_todo_file, [
        {"id": 1, "text": "open item",  "done": False, "priority": "high"},
        {"id": 2, "text": "done item",  "done": True,  "priority": "med"},
        {"id": 3, "text": "another",    "done": False, "priority": "low"},
    ])

    exit_code = cli.main(["list"])
    out = capsys.readouterr().out

    assert exit_code == 0
    assert "ID" in out and "P" in out and "STATUS" in out and "TEXT" in out
    assert "open item" in out
    assert "another" in out
    assert "done item" not in out


def test_cli_list_done_flag_shows_only_done(isolated_todo_file, capsys):
    _seed(isolated_todo_file, [
        {"id": 1, "text": "open item", "done": False, "priority": "med"},
        {"id": 2, "text": "done item", "done": True,  "priority": "med"},
    ])

    cli.main(["list", "--done"])
    out = capsys.readouterr().out

    assert "done item" in out
    assert "open item" not in out


def test_cli_list_priority_filter(isolated_todo_file, capsys):
    _seed(isolated_todo_file, [
        {"id": 1, "text": "high item", "done": False, "priority": "high"},
        {"id": 2, "text": "low item",  "done": False, "priority": "low"},
    ])

    cli.main(["list", "--priority", "high"])
    out = capsys.readouterr().out

    assert "high item" in out
    assert "low item" not in out


def test_cli_list_empty_prints_no_todos(isolated_todo_file, capsys):
    exit_code = cli.main(["list"])
    out = capsys.readouterr().out

    assert exit_code == 0
    assert out.strip() == "no todos"


def test_cli_list_open_and_done_are_mutually_exclusive(isolated_todo_file, capsys):
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["list", "--open", "--done"])

    assert excinfo.value.code == 2


def test_cli_done_marks_and_prints(isolated_todo_file, capsys):
    _seed(isolated_todo_file, [
        {"id": 1, "text": "a", "done": False, "priority": "med"},
        {"id": 2, "text": "b", "done": False, "priority": "med"},
    ])

    exit_code = cli.main(["done", "1", "2"])
    out = capsys.readouterr().out

    assert exit_code == 0
    assert out == "done: 1 a\ndone: 2 b\n"

    data = json.loads(isolated_todo_file.read_text())
    assert all(t["done"] for t in data["todos"])


def test_cli_done_unknown_id_exits_1_and_does_not_mutate(isolated_todo_file, capsys):
    _seed(isolated_todo_file, [
        {"id": 1, "text": "a", "done": False, "priority": "med"},
    ])

    exit_code = cli.main(["done", "99"])
    err = capsys.readouterr().err

    assert exit_code == 1
    assert "no todo with id 99" in err
    data = json.loads(isolated_todo_file.read_text())
    assert data["todos"][0]["done"] is False


def test_cli_rm_removes_and_prints(isolated_todo_file, capsys):
    _seed(isolated_todo_file, [
        {"id": 1, "text": "a", "done": False, "priority": "med"},
        {"id": 2, "text": "b", "done": False, "priority": "med"},
    ])

    exit_code = cli.main(["rm", "1"])
    out = capsys.readouterr().out

    assert exit_code == 0
    assert out == "removed: 1 a\n"
    data = json.loads(isolated_todo_file.read_text())
    assert [t["id"] for t in data["todos"]] == [2]


def test_cli_rm_unknown_id_exits_1_and_does_not_mutate(isolated_todo_file, capsys):
    _seed(isolated_todo_file, [
        {"id": 1, "text": "a", "done": False, "priority": "med"},
    ])

    exit_code = cli.main(["rm", "99"])
    err = capsys.readouterr().err

    assert exit_code == 1
    assert "no todo with id 99" in err
    data = json.loads(isolated_todo_file.read_text())
    assert len(data["todos"]) == 1


def test_cli_edit_updates_text(isolated_todo_file, capsys):
    _seed(isolated_todo_file, [
        {"id": 1, "text": "original", "done": False, "priority": "med"},
    ])

    exit_code = cli.main(["edit", "1", "--text", "updated"])
    out = capsys.readouterr().out

    assert exit_code == 0
    assert "updated" in out
    data = json.loads(isolated_todo_file.read_text())
    assert data["todos"][0]["text"] == "updated"


def test_cli_edit_updates_priority(isolated_todo_file, capsys):
    _seed(isolated_todo_file, [
        {"id": 1, "text": "x", "done": False, "priority": "med"},
    ])

    cli.main(["edit", "1", "--priority", "high"])
    data = json.loads(isolated_todo_file.read_text())
    assert data["todos"][0]["priority"] == "high"


def test_cli_edit_requires_text_or_priority(isolated_todo_file, capsys):
    _seed(isolated_todo_file, [
        {"id": 1, "text": "x", "done": False, "priority": "med"},
    ])

    exit_code = cli.main(["edit", "1"])
    err = capsys.readouterr().err

    assert exit_code == 2
    assert "edit requires --text or --priority" in err


def test_cli_edit_unknown_id_exits_1(isolated_todo_file, capsys):
    _seed(isolated_todo_file, [
        {"id": 1, "text": "x", "done": False, "priority": "med"},
    ])

    exit_code = cli.main(["edit", "99", "--text", "y"])
    err = capsys.readouterr().err

    assert exit_code == 1
    assert "no todo with id 99" in err


def test_cli_no_args_prints_help_and_exits_0(isolated_todo_file, capsys):
    exit_code = cli.main([])
    out = capsys.readouterr().out

    assert exit_code == 0
    assert "usage" in out.lower()


def test_cli_corrupt_file_exits_2_and_shows_path(isolated_todo_file, capsys):
    isolated_todo_file.parent.mkdir(parents=True, exist_ok=True)
    isolated_todo_file.write_text("{ not json")

    exit_code = cli.main(["list"])
    err = capsys.readouterr().err

    assert exit_code == 2
    assert str(isolated_todo_file) in err
