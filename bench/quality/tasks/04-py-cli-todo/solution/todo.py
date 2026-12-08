import argparse
import json
import os
import sys
from pathlib import Path

PRIORITIES = ("low", "normal", "high")
_RANK = {"high": 0, "normal": 1, "low": 2}


def store_path():
    return Path(os.environ.get("TODO_FILE", "todo.json"))


def load():
    p = store_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def save(items):
    store_path().write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def cmd_add(args):
    items = load()
    new_id = max((i["id"] for i in items), default=0) + 1
    items.append({"id": new_id, "title": args.title, "done": False, "priority": args.priority})
    save(items)
    print(new_id)
    return 0


def cmd_done(args):
    items = load()
    for i in items:
        if i["id"] == args.id:
            i["done"] = True
            save(items)
            return 0
    print(f"erreur : tâche {args.id} introuvable", file=sys.stderr)
    return 1


def cmd_list(args):
    items = load()
    if args.pending:
        items = [i for i in items if not i["done"]]
    if args.priority:
        items = [i for i in items if i.get("priority", "normal") == args.priority]
    items.sort(key=lambda i: (_RANK[i.get("priority", "normal")], i["id"]))
    for i in items:
        mark = "x" if i["done"] else " "
        prio = i.get("priority", "normal")
        suffix = "" if prio == "normal" else f" [{prio}]"
        print(f"[{mark}] {i['id']}: {i['title']}{suffix}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="todo")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("title")
    a.add_argument("--priority", choices=PRIORITIES, default="normal")
    a.set_defaults(func=cmd_add)
    d = sub.add_parser("done")
    d.add_argument("id", type=int)
    d.set_defaults(func=cmd_done)
    l = sub.add_parser("list")
    l.add_argument("--pending", action="store_true")
    l.add_argument("--priority", choices=PRIORITIES)
    l.set_defaults(func=cmd_list)
    args = p.parse_args(argv)
    return args.func(args) or 0


if __name__ == "__main__":
    sys.exit(main())
