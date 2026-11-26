#!/usr/bin/env python3
"""Create handover/ in a target repo from the skill's templates.

Usage:
    python scaffold.py <repo> [--name APP_NAME] [--force-templates] [--no-agent-files]

Never overwrites planner or ledger files. --force-templates refreshes only the executor-side
template files (*.ps1, EXECUTOR-RULES.md, README.md, loop.config.json, cards/_templates/*), for
example after updating the skill. Existing copies are backed up to handover/.run/backup/ first.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import read_text, write_text  # noqa: E402

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL_DIR / "assets" / "templates" / "handover"

# Files the planner or the loop own after scaffolding: never replaced.
OWNED = {"00-OVERVIEW.md", "01-CONTRACTS.md", "TASK-GRAPH.json", "PROGRESS.md", "BLOCKED.md"}

AGENT_MARK = "<!-- deepseek-handover executor pointer -->"
AGENT_SECTION = f"""{AGENT_MARK}
## Handover executor

If you were started by `handover/run-loop.ps1`, or asked to execute a handover card
(an id like T003, S002 or C1), follow `handover/EXECUTOR-RULES.md` exactly and work only on
that card. The plan in `handover/` is final; do not redesign it.
"""


def is_template_refreshable(rel: str) -> bool:
    return rel.endswith(".ps1") or rel in {"EXECUTOR-RULES.md", "README.md", "loop.config.json"} or rel.startswith(
        "cards/_templates/"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", help="Target repository root")
    ap.add_argument("--name", help="App name for the overview and graph (default: repo folder name)")
    ap.add_argument("--force-templates", action="store_true", help="Refresh executor-side template files")
    ap.add_argument("--no-agent-files", action="store_true", help="Do not touch AGENTS.md / CLAUDE.md")
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    if not repo.exists():
        repo.mkdir(parents=True)
        print(f"created {repo}")
    dest = repo / "handover"
    name = args.name or repo.name
    created, skipped, refreshed = [], [], []
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    for src in sorted(TEMPLATES.rglob("*")):
        if src.is_dir():
            continue
        rel = src.relative_to(TEMPLATES).as_posix()
        out = dest / rel
        if out.exists():
            if args.force_templates and rel not in OWNED and is_template_refreshable(rel):
                backup = dest / ".run" / "backup" / stamp / rel
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(out, backup)
                shutil.copy2(src, out)
                refreshed.append(rel)
            else:
                skipped.append(rel)
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix in {".md", ".json"}:
            write_text(out, read_text(src).replace("{{APP_NAME}}", name))
        else:
            shutil.copy2(src, out)
        created.append(rel)

    (dest / "cards").mkdir(parents=True, exist_ok=True)

    gitignore = repo / ".gitignore"
    existing = read_text(gitignore) if gitignore.exists() else ""
    if "handover/.run/" not in existing:
        sep = "" if existing == "" or existing.endswith("\n") else "\n"
        write_text(gitignore, existing + sep + "# deepseek-handover run artifacts (logs, prompts)\nhandover/.run/\n")
        print("updated .gitignore (handover/.run/)")

    if not args.no_agent_files:
        for fname in ("AGENTS.md", "CLAUDE.md"):
            p = repo / fname
            text = read_text(p) if p.exists() else ""
            if AGENT_MARK in text:
                continue
            sep = "" if text == "" else ("\n" if text.endswith("\n") else "\n\n")
            write_text(p, text + sep + AGENT_SECTION)
            print(f"{'updated' if text else 'created'} {fname} (executor pointer)")

    for label, items in (("created", created), ("refreshed", refreshed), ("kept existing", skipped)):
        if items:
            print(f"{label}: {len(items)} file(s)")
            for i in items:
                print(f"  handover/{i}")
    if not (repo / ".git").exists():
        print("note: this folder is not a git repository yet. The run loop needs one: git init")
    print("next: write 00-OVERVIEW.md, the contract files and TASK-GRAPH.json, then run sync_cards.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
