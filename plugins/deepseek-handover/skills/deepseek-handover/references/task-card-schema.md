# Task graph and card schema

Two artifacts describe every card:

- `handover/TASK-GRAPH.json`: machine fields (dependencies, files, verify commands, budgets).
  Scripts read it: `verify.ps1`, `next-task.ps1`, `run-loop.ps1`, `validate_handover.py`.
- `handover/cards/<ID>-<slug>.md`: the instructions the executor reads. `sync_cards.py` stamps
  a generated scope block into each card from the graph, so the card is self-contained and the
  graph stays the single source of truth for machine fields.

Status is not stored in either. The run loop writes it to `handover/STATE.json`.

## Contents
1. TASK-GRAPH.json top level
2. Card entries
3. Card markdown: sections per type
4. Inline vs reference, token budgets
5. Good and bad examples

---

## 1. TASK-GRAPH.json top level

```json
{
  "schema": "deepseek-handover/v1",
  "project": {
    "name": "notes-cli",
    "summary": "Command-line notes app with JSON storage",
    "stack": "node-ts",
    "requires": [ { "name": "node", "check": "node --version" } ],
    "init": [ { "cmd": "npm install", "when_exists": "package.json" } ]
  },
  "executor": { "model": "deepseek-flash", "default_effort": "high",
                "max_turns": 40, "max_attempts": 3 },
  "contracts": { "files": ["src/contracts/notes.ts"], "hashes": {} },
  "modules": [ { "name": "storage", "paths": ["src/storage/**"],
                 "provides": ["JsonNoteStore"], "consumes": [] } ],
  "seams": [ { "id": "S001", "producer": "storage", "consumer": "cli",
               "symbols": ["JsonNoteStore"], "type": "wire-call" } ],
  "phases": [ { "id": 1, "name": "Foundation" } ],
  "baseline": [ { "cmd": "node --test --test-reporter=tap tests/skeleton.test.ts" } ],
  "always_allowed": ["handover/PROGRESS.md", "handover/BLOCKED.md"],
  "protected": ["handover/TASK-GRAPH.json", "handover/cards/**", "handover/*.ps1",
                "handover/EXECUTOR-RULES.md", "handover/00-OVERVIEW.md",
                "handover/01-CONTRACTS.md", "handover/STATE.json", "handover/loop.config.json"],
  "cards": [ ]
}
```

| Field | Meaning |
|---|---|
| `project.requires` | Tools `init.ps1` checks with `check` (must exit 0). |
| `project.init` | Commands `init.ps1` runs before every loop. `when_exists` skips the command until that path exists (for example `npm install` before T001 creates `package.json`). |
| `executor.*` | Defaults for cards that do not set their own `effort` or `budget`. |
| `contracts.files` | Every contract source file. Implicitly forbidden to every card. |
| `contracts.hashes` | Written by `sync_cards.py`. The validator errors if a contract changed after the last sync. |
| `modules`, `seams` | See `planning-method.md` sections 3 and 8 and `seam-tasks.md`. |
| `baseline` | Commands the loop runs before resuming, once at least one card has passed. Usually the latest checkpoint's suite. Keep it fast. |
| `always_allowed` | Files any card may change (ledgers). |
| `protected` | Globs no card may change (the handover itself). Added to every card's forbidden list. |

## 2. Card entries

```json
{
  "id": "T003",
  "type": "build",
  "title": "Implement NotesService",
  "phase": 2,
  "file": "cards/T003-implement-notes-service.md",
  "module": "core",
  "requirements": ["R2", "R6"],
  "depends_on": ["C1"],
  "effort": "high",
  "parallel_safe": true,
  "budget": { "max_files": 3, "max_changed_loc": 300, "max_turns": 40, "max_attempts": 3 },
  "files": {
    "create": ["tests/core/notes-service.test.ts"],
    "modify": ["src/core/notes-service.ts"],
    "read_only": ["src/contracts/notes.ts", "src/contracts/fakes.ts"],
    "forbidden": ["package.json"]
  },
  "verify": [
    { "cmd": "node --test --test-reporter=tap tests/core/notes-service.test.ts", "expect_exit": 0,
      "expect_contains": ["# fail 0"], "timeout_sec": 120 }
  ]
}
```

