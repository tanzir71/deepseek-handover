#!/usr/bin/env python3
"""Validate a handover before giving it to the executor.

Usage:
    python validate_handover.py <repo>/handover [--json]

Exit code 1 if any ERROR is found. WARNs need a conscious decision but do not fail.

Checks: graph structure, ids and types, dependency DAG and list order, file ownership and
physical ordering (a card may only modify/read files that exist before it runs), contract
protection and hashes, generated blocks in sync, card headings, seam coverage (every consumed
symbol has a planned join), checkpoint coverage per phase, card size budgets, prompt token
estimates, and decision-word lint.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    CARD_TYPES,
    EFFORTS,
    ID_PATTERNS,
    SEAM_TYPES,
    as_list,
    build_scope_block,
    card_budget,
    extract_scope_block,
    handover_paths,
    is_test_path,
    load_json,
    normalized_hash,
    path_matches,
    phase_scope_files,
    read_text,
    render_contracts_md,
)

HEADINGS = {
    "build": ["## Goal", "## Context", "## Contracts (do not modify)", "## Current state", "## Steps",
              "## Acceptance criteria", "## Verify", "## Do NOT", "## Done when", "## Report"],
    "seam": ["## Goal", "## Context", "## Contracts (do not modify)", "## Touch list", "## Steps",
             "## Acceptance criteria", "## Verify", "## Do NOT", "## Done when", "## Report"],
    "checkpoint": ["## Goal", "## Phase summary", "## Verify", "## Allowed fixes", "## Do NOT",
                   "## Done when", "## Report"],
}
HEADINGS["skeleton"] = HEADINGS["build"]
HEADINGS["fix"] = HEADINGS["build"]

DECISION_WORDS = re.compile(
    r"\b(choose|decide|figure out|appropriate(?:ly)?|as needed|etc\.?|TBD|something like|if necessary|"
    r"reasonable|as you see fit|optionally|you may|consider|maybe|probably|feel free|whatever|"
    r"handle (?:all )?(?:errors|edge cases))\b",
    re.IGNORECASE,
)

CARD_TOKEN_WARN = 6000
PROMPT_TOKEN_WARN = 15000


class Report:
    def __init__(self):
        self.items = []

    def error(self, where, msg):
        self.items.append(("ERROR", where, msg))

    def warn(self, where, msg):
        self.items.append(("WARN", where, msg))

    @property
    def errors(self):
        return [i for i in self.items if i[0] == "ERROR"]

    @property
    def warns(self):
        return [i for i in self.items if i[0] == "WARN"]


def strip_code(text: str) -> list[tuple[int, str]]:
    """Lines outside fenced code blocks and outside the generated block, with 1-based numbers."""
    out, in_code, fence, in_gen = [], False, "", False
    for n, line in enumerate(text.split("\n"), 1):
        s = line.strip()
        if s.startswith("<!-- BEGIN GENERATED SCOPE"):
            in_gen = True
        if in_gen:
            if s.startswith("<!-- END GENERATED SCOPE"):
                in_gen = False
            continue
        m = re.match(r"^(`{3,}|~{3,})", s)
        if m:
            if not in_code:
                in_code, fence = True, m.group(1)[0] * len(m.group(1))
            elif s.startswith(fence):
                in_code = False
            continue
        if not in_code:
            # drop inline code spans
            out.append((n, re.sub(r"`[^`]*`", "", line)))
    return out


def section(text: str, heading: str) -> str:
    lines = text.split("\n")
    try:
        i = lines.index(heading)
    except ValueError:
        return ""
    body = []
    for line in lines[i + 1:]:
        if line.startswith("## "):
            break
        body.append(line)
    return "\n".join(body)


def ancestors(cards_by_id, cid, memo):
    if cid in memo:
        return memo[cid]
    memo[cid] = set()  # cycle guard
    acc = set()
    for d in as_list(cards_by_id.get(cid, {}).get("depends_on")):
        if d in cards_by_id:
            acc.add(d)
            acc |= ancestors(cards_by_id, d, memo)
    memo[cid] = acc
    return acc


def find_cycle(cards_by_id):
    color = {}
    stack = []

    def visit(n):
        color[n] = 1
        stack.append(n)
        for d in as_list(cards_by_id[n].get("depends_on")):
            if d not in cards_by_id:
                continue
            if color.get(d) == 1:
                return stack[stack.index(d):] + [d]
            if color.get(d) is None:
                r = visit(d)
                if r:
                    return r
        stack.pop()
        color[n] = 2
        return None

    for n in cards_by_id:
        if color.get(n) is None:
            r = visit(n)
            if r:
                return r
    return None


def validate(handover_dir) -> Report:
    rep = Report()
    hd, repo = handover_paths(handover_dir)
    try:
        graph = load_json(hd / "TASK-GRAPH.json")
    except json.JSONDecodeError as e:
        rep.error("TASK-GRAPH.json", f"invalid JSON: {e}")
        return rep

    state = {}
    sp = hd / "STATE.json"
    if sp.exists():
        try:
            state = {k: v.get("status") for k, v in load_json(sp).get("cards", {}).items()}
        except Exception as e:  # noqa: BLE001
            rep.warn("STATE.json", f"unreadable: {e}")

    # ---- top level
    if graph.get("schema") != "deepseek-handover/v1":
        rep.error("graph", "schema must be 'deepseek-handover/v1'")
    for key in ("project", "executor", "contracts", "modules", "seams", "phases", "cards",
                "always_allowed", "protected"):
        if key not in graph:
            rep.error("graph", f"missing top-level key '{key}'")
    cards = graph.get("cards", [])
    if not cards:
        rep.error("graph", "no cards")
        return rep
    phases = {p.get("id") for p in graph.get("phases", [])}
    contracts = as_list(graph.get("contracts", {}).get("files"))
    protected = as_list(graph.get("protected"))
    modules = {m.get("name"): m for m in graph.get("modules", [])}

    # ---- contracts
    if not contracts:
        rep.warn("contracts", "no contract files listed; the executor has no frozen shared names")
    hashes = graph.get("contracts", {}).get("hashes") or {}
    for rel in contracts:
        p = repo / rel
        if not p.exists():
            rep.error("contracts", f"contract file missing: {rel}")
        elif hashes.get(rel) != normalized_hash(p):
            rep.error("contracts", f"{rel} changed since the last sync (or was never synced): run sync_cards.py")
    cpath = hd / "01-CONTRACTS.md"
    if not cpath.exists() or read_text(cpath).replace("\r\n", "\n") != render_contracts_md(graph, repo):
        rep.error("01-CONTRACTS.md", "out of date: run sync_cards.py")

    # ---- cards: identity and structure
    by_id = {}
    for idx, c in enumerate(cards):
        cid = c.get("id")
        where = f"card[{idx}] {cid}"
        for key in ("id", "type", "title", "phase", "file", "depends_on", "files", "verify"):
            if key not in c:
                rep.error(where, f"missing field '{key}'")
        if not cid:
            continue
        if cid in by_id:
            rep.error(where, "duplicate id")
        by_id[cid] = c
        ctype = c.get("type")
        if ctype not in CARD_TYPES:
            rep.error(where, f"type must be one of {CARD_TYPES}")
        elif not re.match(ID_PATTERNS[ctype], cid):
            rep.error(where, f"id does not match the {ctype} pattern {ID_PATTERNS[ctype]}")
        if c.get("phase") not in phases:
            rep.error(where, f"phase {c.get('phase')} is not in 'phases'")
        if c.get("effort") and c.get("effort") not in EFFORTS:
            rep.error(where, f"effort must be one of {EFFORTS}")
        if not as_list(c.get("verify")):
            rep.error(where, "no verify commands")
        for n, item in enumerate(as_list(c.get("verify")), 1):
            cmd = item.get("cmd", "") if isinstance(item, dict) else ""
            if not cmd:
                rep.error(where, f"verify[{n}] has no cmd")
            elif re.search(r"&&|\|\||(?<![<>])\|(?![|])|;\s", cmd) and item.get("shell") != "powershell":
                rep.warn(where, f"verify[{n}] chains commands; use one command per item: {cmd}")
        if ctype == "build" and not c.get("module"):
            rep.warn(where, "build card has no 'module'")
        if ctype == "build" and c.get("module") and c.get("module") not in modules:
            rep.error(where, f"module '{c.get('module')}' is not defined in 'modules'")
        if ctype == "checkpoint" and c.get("scope") == "phase":
            if sorted(as_list(c.get("files", {}).get("modify"))) != phase_scope_files(graph, c):
                rep.error(where, "checkpoint phase scope is stale: run sync_cards.py")

    # ---- dependencies
    for cid, c in by_id.items():
        for d in as_list(c.get("depends_on")):
            if d == cid:
                rep.error(cid, "depends on itself")
            elif d not in by_id:
                rep.error(cid, f"depends on unknown card {d}")
    cycle = find_cycle(by_id)
    if cycle:
        rep.error("graph", "dependency cycle: " + " -> ".join(cycle))
        return rep
    order = {c.get("id"): i for i, c in enumerate(cards)}
    for cid, c in by_id.items():
        for d in as_list(c.get("depends_on")):
            if d in order and order[d] > order[cid]:
                rep.warn(cid, f"depends on {d}, which is listed later; list cards in execution order")
    no_deps = [cid for cid, c in by_id.items() if not as_list(c.get("depends_on"))]
    if len(no_deps) > 1:
        rep.warn("graph", f"several cards have no dependencies: {', '.join(no_deps)}")
    memo = {}
    anc = {cid: ancestors(by_id, cid, memo) for cid in by_id}

    # ---- files: ownership, ordering, protection, budgets
    creator = {}
    for cid, c in by_id.items():
        for f in as_list(c.get("files", {}).get("create")):
            if f in creator:
                rep.error(cid, f"{f} is created by {creator[f]} and {cid}; a file has exactly one creator")
            creator.setdefault(f, cid)
    for cid, c in by_id.items():
        files = c.get("files", {})
        create, modify, read_only = (as_list(files.get(k)) for k in ("create", "modify", "read_only"))
        if set(create) & set(modify):
            rep.error(cid, f"files both created and modified: {sorted(set(create) & set(modify))}")
        for f in create + modify:
            if "*" in f:
                rep.error(cid, f"create/modify entries must be exact paths, not globs: {f}")
            if f in contracts:
                rep.error(cid, f"{f} is a contract file; cards may not create or modify contracts")
            elif path_matches(f, protected):
                rep.error(cid, f"{f} is protected (handover file)")
            elif path_matches(f, as_list(files.get("forbidden"))):
                rep.error(cid, f"{f} is both in scope and forbidden")
        for f in create:
            if (repo / f).exists() and state.get(cid) != "passed":
                rep.warn(cid, f"creates {f}, which already exists on disk")
        for f in modify + read_only:
            if f in creator:
                if creator[f] != cid and creator[f] not in anc[cid]:
                    rep.error(cid, f"uses {f}, created by {creator[f]}, which is not an ancestor; add a dependency")
            elif f not in contracts and not (repo / f).exists():
                rep.error(cid, f"uses {f}, which does not exist and no card creates it")
        if c.get("type") in ("build", "seam", "fix"):
            budget = card_budget(graph, c)
            non_test = [f for f in create + modify if not is_test_path(f)]
            if len(non_test) > int(budget["max_files"]):
                rep.error(cid, f"{len(non_test)} non-test files ({', '.join(non_test)}) exceed max_files "
                               f"{budget['max_files']}; split the card")

    # ---- seams
    seam_cards_covered = set()
    for s in graph.get("seams", []):
        sid = s.get("id")
        where = f"seam {sid}"
        for key in ("id", "producer", "consumer", "symbols", "type"):
            if key not in s:
                rep.error(where, f"missing field '{key}'")
        if s.get("type") and s.get("type") not in SEAM_TYPES:
            rep.error(where, f"type must be one of {SEAM_TYPES}")
        for side in ("producer", "consumer"):
            if s.get(side) and s.get(side) not in modules:
                rep.error(where, f"{side} '{s.get(side)}' is not a module")
        card_id = s.get("card", sid)
        sc = by_id.get(card_id)
        if not sc:
            rep.error(where, f"no seam card {card_id}")
            continue
        if sc.get("type") != "seam":
            rep.error(where, f"card {card_id} has type {sc.get('type')}, expected seam")
        seam_cards_covered.add(card_id)
        for side in ("producer", "consumer"):
            mod = s.get(side)
            builders = [cid for cid, c in by_id.items() if c.get("module") == mod and c.get("type") in ("build", "fix")]
            if builders and not (set(builders) & anc[card_id]):
                rep.error(where, f"{card_id} does not depend on any build card of {side} module '{mod}'")
    for cid, c in by_id.items():
        if c.get("type") == "seam" and cid not in seam_cards_covered:
            rep.error(cid, "seam card is not referenced by any entry in 'seams'")
    providers = {}
    for name, m in modules.items():
        for sym in as_list(m.get("provides")):
            providers.setdefault(sym, []).append(name)
    for name, m in modules.items():
        for sym in as_list(m.get("consumes")):
            prov = providers.get(sym, [])
            if len(prov) != 1:
                rep.error(f"module {name}", f"consumes {sym}, provided by {len(prov)} modules (need exactly 1)")
                continue
            covered = [s for s in graph.get("seams", []) if s.get("producer") == prov[0]
                       and s.get("consumer") == name and sym in as_list(s.get("symbols"))]
            if not covered:
                rep.error(f"module {name}", f"consumes {sym} from {prov[0]} but no seam plans that join")
            elif len(covered) > 1:
                rep.warn(f"module {name}", f"join {prov[0]} -> {name} for {sym} is planned by several seams")
        if not any(c.get("module") == name and c.get("type") == "build" for c in by_id.values()):
            rep.warn(f"module {name}", "no build card for this module")

    # ---- phases and checkpoints
    for p in phases:
        in_phase = [cid for cid, c in by_id.items() if c.get("phase") == p]
        cps = [cid for cid in in_phase if by_id[cid].get("type") == "checkpoint"]
        if not cps:
            rep.warn(f"phase {p}", "no checkpoint card")
            continue
        for cp in cps:
            missing = [cid for cid in in_phase if cid not in cps and cid not in anc[cp]]
            if missing:
                rep.error(cp, f"checkpoint does not depend on phase card(s): {', '.join(missing)}")

    # ---- card files
    rules_len = len(read_text(hd / "EXECUTOR-RULES.md")) if (hd / "EXECUTOR-RULES.md").exists() else 0
    contracts_len = len(read_text(cpath)) if cpath.exists() else 0
    overview = read_text(hd / "00-OVERVIEW.md") if (hd / "00-OVERVIEW.md").exists() else ""
    for cid, c in by_id.items():
        rel = c.get("file")
        if not rel:
            continue
        p = hd / rel
        if not p.exists():
            rep.error(cid, f"card file handover/{rel} not found")
            continue
        text = read_text(p).replace("\r\n", "\n")
        first = next((ln for ln in text.split("\n") if ln.strip()), "")
        if not first.startswith(f"# {cid}: "):
            rep.error(cid, f"first line must start with '# {cid}: '")
        block = extract_scope_block(text)
        if block is None:
            rep.error(cid, "no generated scope block: run sync_cards.py")
        elif block != build_scope_block(graph, c):
            rep.error(cid, "generated scope block is stale: run sync_cards.py")
        wanted = HEADINGS.get(c.get("type"), [])
        lines = text.split("\n")
        positions = []
        for h in wanted:
            if h not in lines:
                rep.error(cid, f"missing heading '{h}'")
            else:
                positions.append(lines.index(h))
        if positions != sorted(positions):
            rep.warn(cid, "headings are out of the template order")
        seam_types = {s.get("type") for s in graph.get("seams", []) if s.get("card", s.get("id")) == cid}
        if (c.get("type") == "seam" and seam_types - {"contract-test"}
                and "@seam:" not in text and "JSON path" not in text):
            rep.warn(cid, "seam card names no @seam: anchor and no JSON path")
        if c.get("type") in ("build", "seam", "fix", "skeleton"):
            ac = section(text, "## Acceptance criteria")
            bullets = [ln for ln in ac.split("\n") if ln.strip().startswith("- ")]
            if not bullets:
                rep.warn(cid, "no acceptance criteria bullets")
            for b in bullets:
                if "(test:" not in b and "verify" not in b.lower():
                    rep.warn(cid, f"acceptance criterion not mapped to a test: {b.strip()[:80]}")
        for n, line in strip_code(text):
            m = DECISION_WORDS.search(line)
            if m:
                rep.warn(cid, f"line {n}: decision word '{m.group(0)}' leaves a choice to the executor")
        card_tokens = len(text) // 4
        prompt_tokens = (len(text) + rules_len + contracts_len) // 4
        if card_tokens > CARD_TOKEN_WARN:
            rep.warn(cid, f"card is ~{card_tokens} tokens (> {CARD_TOKEN_WARN}); split or trim it")
        if prompt_tokens > PROMPT_TOKEN_WARN:
            rep.warn(cid, f"rules + contracts + card is ~{prompt_tokens} tokens (> {PROMPT_TOKEN_WARN})")
        for r in as_list(c.get("requirements")):
            if overview and not re.search(rf"\|\s*{re.escape(r)}\s*\|", overview):
                rep.warn(cid, f"requirement {r} not found in 00-OVERVIEW.md")

    return rep


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    rep = validate(args[0])
    if "--json" in sys.argv:
        print(json.dumps([{"level": l, "where": w, "message": m} for l, w, m in rep.items], indent=2))
    else:
        for level, where, msg in rep.items:
            print(f"{level:5} {where}: {msg}")
        print(f"\n{len(rep.errors)} error(s), {len(rep.warns)} warning(s)")
        if not rep.errors:
            print("Handover is structurally valid. Now run the executor-proof checklist from SKILL.md.")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
