#!/usr/bin/env python3
"""Sync generated parts of a handover from TASK-GRAPH.json.

Usage:
    python sync_cards.py <repo>/handover

Does three things, all idempotent:
1. Fills files.modify of checkpoint cards that have "scope": "phase".
2. Records contract file hashes in contracts.hashes and rebuilds 01-CONTRACTS.md.
3. Stamps the generated scope block into every card file between the BEGIN/END markers.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    as_list,
    build_scope_block,
    dump_json,
    handover_paths,
    load_json,
    normalized_hash,
    phase_scope_files,
    read_text,
    render_contracts_md,
    replace_scope_block,
    write_text,
)


def sync(handover_dir) -> int:
    hd, repo = handover_paths(handover_dir)
    graph_path = hd / "TASK-GRAPH.json"
    graph = load_json(graph_path)
    changes = []

    for card in graph.get("cards", []):
        if card.get("type") == "checkpoint" and card.get("scope") == "phase":
            files = card.setdefault("files", {})
            new = phase_scope_files(graph, card)
            if as_list(files.get("modify")) != new:
                files["modify"] = new
                changes.append(f"{card['id']}: checkpoint scope -> {len(new)} file(s)")
            files.setdefault("create", [])

    contracts = graph.setdefault("contracts", {})
    hashes = {}
    missing = []
    for rel in as_list(contracts.get("files")):
        p = repo / rel
        if p.exists():
            hashes[rel] = normalized_hash(p)
        else:
            missing.append(rel)
    if dict(contracts.get("hashes") or {}) != hashes:
        contracts["hashes"] = hashes
        changes.append(f"contract hashes updated ({len(hashes)} file(s))")
    dump_json(graph_path, graph)

    contracts_md = render_contracts_md(graph, repo)
    cpath = hd / "01-CONTRACTS.md"
    if not cpath.exists() or read_text(cpath) != contracts_md:
        write_text(cpath, contracts_md)
        changes.append("01-CONTRACTS.md rebuilt")

    for card in graph.get("cards", []):
        rel = card.get("file")
        if not rel:
            print(f"WARN {card.get('id')}: no 'file' in graph entry")
            continue
        p = hd / rel
        if not p.exists():
            print(f"WARN {card['id']}: card file handover/{rel} does not exist yet")
            continue
        text = read_text(p).replace("\r\n", "\n")
        new_text, had = replace_scope_block(text, build_scope_block(graph, card))
        if not had:
            print(f"WARN {card['id']}: no scope markers found; block inserted after the title")
        if new_text != text:
            write_text(p, new_text)
            changes.append(f"{card['id']}: scope block updated")

    for m in missing:
        print(f"WARN contract file missing: {m}")
    if changes:
        for c in changes:
            print(f"synced: {c}")
    else:
        print("already in sync")
    print("next: python validate_handover.py " + str(hd))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if len(sys.argv) == 2 else 2)
    sys.exit(sync(sys.argv[1]))