| Field | Required | Notes |
|---|---|---|
| `id` | yes | `T###` build or skeleton, `S###` seam, `C#` checkpoint, `F###` fix. Suffix letters for delta cards (`T014a`). |
| `type` | yes | `skeleton`, `build`, `seam`, `checkpoint`, `fix`. |
| `title` | yes | Verb first, one concept. |
| `phase` | yes | Phase id from `phases`. |
| `file` | yes | Card markdown path relative to `handover/`. |
| `module` | build | Module the card builds. |
| `seam` | seam | Seam id; equals the card id. |
| `requirements` | no | EARS ids the card satisfies. |
| `depends_on` | yes | Direct prerequisites (may be empty only for the first card). |
| `effort` | no | `low`, `high` or `max`. See `deepseek-executor.md`. |
| `parallel_safe` | no | True only if no file overlap with any card that could be ready at the same time. |
| `budget` | no | Overrides executor defaults. `max_turns` is passed to the harness. |
| `files.create` | yes | New files. Each path is created by exactly one card. |
| `files.modify` | yes | Existing files the card edits. Must exist before the card runs. |
| `files.read_only` | no | Files the executor should read for context. Must exist before the card runs. |
| `files.forbidden` | no | Extra globs to forbid. Contract files and `protected` globs are added automatically. |
| `scope` | checkpoint | `"phase"` makes `sync_cards.py` fill `files.modify` with every file the phase created or modified, so the checkpoint can fix within them. |
| `verify` | yes | Ordered gate commands (see `verification-gates.md`). |

Verify item fields: `cmd` (required), `expect_exit` (default 0), `expect_contains` (strings that
must appear in the output), `expect_not_contains`, `shell` (`cmd` default, or `powershell`),
`timeout_sec` (default 300).

## 3. Card markdown: sections per type

Every card starts with `# <ID>: <title>`, then the generated scope block (leave the two marker
lines in place; `sync_cards.py` fills them), then these `##` headings in this order. The
validator checks the headings exactly.

**skeleton / build / fix**

| Heading | Content |
|---|---|
| `## Goal` | One sentence: the observable outcome. |
| `## Context` | 2-4 lines: where this fits, which cards come before and after. Information, not decisions. |
| `## Contracts (do not modify)` | The exact excerpts this card uses, pasted in fenced code blocks, with their file paths. |
| `## Current state` | What exists now: stub location and its current content (short excerpt, at most ~40 lines). |
| `## Steps` | Numbered, imperative. Each step names a file and a function, class or test. Code skeletons where the shape is not obvious. Skeleton cards give full file contents. Build cards should start with "Create `<test file>` with exactly this content" (planner-written tests). |
| `## Acceptance criteria` | EARS lines, each ending with the test that proves it: `(test: "add trims text")`. |
| `## Verify` | Tell the executor to run `verify.ps1 -Card <ID>` and how to read failures. |
| `## Do NOT` | Explicit forbidden moves for this card. |
| `## Done when` | All verify commands pass; no file outside the list changed; report appended. |
| `## Report` | The exact report template to append to `handover/PROGRESS.md`. |

**seam**: same as build, but `## Current state` is replaced by `## Touch list`: for each file,
the anchor string, the exact code to insert, and a before/after snippet (see `seam-tasks.md`).

**checkpoint**: `## Goal`, `## Phase summary` (cards in the phase and what they delivered),
`## Verify`, `## Allowed fixes` (only inside the phase's files; anything else goes to BLOCKED),
`## Do NOT`, `## Done when`, `## Report`.

## 4. Inline vs reference, token budgets

- Inline everything needed to write correct code: contract excerpts, signatures, the stub's
  current content, test names, exact strings, code skeletons.
- Reference (by path in `read_only`) only what the executor may consult but need not
  understand: the overview, a style example file.
- Budget: card text under ~6K tokens; rules + contracts prefix + card under ~15K tokens.
  The validator estimates tokens as characters / 4 and warns above these limits.
- `01-CONTRACTS.md` is in the executor's prompt prefix for every card. Keep contracts lean, and
  split very large contract sets per phase if the prefix passes ~8K tokens.

## 5. Good and bad examples

Steps:

```markdown
Bad:  3. Add search functionality to the service, handling edge cases appropriately.
Good: 3. In `src/core/notes-service.ts`, implement `search(query)`:
         - Trim `query`. If the result is empty, throw `new NotesError("EMPTY_QUERY")`.
         - Return notes whose `text` or any tag contains the query, case-insensitive
           (`toLowerCase()` on both sides), sorted by `createdAt` ascending.
```

Acceptance criteria:

```markdown
Bad:  - Search works correctly.
Good: - WHEN search("Milk") is called and a note "buy milk" exists THE SYSTEM SHALL return
        that note. (test: "search is case-insensitive")
      - IF search("   ") is called THEN THE SYSTEM SHALL throw NotesError with code
        EMPTY_QUERY. (test: "search rejects blank query")
```

Do NOT:

```markdown
Bad:  - Don't break anything.
Good: - Do not edit any file under src/contracts/.
      - Do not add dependencies or edit package.json.
      - Do not import from src/storage/ or src/cli/. Use the NoteStore passed to
        createNotesService.
      - Do not delete, skip or weaken any test.
```

Report template (copy into every card, with the id filled in):

```markdown
### T003: Implement NotesService
- Result: GATE PASS | GATE FAIL <step>
- Files changed: <list>
- Commands run: <command> -> <result>
- Deviations: none | <each choice the card did not dictate>
- Learnings: none | <one line for the Codebase Patterns section>
```
