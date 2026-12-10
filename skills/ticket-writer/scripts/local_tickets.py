#!/usr/bin/env python3
"""
local_tickets.py: a tracker made of Markdown files, for teams with no Jira,
Linear or GitHub Issues connection.

Each ticket is one file, e.g. tickets/T-007-add-csv-export.md, with a small
front matter block (id, title, type, status, created, labels). An index at
tickets/README.md lists them all. Coding agents can read the folder directly.

No dependencies. Python 3.10+.

Commands:
  new         Save a ticket. Body from --body-file or stdin. Prints the new ID and path.
  list        Show tickets (open ones by default).
  search      Find tickets whose title or body match the words given (duplicate check).
  set-status  Change a ticket's status: open, in-progress, done, wontfix.
  show        Print one ticket.
  index       Rebuild tickets/README.md.

Examples:
  python3 local_tickets.py new --title "Add CSV export to reports" --type feature --body-file draft.md
  python3 local_tickets.py search csv export
  python3 local_tickets.py set-status T-007 done
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

TYPES = ("feature", "bug", "task", "spike", "epic")
STATUSES = ("open", "in-progress", "done", "wontfix")
INDEX_NAME = "README.md"
FM_KEYS = ("id", "title", "type", "status", "created", "labels")


# --------------------------------------------------------------------------
# Locating the folder
# --------------------------------------------------------------------------
def default_root(cwd: Path) -> Path:
    try:
        out = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd,
                             capture_output=True, text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            return Path(out.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return cwd


# --------------------------------------------------------------------------
# Front matter
# --------------------------------------------------------------------------
def parse(path: Path) -> Dict:
    text = path.read_text(encoding="utf-8")
    meta: Dict = {"path": path}
    body = text
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            for line in text[4:end].splitlines():
                key, sep, value = line.partition(":")
                if not sep:
                    continue
                value = value.strip()
                try:
                    meta[key.strip()] = json.loads(value)
                except json.JSONDecodeError:
                    meta[key.strip()] = value
            body = text[end + 4:].lstrip("\n")
    meta["body"] = body
    meta.setdefault("id", path.stem.split("-", 2)[0] if "-" in path.stem else path.stem)
    meta.setdefault("title", path.stem)
    meta.setdefault("status", "open")
    meta.setdefault("type", "")
    meta.setdefault("labels", [])
    return meta


def render(meta: Dict, body: str) -> str:
    lines = ["---"]
    for key in FM_KEYS:
        value = meta.get(key)
        if value is None:
            continue
        if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._-]+", value) and key != "title":
            lines.append(f"{key}: {value}")
        else:
            lines.append(f"{key}: {json.dumps(value)}")
    lines.append("---")
    return "\n".join(lines) + "\n\n" + body.rstrip() + "\n"


# --------------------------------------------------------------------------
# Folder operations
# --------------------------------------------------------------------------
def ticket_files(folder: Path) -> List[Path]:
    if not folder.exists():
        return []
    return sorted(p for p in folder.glob("*.md") if p.name != INDEX_NAME)


def load_all(folder: Path) -> List[Dict]:
    return [parse(p) for p in ticket_files(folder)]


def next_id(folder: Path, prefix: str) -> str:
    highest = 0
    pattern = re.compile(rf"^{re.escape(prefix)}-(\d+)\b")
    for p in ticket_files(folder):
        m = pattern.match(p.stem)
        if m:
            highest = max(highest, int(m.group(1)))
    return f"{prefix}-{highest + 1:03d}"


def slugify(title: str, limit: int = 50) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug[:limit].rstrip("-") or "ticket"


def find(folder: Path, ticket_id: str) -> Optional[Path]:
    for p in ticket_files(folder):
        if p.stem == ticket_id or p.stem.startswith(ticket_id + "-"):
            return p
    return None


def write_index(folder: Path) -> Path:
    tickets = load_all(folder)
    order = {s: i for i, s in enumerate(STATUSES)}
    tickets.sort(key=lambda t: (order.get(t["status"], 9), str(t.get("created", "")), t["id"]), reverse=False)
    open_ones = [t for t in tickets if t["status"] in ("open", "in-progress")]
    closed = [t for t in tickets if t not in open_ones]
    lines = [
        "# Tickets",
        "",
        "Written with [ticket-writer](https://github.com/marqfiq/ticket-writer). One file per ticket; "
        "this index is rebuilt automatically, so edit the ticket files rather than this list.",
        "",
    ]

    def table(rows: List[Dict]) -> List[str]:
        out = ["| ID | Title | Type | Status | Created |", "|---|---|---|---|---|"]
        for t in sorted(rows, key=lambda t: t["id"], reverse=True):
            title = str(t["title"]).replace("|", "\\|")
            out.append(f"| [{t['id']}]({t['path'].name}) | {title} | {t['type']} | {t['status']} | {t.get('created', '')} |")
        return out

    lines += ["## Open", ""] + (table(open_ones) if open_ones else ["No open tickets."]) + [""]
    if closed:
        lines += ["## Closed", ""] + table(closed) + [""]
    path = folder / INDEX_NAME
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------
def cmd_new(folder: Path, args) -> int:
    body = Path(args.body_file).read_text(encoding="utf-8") if args.body_file else sys.stdin.read()
    if not body.strip():
        print("local_tickets.py: the ticket body is empty", file=sys.stderr)
        return 2
    title = args.title.strip()
    # Drop a leading "# Title" line from the body; the file adds its own.
    body = re.sub(r"\A\s*#\s+.*\n", "", body, count=1)
    folder.mkdir(parents=True, exist_ok=True)
    ticket_id = next_id(folder, args.prefix)
    meta = {
        "id": ticket_id, "title": title, "type": args.type, "status": "open",
        "created": dt.date.today().isoformat(),
        "labels": [x.strip() for x in args.labels.split(",") if x.strip()],
    }
    path = folder / f"{ticket_id}-{slugify(title)}.md"
    path.write_text(render(meta, f"# {title}\n\n{body.strip()}"), encoding="utf-8")
    write_index(folder)
    print(json.dumps({"id": ticket_id, "path": str(path)}))
    return 0


def cmd_list(folder: Path, args) -> int:
    rows = load_all(folder)
    if args.status != "all":
        wanted = {"open", "in-progress"} if args.status == "open" else {args.status}
        rows = [t for t in rows if t["status"] in wanted]
    if not rows:
        print("No tickets." if args.status == "all" else f"No {args.status} tickets.")
        return 0
    for t in sorted(rows, key=lambda t: t["id"]):
        print(f"{t['id']}\t{t['status']}\t{t['type']}\t{t['title']}")
    return 0


def cmd_search(folder: Path, args) -> int:
    terms = [w.lower() for w in re.findall(r"[A-Za-z0-9]{3,}", " ".join(args.words))]
    if not terms:
        print("local_tickets.py: give at least one word of 3+ letters", file=sys.stderr)
        return 2
    scored = []
    for t in load_all(folder):
        title = str(t["title"]).lower()
        body = t["body"].lower()
        score = sum(3 for w in terms if w in title) + sum(1 for w in terms if w in body)
        if score:
            scored.append((score, t))
    if not scored:
        print("No matching tickets.")
        return 0
    for score, t in sorted(scored, key=lambda x: (-x[0], x[1]["id"]))[:10]:
        print(f"{t['id']}\t{t['status']}\t{t['title']}\t(score {score})")
    return 0


def cmd_set_status(folder: Path, args) -> int:
    path = find(folder, args.id)
    if not path:
        print(f"local_tickets.py: no ticket {args.id}", file=sys.stderr)
        return 1
    meta = parse(path)
    body = meta.pop("body")
    meta["status"] = args.status
    path.write_text(render(meta, body), encoding="utf-8")
    write_index(folder)
    print(f"{args.id} is now {args.status}")
    return 0


def cmd_show(folder: Path, args) -> int:
    path = find(folder, args.id)
    if not path:
        print(f"local_tickets.py: no ticket {args.id}", file=sys.stderr)
        return 1
    print(path.read_text(encoding="utf-8"))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="local_tickets.py", description="A tracker made of Markdown files.")
    ap.add_argument("--dir", default="tickets", help="Folder for tickets, relative to the repo root (default: tickets)")
    ap.add_argument("--cwd", default=".", help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", required=True)

    n = sub.add_parser("new", help="Save a new ticket")
    n.add_argument("--title", required=True)
    n.add_argument("--type", choices=TYPES, required=True)
    n.add_argument("--labels", default="")
    n.add_argument("--prefix", default="T", help="ID prefix (default: T, giving T-001)")
    n.add_argument("--body-file")

    ls = sub.add_parser("list", help="List tickets")
    ls.add_argument("--status", default="open", choices=("open", "all", *STATUSES))

    s = sub.add_parser("search", help="Find tickets matching words")
    s.add_argument("words", nargs="+")

    st = sub.add_parser("set-status", help="Change a ticket's status")
    st.add_argument("id")
    st.add_argument("status", choices=STATUSES)

    sh = sub.add_parser("show", help="Print one ticket")
    sh.add_argument("id")

    sub.add_parser("index", help="Rebuild the index")

    args = ap.parse_args(argv)
    cwd = Path(args.cwd).resolve()
    folder = Path(args.dir) if Path(args.dir).is_absolute() else default_root(cwd) / args.dir

    if args.cmd == "new":
        return cmd_new(folder, args)
    if args.cmd == "list":
        return cmd_list(folder, args)
    if args.cmd == "search":
        return cmd_search(folder, args)
    if args.cmd == "set-status":
        return cmd_set_status(folder, args)
    if args.cmd == "show":
        return cmd_show(folder, args)
    print(f"Wrote {write_index(folder)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
