#!/usr/bin/env python3
"""Build dist/deepseek-handover.zip for uploading to Claude (Customize > Skills > Upload a skill).

The zip contains the skill folder at its root (deepseek-handover/SKILL.md, ...), which is the
layout claude.ai expects. Usage, from the repo root:  python tools/package_skill.py
"""
from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "plugins" / "deepseek-handover" / "skills" / "deepseek-handover"
OUT = ROOT / "dist" / "deepseek-handover.zip"
SKIP_PARTS = {"__pycache__", ".run", ".git"}
ALLOWED_FRONTMATTER = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


def check_frontmatter() -> None:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise SystemExit("SKILL.md has no frontmatter")
    keys = {line.split(":", 1)[0].strip() for line in m.group(1).splitlines() if ":" in line and not line.startswith(" ")}
    bad = keys - ALLOWED_FRONTMATTER
    if bad:
        raise SystemExit(f"frontmatter keys not accepted by claude.ai uploads: {sorted(bad)}")
    desc = re.search(r"^description:\s*(.*)$", m.group(1), re.M)
    if not desc or len(desc.group(1)) > 1024:
        raise SystemExit("description missing or longer than 1024 characters")
    lines = text.count("\n")
    if lines > 500:
        raise SystemExit(f"SKILL.md has {lines} lines; keep it under 500")
    print(f"SKILL.md ok: {lines} lines, description {len(desc.group(1))} chars, keys {sorted(keys)}")


def main() -> int:
    check_frontmatter()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(SKILL.rglob("*")):
            if p.is_dir() or SKIP_PARTS & set(p.relative_to(SKILL).parts) or p.suffix == ".pyc":
                continue
            arc = Path("deepseek-handover") / p.relative_to(SKILL)
            zf.write(p, arc.as_posix())
            count += 1
    print(f"wrote {OUT.relative_to(ROOT)} ({count} files, {OUT.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
