"""Shared helpers for the deepseek-handover planner scripts (stdlib only, Python 3.9+)."""
from __future__ import annotations

import hashlib
import json
import re
from collections import OrderedDict
from pathlib import Path

BEGIN_MARK = "<!-- BEGIN GENERATED SCOPE -->"
END_MARK = "<!-- END GENERATED SCOPE -->"

CARD_TYPES = ("skeleton", "build", "seam", "checkpoint", "fix")
SEAM_TYPES = ("register", "wire-call", "compose", "provider", "adapt", "contract-test", "env-config")
EFFORTS = ("low", "high", "max")
ID_PATTERNS = {
    "skeleton": r"^T\d{3}[a-z]?$",
    "build": r"^T\d{3}[a-z]?$",
    "seam": r"^S\d{3}[a-z]?$",
    "checkpoint": r"^C\d+[a-z]?$",
    "fix": r"^F\d{3}[a-z]?$",
}

LANG_BY_EXT = {
    ".ts": "ts", ".tsx": "tsx", ".js": "js", ".mjs": "js", ".cjs": "js", ".jsx": "jsx",
    ".rs": "rust", ".cs": "csharp", ".py": "python", ".go": "go", ".java": "java",
    ".sql": "sql", ".json": "json", ".yaml": "yaml", ".yml": "yaml", ".toml": "toml",
    ".css": "css", ".scss": "scss", ".ps1": "powershell", ".psm1": "powershell",
    ".graphql": "graphql", ".proto": "proto", ".md": "markdown",
}

TEST_PATTERNS = (
    re.compile(r"(^|/)(tests?|__tests__|spec)/"),
    re.compile(r"\.(test|spec)\.[A-Za-z0-9]+$"),
    re.compile(r"\.stories\.[A-Za-z0-9]+$"),
    re.compile(r"(^|/)[^/]*Tests?\.cs$"),
    re.compile(r"_test\.(go|py|rs)$"),
)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def load_json(path: Path):
    return json.loads(read_text(path), object_pairs_hook=OrderedDict)


def dump_json(path: Path, data) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def handover_paths(handover_dir: str | Path):
    hd = Path(handover_dir).resolve()
    if not (hd / "TASK-GRAPH.json").exists():
        raise SystemExit(f"No TASK-GRAPH.json in {hd}. Pass the handover directory (.../repo/handover).")
    return hd, hd.parent


