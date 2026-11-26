#!/usr/bin/env python3
"""Show handover progress, open BLOCKED entries and the next ready card; reset cards after repair.

Usage:
    python status.py <repo>/handover
    python status.py <repo>/handover --reset T014 S007

--reset sets the listed cards back to "todo" in STATE.json (session counts are kept). Commit the
repair afterwards (the run loop needs a clean working tree):
    git add handover && git commit -m "handover: repair T014"
"""
from __future__ import annotations

import re
import sys
from collections import OrderedDict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import as_list, dump_json, handover_paths, load_json, read_text  # noqa: E402


def load_state(hd: Path):
    p = hd / "STATE.json"
    if p.exists():
        return load_json(p)
    return OrderedDict(schema="deepseek-handover/state-v1", cards=OrderedDict())


def open_blocked(hd: Path):
    p = hd / "BLOCKED.md"
    if not p.exists():
        return []
    text = read_text(p).replace("\r\n", "\n")
    entries = []
    for m in re.finditer(r"(?m)^## (\S+): (.*)$", text):
        start = m.end()
        nxt = re.search(r"(?m)^## ", text[start:])
        body = text[start: start + nxt.start()] if nxt else text[start:]
        resolved = re.search(r"(?mi)^- Status:\s*resolved", body)
        if not resolved:
            raised = re.search(r"(?m)^- Raised by:\s*(.*)$", body)
            entries.append((m.group(1), m.group(2).strip(), raised.group(1).strip() if raised else "?"))
    return entries


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    hd, _repo = handover_paths(args[0])
    graph = load_json(hd / "TASK-GRAPH.json")
    state = load_state(hd)
    cards_state = state.setdefault("cards", OrderedDict())
    ids = {c["id"] for c in graph.get("cards", [])}

    if len(args) > 1 and args[1] == "--reset":
        targets = args[2:]
        unknown = [t for t in targets if t not in ids]
        if unknown:
            print(f"unknown card id(s): {', '.join(unknown)}")
            return 2
        for t in targets:
            entry = cards_state.setdefault(t, OrderedDict(status="todo", sessions=0, updated="", note=""))
            entry["status"] = "todo"
            entry["updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            entry["note"] = "reset by planner"
            print(f"reset {t} -> todo")
        dump_json(hd / "STATE.json", state)
        print('commit the repair before rerunning the loop: git add handover && git commit -m "handover: repair"')
        return 0

    def status(cid):
        return cards_state.get(cid, {}).get("status", "todo")

    rows = []
    for c in graph.get("cards", []):
        st = cards_state.get(c["id"], {})
        rows.append((c["id"], c.get("type", ""), str(c.get("phase", "")), status(c["id"]),
                     str(st.get("sessions", 0)), c.get("title", "")))
    widths = [max(len(r[i]) for r in rows + [("Id", "Type", "Phase", "Status", "Sessions", "Title")])
              for i in range(6)]
    header = ("Id", "Type", "Phase", "Status", "Sessions", "Title")
    print("  ".join(h.ljust(w) for h, w in zip(header, widths)))
    for r in rows:
        print("  ".join(v.ljust(w) for v, w in zip(r, widths)))

    totals = OrderedDict()
    for r in rows:
        totals[r[3]] = totals.get(r[3], 0) + 1
    print("\nTotals: " + ", ".join(f"{k}={v}" for k, v in totals.items()))

    nxt = None
    for c in graph.get("cards", []):
        if status(c["id"]) in ("passed", "blocked"):
            continue
        if all(status(d) == "passed" for d in as_list(c.get("depends_on"))):
            nxt = c
            break
    print(f"Next ready card: {nxt['id']} {nxt.get('title', '')}" if nxt else "Next ready card: none")

    blocked = open_blocked(hd)
    if blocked:
        print("\nOpen BLOCKED entries (handover/BLOCKED.md):")
        for cid, title, raised in blocked:
            print(f"  {cid}: {title}  (raised by {raised})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
