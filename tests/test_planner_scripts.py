"""Tests for the planner-side scripts (scaffold, sync, validate, status).

Run from the repo root:  python -m unittest discover -s tests -v
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "plugins" / "deepseek-handover" / "skills" / "deepseek-handover"
SCRIPTS = SKILL / "scripts"
EXAMPLE = SKILL / "assets" / "example" / "notes-cli"


def run(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args], capture_output=True, text=True)


class ExampleRepo:
    """A temp copy of the worked example, scaffolded like a real target repo."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "notes-cli"
        shutil.copytree(EXAMPLE, self.repo)
        r = run("scaffold.py", str(self.repo))
        assert r.returncode == 0, r.stdout + r.stderr
        self.hd = self.repo / "handover"

    def graph(self):
        return json.loads((self.hd / "TASK-GRAPH.json").read_text(encoding="utf-8"))

    def save_graph(self, g):
        (self.hd / "TASK-GRAPH.json").write_text(json.dumps(g, indent=2), encoding="utf-8")

    def card(self, g, cid):
        return next(c for c in g["cards"] if c["id"] == cid)

    def validate(self):
        r = run("validate_handover.py", str(self.hd), "--json")
        return r.returncode, json.loads(r.stdout)

    def close(self):
        self.tmp.cleanup()


class ScaffoldTests(unittest.TestCase):
    def test_scaffold_creates_files_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as t:
            repo = Path(t) / "app"
            r = run("scaffold.py", str(repo), "--name", "demo")
            self.assertEqual(r.returncode, 0, r.stderr)
            hd = repo / "handover"
            for name in ("TASK-GRAPH.json", "EXECUTOR-RULES.md", "run-loop.ps1", "verify.ps1", "lib.ps1",
                         "init.ps1", "next-task.ps1", "loop.config.json", "PROGRESS.md", "BLOCKED.md",
                         "cards/_templates/build.md", "cards/_templates/seam.md", "cards/_templates/checkpoint.md"):
                self.assertTrue((hd / name).exists(), name)
            self.assertIn("handover/.run/", (repo / ".gitignore").read_text())
            self.assertIn("EXECUTOR-RULES.md", (repo / "AGENTS.md").read_text())
            self.assertIn('"name": "demo"', (hd / "TASK-GRAPH.json").read_text())
            (hd / "PROGRESS.md").write_text("mine\n", encoding="utf-8")
            (hd / "run-loop.ps1").write_text("old\n", encoding="utf-8")
            run("scaffold.py", str(repo))
            self.assertEqual((hd / "PROGRESS.md").read_text(), "mine\n")
            self.assertEqual((hd / "run-loop.ps1").read_text(), "old\n")
            run("scaffold.py", str(repo), "--force-templates")
            self.assertEqual((hd / "PROGRESS.md").read_text(), "mine\n", "ledgers are never refreshed")
            self.assertNotEqual((hd / "run-loop.ps1").read_text(), "old\n")
            backups = list((hd / ".run" / "backup").rglob("run-loop.ps1"))
            self.assertEqual(len(backups), 1, "refreshed templates are backed up first")
            self.assertEqual((repo / "AGENTS.md").read_text().count("deepseek-handover executor pointer"), 1)

    def test_loop_config_needs_no_api_key(self):
        with tempfile.TemporaryDirectory() as t:
            repo = Path(t) / "app"
            self.assertEqual(run("scaffold.py", str(repo)).returncode, 0)
            text = (repo / "handover" / "loop.config.json").read_text(encoding="utf-8")
            cfg = json.loads(text)
            self.assertEqual(cfg["harness"], "ide")
            self.assertEqual(cfg["harnesses"]["ide"]["mode"], "manual")
            self.assertIn("{PROMPT_FILE}", cfg["harnesses"]["ide"]["message"])
            for needle in ("${env:", "API_KEY", "AUTH_TOKEN", "BASE_URL"):
                self.assertNotIn(needle, text, "the handover must not require or pass credentials")
            for name, preset in cfg["harnesses"].items():
                self.assertFalse(preset.get("env"), f"preset {name} sets environment variables")
            readme = (repo / "handover" / "README.md").read_text(encoding="utf-8")
            self.assertNotIn("API_KEY", readme)


