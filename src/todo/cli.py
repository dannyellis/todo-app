"""Argparse wiring + command dispatch for the `todo` CLI."""
from __future__ import annotations

import argparse
import sys
from typing import Sequence

from todo import commands, storage

PRIORITIES = ("low", "med", "high")


def _format_table(todos: list[dict]) -> str:
    if not todos:
        return "no todos"
    rows = [(str(t["id"]), t["priority"], "[x]" if t["done"] else "[ ]", t["text"]) for t in todos]
    headers = ("ID", "P", "STATUS", "TEXT")
    widths = [max(len(h), max(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths[:-1]) + "  {}"
    lines = [fmt.format(*headers)]
    lines.extend(fmt.format(*r) for r in rows)
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="todo", description="Simple CLI todo app.")
    sub = parser.add_subparsers(dest="cmd")

    p_add = sub.add_parser("add", help="add a new todo")
    p_add.add_argument("text")
    p_add.add_argument("--priority", choices=PRIORITIES, default="med")

    p_list = sub.add_parser("list", help="list todos")
    status = p_list.add_mutually_exclusive_group()
    status.add_argument("--open", dest="status", action="store_const", const="open")
    status.add_argument("--done", dest="status", action="store_const", const="done")
    p_list.set_defaults(status="open")
    p_list.add_argument("--priority", choices=PRIORITIES, default=None)

    p_done = sub.add_parser("done", help="mark todos as done")
    p_done.add_argument("ids", nargs="+", type=int)

    p_rm = sub.add_parser("rm", help="remove todos")
    p_rm.add_argument("ids", nargs="+", type=int)

    p_edit = sub.add_parser("edit", help="edit a todo")
    p_edit.add_argument("id", type=int)
    p_edit.add_argument("--text")
    p_edit.add_argument("--priority", choices=PRIORITIES)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.cmd is None:
        parser.print_help()
        return 0

    try:
        state = storage.load()
    except storage.CorruptTodoFile as e:
        print(f"todo: corrupt file: {e}", file=sys.stderr)
        return 2

    if args.cmd == "add":
        try:
            state, todo = commands.add_todo(state, text=args.text, priority=args.priority)
        except ValueError as e:
            print(f"todo: {e}", file=sys.stderr)
            return 2
        storage.save(state)
        print(f"added: {todo['id']} {todo['text']}")
        return 0

    if args.cmd == "list":
        todos = commands.filter_todos(state, status=args.status, priority=args.priority)
        print(_format_table(todos))
        return 0

    if args.cmd == "done":
        try:
            state, touched = commands.mark_done(state, ids=args.ids)
        except KeyError as e:
            print(f"todo: {e.args[0]}", file=sys.stderr)
            return 1
        storage.save(state)
        for t in touched:
            print(f"done: {t['id']} {t['text']}")
        return 0

    if args.cmd == "rm":
        try:
            state, removed = commands.remove(state, ids=args.ids)
        except KeyError as e:
            print(f"todo: {e.args[0]}", file=sys.stderr)
            return 1
        storage.save(state)
        for t in removed:
            print(f"removed: {t['id']} {t['text']}")
        return 0

    if args.cmd == "edit":
        try:
            state, todo = commands.edit(
                state, id=args.id, text=args.text, priority=args.priority
            )
        except ValueError as e:
            print(f"todo: {e}", file=sys.stderr)
            return 2
        except KeyError as e:
            print(f"todo: {e.args[0]}", file=sys.stderr)
            return 1
        storage.save(state)
        print(_format_table([todo]))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
