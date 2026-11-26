# S001: Prove JsonNoteStore satisfies the NoteStore contract

<!-- BEGIN GENERATED SCOPE -->
| Field | Value |
|---|---|
| Card | S001 (seam), phase 3 |
| Depends on | C2 |
| Effort | high |
| Budget | 3 non-test files, ~300 changed lines, 40 turns, 3 fix attempts |
| Seam | S001: storage -> core (contract-test): JsonNoteStore |
| Requirements | R1 |

**Create:** `tests/integration/json-store.contract.test.ts`

**Modify:** none

**Read only:** `src/storage/json-store.ts`, `src/contracts/note-store.contract.ts`

**Forbidden:** every contract file (`src/contracts/notes.ts`, `src/contracts/cli.ts`, `src/contracts/fakes.ts`, `src/contracts/note-store.contract.ts`), everything under `handover/` except PROGRESS.md and BLOCKED.md.

**Verify** (run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card S001`):

1. `node --test --test-reporter=tap tests/integration/json-store.contract.test.ts` -> exit 0, output contains `# pass 4`, output contains `# fail 0`
<!-- END GENERATED SCOPE -->

## Goal

The shared NoteStore contract suite runs against the real `JsonNoteStore` and passes (4 tests).

## Context

Seam storage → core (contract-test). T002 built `JsonNoteStore`; T003 built the service that will
receive it through the `NoteStore` port. This card only adds a test file; it changes no source.

## Contracts (do not modify)

```ts
// src/contracts/note-store.contract.ts
export function runNoteStoreContract(name: string, makeStore: () => Promise<NoteStore>): void {
```

The suite needs a store over EMPTY storage for each test: a file path that does not exist yet.

## Touch list

### tests/integration/json-store.contract.test.ts (create)

```ts
import { after } from "node:test";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { runNoteStoreContract } from "../../src/contracts/note-store.contract.ts";
import { JsonNoteStore } from "../../src/storage/json-store.ts";

const dir = mkdtempSync(join(tmpdir(), "notes-contract-"));
after(() => rmSync(dir, { recursive: true, force: true }));

let n = 0;
runNoteStoreContract("JsonNoteStore", async () => {
  n += 1;
  return new JsonNoteStore(join(dir, `store-${n}`, "notes.json"));
});
```

No other file changes. There is no anchor in this card: it only creates the file above.

## Steps

1. Create `tests/integration/json-store.contract.test.ts` with exactly the content in the touch list.
2. Run the gate (see Verify).
3. If a contract test fails, the defect is in `src/storage/json-store.ts`, which this card may not
   edit: STOP and write a BLOCKED entry naming the failing test.

## Acceptance criteria

- WHEN the contract suite runs against JsonNoteStore THE SYSTEM SHALL pass all 4 tests. (test: "NoteStore contract: JsonNoteStore")

## Verify

Run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card S001`.
The last line must be `GATE PASS S001`. On `GATE FAIL S001 <step>`, open the log the gate names
under `handover/.run/logs/`, fix inside your files only, and run the gate again.

## Do NOT

- Do not edit `src/storage/json-store.ts` or any other existing file.
- Do not edit any file under `src/contracts/` or anything under `handover/` except PROGRESS.md and BLOCKED.md.
- Do not change the test content given in the touch list.

## Done when

- `verify.ps1 -Card S001` prints `GATE PASS S001`.
- Only `tests/integration/json-store.contract.test.ts` was created.
- Your report is appended to `handover/PROGRESS.md`.

## Report

Append to `handover/PROGRESS.md` under `## Log`:

```markdown
### S001: Prove JsonNoteStore satisfies the NoteStore contract
- Result: GATE PASS | GATE FAIL <step>
- Files changed: <list>
- Commands run: <command> -> <result>
- Deviations: none | <each choice this card did not dictate>
- Learnings: none | <one line>
```
