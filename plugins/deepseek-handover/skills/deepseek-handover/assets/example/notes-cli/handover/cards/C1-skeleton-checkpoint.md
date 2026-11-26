# C1: Phase 1 checkpoint: skeleton is green

<!-- BEGIN GENERATED SCOPE -->
| Field | Value |
|---|---|
| Card | C1 (checkpoint), phase 1 |
| Depends on | T001 |
| Effort | high |
| Budget | 3 non-test files, ~300 changed lines, 40 turns, 3 fix attempts |

**Create:** none

**Modify:** `.gitignore`, `package.json`, `src/cli/bin.ts`, `src/cli/format.ts`, `src/cli/main.ts`, `src/cli/parse-args.ts`, `src/core/notes-service.ts`, `src/storage/json-store.ts`, `tests/skeleton.test.ts`, `tsconfig.json`

**Read only:** none

**Forbidden:** every contract file (`src/contracts/notes.ts`, `src/contracts/cli.ts`, `src/contracts/fakes.ts`, `src/contracts/note-store.contract.ts`), everything under `handover/` except PROGRESS.md and BLOCKED.md.

**Verify** (run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card C1`):

1. `node --test --test-reporter=tap tests/skeleton.test.ts` -> exit 0, output contains `# pass 6`, output contains `# fail 0`
<!-- END GENERATED SCOPE -->

## Goal

Prove the skeleton is green from a fresh session: the skeleton test passes (6 tests).

## Phase summary

| Card | Delivered |
|---|---|
| T001 | Stubs for every module, seam anchors in main.ts, skeleton test |

## Verify

Run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card C1`.
The last line must be `GATE PASS C1`. On `GATE FAIL C1 <step>`, open the log the gate names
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

- `verify.ps1 -Card C1` prints `GATE PASS C1`.
- No file changed, or only files listed under Modify.
- Your report is appended to `handover/PROGRESS.md`.

## Report

Append to `handover/PROGRESS.md` under `## Log`:

```markdown
### C1: Phase 1 checkpoint: skeleton is green
- Result: GATE PASS | GATE FAIL <step>
- Files changed: <list>
- Commands run: <command> -> <result>
- Deviations: none | <each choice this card did not dictate>
- Learnings: none | <one line>
```
