# C2: Phase 2 checkpoint: every module passes its unit tests

<!-- BEGIN GENERATED SCOPE -->
| Field | Value |
|---|---|
| Card | C2 (checkpoint), phase 2 |
| Depends on | T002, T003, T004, T005 |
| Effort | high |
| Budget | 3 non-test files, ~300 changed lines, 40 turns, 3 fix attempts |

**Create:** none

**Modify:** `src/cli/format.ts`, `src/cli/parse-args.ts`, `src/core/notes-service.ts`, `src/storage/json-store.ts`, `tests/cli/format.test.ts`, `tests/cli/parse-args.test.ts`, `tests/core/notes-service.test.ts`, `tests/storage/json-store.test.ts`

**Read only:** none

**Forbidden:** every contract file (`src/contracts/notes.ts`, `src/contracts/cli.ts`, `src/contracts/fakes.ts`, `src/contracts/note-store.contract.ts`), everything under `handover/` except PROGRESS.md and BLOCKED.md.

**Verify** (run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card C2`):

1. `node --test --test-reporter=tap tests/skeleton.test.ts tests/storage/json-store.test.ts tests/core/notes-service.test.ts tests/cli/parse-args.test.ts tests/cli/format.test.ts` -> exit 0, output contains `# pass 30`, output contains `# fail 0`
<!-- END GENERATED SCOPE -->

## Goal

Prove every module works on its own: all unit tests plus the skeleton test pass together (30 tests).

## Phase summary

| Card | Delivered |
|---|---|
| T002 | JsonNoteStore load/save |
| T003 | NotesService add/list/search/remove |
| T004 | parseArgs |
| T005 | formatNotes |

## Verify

Run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card C2`.
The last line must be `GATE PASS C2`. On `GATE FAIL C2 <step>`, open the log the gate names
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

- `verify.ps1 -Card C2` prints `GATE PASS C2`.
- No file changed, or only files listed under Modify.
- Your report is appended to `handover/PROGRESS.md`.

## Report

Append to `handover/PROGRESS.md` under `## Log`:

```markdown
### C2: Phase 2 checkpoint: every module passes its unit tests
- Result: GATE PASS | GATE FAIL <step>
- Files changed: <list>
- Commands run: <command> -> <result>
- Deviations: none | <each choice this card did not dictate>
- Learnings: none | <one line>
```
