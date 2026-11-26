# C3: Phase 3 checkpoint: full suite and CLI smoke test

<!-- BEGIN GENERATED SCOPE -->
| Field | Value |
|---|---|
| Card | C3 (checkpoint), phase 3 |
| Depends on | S001, S002 |
| Effort | high |
| Budget | 3 non-test files, ~300 changed lines, 40 turns, 3 fix attempts |

**Create:** none

**Modify:** `src/cli/main.ts`, `tests/e2e/cli.test.ts`, `tests/integration/json-store.contract.test.ts`

**Read only:** none

**Forbidden:** every contract file (`src/contracts/notes.ts`, `src/contracts/cli.ts`, `src/contracts/fakes.ts`, `src/contracts/note-store.contract.ts`), everything under `handover/` except PROGRESS.md and BLOCKED.md.

**Verify** (run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card C3`):

1. `node --test --test-reporter=tap tests/skeleton.test.ts tests/storage/json-store.test.ts tests/core/notes-service.test.ts tests/cli/parse-args.test.ts tests/cli/format.test.ts tests/integration/json-store.contract.test.ts tests/e2e/cli.test.ts` -> exit 0, output contains `# pass 39`, output contains `# fail 0`
2. `node src/cli/bin.ts help` -> exit 0, output contains `notes search <query>`
<!-- END GENERATED SCOPE -->

## Goal

Prove the whole app works: all 39 tests pass and `node src/cli/bin.ts help` prints the help text.

## Phase summary

| Card | Delivered |
|---|---|
| S001 | JsonNoteStore passes the shared NoteStore contract suite |
| S002 | main composes store + service and dispatches every command; end-to-end tests |

## Verify

Run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card C3`.
The last line must be `GATE PASS C3`. On `GATE FAIL C3 <step>`, open the log the gate names
under `handover/.run/logs/`, fix inside your files only, and run the gate again.

## Allowed fixes

If a gate fails, fix code only inside the files listed under Modify in the scope block (the files
this phase created or changed), and only to make an existing test pass as written. If the fix needs
any other file, a contract change, or a test change, STOP and write a BLOCKED entry.

## Do NOT

- Do not add features, refactor, or change behaviour that already passes.
- Do not edit, skip or delete tests.
- Do not edit any file under `src/contracts/`, `package.json` or anything under `handover/` except PROGRESS.md and BLOCKED.md.

## Done when

- `verify.ps1 -Card C3` prints `GATE PASS C3`.
- No file changed, or only files listed under Modify.
- Your report is appended to `handover/PROGRESS.md`.

## Report

Append to `handover/PROGRESS.md` under `## Log`:

```markdown
### C3: Phase 3 checkpoint: full suite and CLI smoke test
- Result: GATE PASS | GATE FAIL <step>
- Files changed: <list>
- Commands run: <command> -> <result>
- Deviations: none | <each choice this card did not dictate>
- Learnings: none | <one line>
```
