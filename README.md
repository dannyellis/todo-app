# todo

Simple CLI todo app for personal use. Stores todos in
`~/.todo/todos.json`. No dependencies beyond Python 3.10+.

## Install

```bash
pip install -e .
```

This puts a `todo` command on your PATH.

## Usage

```bash
todo add "ship the Q2 report" --priority high
todo add "review PR #42"
todo list                         # open todos (default)
todo list --done                  # completed todos
todo list --priority high
todo done 1 3                     # mark one or more as done
todo edit 2 --text "updated text"
todo edit 2 --priority low
todo rm 4 5                       # remove one or more
```

## Data

The todo list lives at `~/.todo/todos.json`. Safe to edit by hand if you
need to — but the CLI will overwrite it atomically on the next write.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success (including empty `list`) |
| 1 | Runtime failure (unknown id, corrupt file, etc.) |
| 2 | Usage error (invalid flags, empty text, etc.) |
