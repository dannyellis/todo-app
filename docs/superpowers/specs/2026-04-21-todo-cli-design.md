# Todo CLI — Design

**Date:** 2026-04-21
**Status:** Approved for planning

## Purpose

A simple command-line todo app for personal work use. Single user, single
machine, one global list. Written in Python with no runtime dependencies,
installed as a `todo` shell command.

## Scope

Five commands: `add`, `list`, `done`, `rm`, `edit`. JSON-file storage in
the user's home directory. Filter flags on `list`. No multi-user support,
no sync, no concurrency handling, no recurring tasks, no due dates.

## Project layout

```
todo-app/
├── pyproject.toml          # package metadata + `todo` entry point
├── README.md
├── src/
│   └── todo/
│       ├── __init__.py
│       ├── __main__.py     # allows `python -m todo ...`
│       ├── cli.py          # argparse setup, subcommand dispatch
│       ├── storage.py      # load/save JSON at ~/.todo/todos.json
│       └── commands.py     # add / list / done / rm / edit logic
└── tests/
    ├── test_storage.py
    ├── test_commands.py
    └── test_cli.py
```

Module boundaries:

- **`storage.py`** — the only module that touches the filesystem. Exposes
  `load()` and `save(state)` functions that operate on plain dicts.
- **`commands.py`** — pure logic. Each command is a function that takes the
  current state (a dict) plus its arguments and returns a new state (and,
  where relevant, output data like a filtered list). No I/O.
- **`cli.py`** — argparse wiring. Parses argv, calls `storage.load()`,
  dispatches to the appropriate function in `commands.py`, calls
  `storage.save()` if the state changed, prints output.

This split keeps `commands.py` trivially testable without the filesystem
and keeps each file small and focused.

## Data model

File lives at `~/.todo/todos.json`. Directory and file are created on
first write. If the file does not exist, the app treats it as empty state.

```json
{
  "next_id": 4,
  "todos": [
    {"id": 1, "text": "ship Q2 report",    "done": false, "priority": "high"},
    {"id": 2, "text": "review PR #42",     "done": true,  "priority": "med"},
    {"id": 3, "text": "book standup room", "done": false, "priority": "low"}
  ]
}
```

- `next_id` is a monotonically increasing counter stored in the file. IDs
  are stable across deletions — an ID is never reused.
- Each todo has exactly these four fields: `id` (int), `text` (non-empty
  string), `done` (bool), `priority` (one of `"low"`, `"med"`, `"high"`).
- Default priority for a newly-added todo is `"med"`.

### Atomic writes

`save()` writes to `~/.todo/todos.json.tmp` and then renames it to
`~/.todo/todos.json`. This prevents a mid-write crash from corrupting the
file. No file locking — single-user CLI use, not worth the complexity.

## Command surface

```
todo add "<text>" [--priority low|med|high]
todo list [--open | --done] [--priority low|med|high]
todo done <id> [<id> ...]
todo rm   <id> [<id> ...]
todo edit <id> [--text "<new text>"] [--priority low|med|high]
```

### `add`

Adds a new todo. `text` is required and must be non-empty. `--priority`
defaults to `med`. Assigns the next ID from `next_id`, increments
`next_id`, appends to `todos`. Prints `added: <id> <text>`.

### `list`

Prints matching todos as an aligned plain-text table:

```
ID  P    STATUS  TEXT
1   high [ ]     ship Q2 report
3   low  [ ]     book standup room
```

Default (no flags) shows **open todos only** — the common case. Flags:

- `--open` — show only not-done todos (the default; explicit form).
- `--done` — show only done todos.
- `--priority {low,med,high}` — filter by priority.

`--open` and `--done` are mutually exclusive. `--priority` can combine
with either. Passing neither `--open` nor `--done` uses the default
(open-only). Column widths are computed from the visible rows.

If no todos match, prints `no todos` and exits 0.

### `done <id> [<id> ...]`

Marks one or more todos as done. Validates every ID exists *before*
mutating state — if any ID is unknown, no changes are made and the
command exits non-zero. Marking an already-done todo is a silent no-op.
Prints one line per ID: `done: <id> <text>`.

### `rm <id> [<id> ...]`

Removes one or more todos. Same all-or-nothing validation as `done`.
Prints one line per ID: `removed: <id> <text>`.

### `edit <id>`

Edits text and/or priority of a single todo. Requires at least one of
`--text` / `--priority`; errors out if neither is given. Empty `--text
""` is rejected. Prints the updated todo in the same row format as
`list`.

## Errors & edge cases

| Condition | Behavior | Exit |
|---|---|---|
| Missing todo file | Treat as empty state; create on first write | 0 |
| Missing `~/.todo` directory | Create on first write (`parents=True, exist_ok=True`) | 0 |
| Corrupt JSON (syntax or wrong shape) | Error with file path; do NOT overwrite | 2 |
| Unknown ID in `done`/`rm`/`edit` | `todo: no todo with id <N>`; no mutation | 1 |
| Invalid priority value | argparse usage error | 2 |
| `edit` with no `--text` or `--priority` | `edit requires --text or --priority` | 2 |
| `add` with empty text | `text cannot be empty` | 2 |
| `done`/`rm` on already-done / already-removed | Idempotent (removed case doesn't arise since removed IDs are gone — i.e., unknown ID → exit 1) | — |
| `todo` with no args | Print help | 0 |

Exit codes:

- **0** — success (including "no matches" for `list`).
- **1** — runtime failure (unknown ID, corrupt data, etc.).
- **2** — usage error (invalid flags, empty text, etc.).

## Packaging & installation

`pyproject.toml` declares the package and registers a `todo` console
script entry point pointing at `todo.cli:main`. After a one-time
`pip install -e .` (editable) or `pip install .`, the `todo` command is
on PATH.

No runtime dependencies. Dev dependencies: `pytest`.

Python version: 3.10+ (for modern type hints and `match` statements if
useful — this is a soft floor; nothing in the design requires newer).

## Testing approach

Test-driven: each command gets a failing test first, then implementation.
Tests mirror the module split:

- **`test_commands.py`** — bulk of coverage. Pure-function tests over dict
  state: add, mark-done, remove, edit, filter. Cover edge cases: empty
  list, duplicate-ID requests, missing IDs, priority defaults, every
  filter combination on `list`.
- **`test_storage.py`** — uses pytest's `tmp_path` to redirect `~/.todo`.
  Covers: missing file → empty state, load/save round-trip, atomic write
  leaves no `.tmp` file, corrupt JSON raises a clear error.
- **`test_cli.py`** — end-to-end smoke tests per command. Calls
  `cli.main(argv)` directly (or via `subprocess`) and asserts on exit
  code + stdout. Does not re-cover logic already tested in
  `test_commands.py`.

## Out of scope (explicitly)

- Multi-user, sync, remote storage.
- Due dates, recurring tasks, tags, subtasks, projects.
- Search by text content.
- Colored output, TUI, interactive mode.
- File locking / concurrency.
- Import/export to other formats.
- Undo.

These are all reasonable future extensions but are not part of this
design.