def normalized_hash(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    return "sha256:" + hashlib.sha256(data).hexdigest()


def as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return [v for v in value if v not in (None, "")]
    return [value]


def is_test_path(path: str) -> bool:
    p = path.replace("\\", "/")
    return any(rx.search(p) for rx in TEST_PATTERNS)


def glob_to_regex(glob: str) -> re.Pattern:
    g = glob.replace("\\", "/").replace("**", "*")
    parts = [re.escape(p) for p in g.split("*")]
    return re.compile("^" + ".*".join(parts) + "$", re.IGNORECASE)


def path_matches(path: str, globs) -> bool:
    p = path.replace("\\", "/")
    return any(glob_to_regex(g).match(p) for g in as_list(globs))


def fence_for(content: str) -> str:
    longest = max((len(m) for m in re.findall(r"`+", content)), default=0)
    return "`" * max(3, longest + 1)


def card_effort(graph, card) -> str:
    return card.get("effort") or graph.get("executor", {}).get("default_effort", "high")


def card_budget(graph, card) -> dict:
    ex = graph.get("executor", {})
    b = OrderedDict(
        max_files=3,
        max_changed_loc=300,
        max_turns=ex.get("max_turns", 40),
        max_attempts=ex.get("max_attempts", 3),
    )
    b.update(card.get("budget") or {})
    return b


def phase_scope_files(graph, card) -> list:
    """Files a checkpoint with scope 'phase' may fix: everything its phase created or modified."""
    contracts = set(as_list(graph.get("contracts", {}).get("files")))
    out = []
    for c in graph.get("cards", []):
        if c is card or c.get("phase") != card.get("phase") or c.get("type") == "checkpoint":
            continue
        files = c.get("files", {})
        for f in as_list(files.get("create")) + as_list(files.get("modify")):
            if f not in contracts and f not in out:
                out.append(f)
    return sorted(out)


def build_scope_block(graph, card) -> str:
    files = card.get("files", {})
    contracts = as_list(graph.get("contracts", {}).get("files"))
    budget = card_budget(graph, card)

    def fmt(items):
        items = as_list(items)
        return ", ".join(f"`{i}`" for i in items) if items else "none"

    deps = as_list(card.get("depends_on"))
    lines = [
        BEGIN_MARK,
        "| Field | Value |",
        "|---|---|",
        f"| Card | {card['id']} ({card.get('type')}), phase {card.get('phase')} |",
        f"| Depends on | {', '.join(deps) if deps else 'none'} |",
        f"| Effort | {card_effort(graph, card)} |",
        f"| Budget | {budget['max_files']} non-test files, ~{budget['max_changed_loc']} changed lines, "
        f"{budget['max_turns']} turns, {budget['max_attempts']} fix attempts |",
    ]
    if card.get("type") == "seam":
        entries = [s for s in graph.get("seams", []) if s.get("card", s.get("id")) == card["id"]]
        for s in entries:
            lines.append(
                f"| Seam | {s.get('id')}: {s.get('producer')} -> {s.get('consumer')} "
                f"({s.get('type')}): {', '.join(as_list(s.get('symbols')))} |"
            )
    if card.get("requirements"):
        lines.append(f"| Requirements | {', '.join(as_list(card.get('requirements')))} |")
    lines += [
        "",
        f"**Create:** {fmt(files.get('create'))}",
        "",
        f"**Modify:** {fmt(files.get('modify'))}",
        "",
        f"**Read only:** {fmt(files.get('read_only'))}",
        "",
        "**Forbidden:** every contract file ("
        + (", ".join(f"`{c}`" for c in contracts) if contracts else "none yet")
        + "), everything under `handover/` except PROGRESS.md and BLOCKED.md"
        + (", " + fmt(files.get("forbidden")) if as_list(files.get("forbidden")) else "")
        + ".",
        "",
        f"**Verify** (run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card {card['id']}`):",
        "",
    ]
    for n, item in enumerate(as_list(card.get("verify")), 1):
        exp = [f"exit {item.get('expect_exit', 0)}"]
        for s in as_list(item.get("expect_contains")):
            exp.append(f"output contains `{s}`")
        for s in as_list(item.get("expect_not_contains")):
            exp.append(f"output does not contain `{s}`")
        lines.append(f"{n}. `{item.get('cmd')}` -> " + ", ".join(exp))
    lines.append(END_MARK)
    return "\n".join(lines)


def render_contracts_md(graph, repo: Path) -> str:
    out = [
        "# Contracts",
        "",
        "> Generated by `sync_cards.py` from TASK-GRAPH.json -> contracts.files. Do not edit by hand.",
        "> These files are frozen for the executor: use these names exactly and never edit them.",
        "",
    ]
    for rel in as_list(graph.get("contracts", {}).get("files")):
        p = repo / rel
        out.append(f"## {rel}")
        out.append("")
        if not p.exists():
            out.append("(missing)")
            out.append("")
            continue
        content = read_text(p).replace("\r\n", "\n").rstrip("\n")
        fence = fence_for(content)
        out.append(fence + LANG_BY_EXT.get(p.suffix.lower(), ""))
        out.append(content)
        out.append(fence)
        out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


def replace_scope_block(text: str, block: str):
    """Return (new_text, had_markers)."""
    start = text.find(BEGIN_MARK)
    end = text.find(END_MARK)
    if start != -1 and end != -1 and end > start:
        return text[:start] + block + text[end + len(END_MARK):], True
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("# "):
            return "\n".join(lines[: i + 1] + ["", block] + lines[i + 1:]), False
    return block + "\n\n" + text, False


def extract_scope_block(text: str) -> str | None:
    start = text.find(BEGIN_MARK)
    end = text.find(END_MARK)
    if start == -1 or end == -1 or end < start:
        return None
    return text[start:end + len(END_MARK)]