class ValidateExampleTests(unittest.TestCase):
    def setUp(self):
        self.ex = ExampleRepo()

    def tearDown(self):
        self.ex.close()

    def errors(self, items):
        return [i["message"] for i in items if i["level"] == "ERROR"]

    def test_example_is_clean(self):
        code, items = self.ex.validate()
        self.assertEqual(code, 0, items)
        self.assertEqual(items, [])

    def test_sync_is_idempotent(self):
        r = run("sync_cards.py", str(self.ex.hd))
        self.assertIn("already in sync", r.stdout)

    def test_cycle_is_an_error(self):
        g = self.ex.graph()
        self.ex.card(g, "T001")["depends_on"] = ["C3"]
        self.ex.save_graph(g)
        code, items = self.ex.validate()
        self.assertEqual(code, 1)
        self.assertTrue(any("cycle" in m for m in self.errors(items)), items)

    def test_unplanned_join_is_an_error(self):
        g = self.ex.graph()
        g["seams"] = [s for s in g["seams"] if s["id"] != "S002-core"]
        self.ex.save_graph(g)
        run("sync_cards.py", str(self.ex.hd))
        code, items = self.ex.validate()
        self.assertEqual(code, 1)
        self.assertTrue(any("no seam plans that join" in m for m in self.errors(items)), items)

    def test_physical_ordering_is_checked(self):
        g = self.ex.graph()
        self.ex.card(g, "T003")["files"]["read_only"].append("tests/e2e/cli.test.ts")
        self.ex.save_graph(g)
        run("sync_cards.py", str(self.ex.hd))
        code, items = self.ex.validate()
        self.assertEqual(code, 1)
        self.assertTrue(any("not an ancestor" in m for m in self.errors(items)), items)

    def test_contract_edit_after_sync_is_an_error(self):
        p = self.ex.repo / "src" / "contracts" / "notes.ts"
        p.write_text(p.read_text(encoding="utf-8") + "\n// changed\n", encoding="utf-8")
        code, items = self.ex.validate()
        self.assertEqual(code, 1)
        self.assertTrue(any("changed since the last sync" in m for m in self.errors(items)), items)

    def test_stale_scope_block_is_an_error(self):
        g = self.ex.graph()
        self.ex.card(g, "T005")["verify"][0]["cmd"] += " "
        self.ex.save_graph(g)
        code, items = self.ex.validate()
        self.assertEqual(code, 1)
        self.assertTrue(any("scope block is stale" in m for m in self.errors(items)), items)

    def test_checkpoint_must_cover_its_phase(self):
        g = self.ex.graph()
        self.ex.card(g, "C2")["depends_on"] = ["T002", "T003", "T004"]
        self.ex.save_graph(g)
        run("sync_cards.py", str(self.ex.hd))
        code, items = self.ex.validate()
        self.assertEqual(code, 1)
        self.assertTrue(any("does not depend on phase card" in m for m in self.errors(items)), items)

    def test_contract_file_in_scope_is_an_error(self):
        g = self.ex.graph()
        self.ex.card(g, "T004")["files"]["modify"].append("src/contracts/cli.ts")
        self.ex.save_graph(g)
        run("sync_cards.py", str(self.ex.hd))
        code, items = self.ex.validate()
        self.assertEqual(code, 1)
        self.assertTrue(any("contract file" in m for m in self.errors(items)), items)

    def test_too_many_files_is_an_error(self):
        g = self.ex.graph()
        self.ex.card(g, "T005")["files"]["modify"] += ["src/cli/parse-args.ts", "src/cli/main.ts", "src/core/notes-service.ts"]
        self.ex.save_graph(g)
        run("sync_cards.py", str(self.ex.hd))
        code, items = self.ex.validate()
        self.assertEqual(code, 1)
        self.assertTrue(any("exceed max_files" in m for m in self.errors(items)), items)

    def test_decision_words_warn(self):
        p = self.ex.hd / "cards" / "T005-format-notes.md"
        text = p.read_text(encoding="utf-8").replace("## Goal\n", "## Goal\n\nChoose an appropriate format as needed.\n")
        p.write_text(text, encoding="utf-8")
        code, items = self.ex.validate()
        self.assertEqual(code, 0)
        warns = [i["message"] for i in items if i["level"] == "WARN"]
        self.assertGreaterEqual(len([w for w in warns if "decision word" in w]), 1, items)

    def test_missing_heading_is_an_error(self):
        p = self.ex.hd / "cards" / "T004-parse-args.md"
        p.write_text(p.read_text(encoding="utf-8").replace("## Do NOT\n", "## Avoid\n"), encoding="utf-8")
        code, items = self.ex.validate()
        self.assertEqual(code, 1)
        self.assertTrue(any("missing heading '## Do NOT'" in m for m in self.errors(items)), items)


class StatusTests(unittest.TestCase):
    def test_status_and_reset(self):
        ex = ExampleRepo()
        try:
            r = run("status.py", str(ex.hd))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Next ready card: T001", r.stdout)
            (ex.hd / "STATE.json").write_text(json.dumps(
                {"schema": "deepseek-handover/state-v1",
                 "cards": {"T001": {"status": "passed", "sessions": 1},
                           "C1": {"status": "blocked", "sessions": 2}}}), encoding="utf-8")
            with open(ex.hd / "BLOCKED.md", "a", encoding="utf-8") as fh:
                fh.write("\n## C1: Phase 1 checkpoint\n- Status: open\n- Raised by: loop\n")
            r = run("status.py", str(ex.hd))
            self.assertIn("C1: Phase 1 checkpoint", r.stdout)
            self.assertIn("Next ready card: none", r.stdout)
            r = run("status.py", str(ex.hd), "--reset", "C1")
            self.assertEqual(r.returncode, 0, r.stderr)
            state = json.loads((ex.hd / "STATE.json").read_text(encoding="utf-8"))
            self.assertEqual(state["cards"]["C1"]["status"], "todo")
            self.assertEqual(state["cards"]["C1"]["sessions"], 2)
            self.assertIn("Next ready card: C1", run("status.py", str(ex.hd)).stdout)
        finally:
            ex.close()


if __name__ == "__main__":
    unittest.main()
