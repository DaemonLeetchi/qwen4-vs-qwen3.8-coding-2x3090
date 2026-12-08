import argparse
import json
import os
import sys
from pathlib import Path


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
    items.append({"id": new_id, "title": args.title, "done": False})
    save(items)
    print(new_id)


def cmd_list(args):
    for i in load():
        mark = "x" if i["done"] else " "
        print(f"[{mark}] {i['id']}: {i['title']}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="todo")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("title")
    a.set_defaults(func=cmd_add)
    l = sub.add_parser("list")
    l.set_defaults(func=cmd_list)
    args = p.parse_args(argv)
    return args.func(args) or 0


if __name__ == "__main__":
    sys.exit(main())
