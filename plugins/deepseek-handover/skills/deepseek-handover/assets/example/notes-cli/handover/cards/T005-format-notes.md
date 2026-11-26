# T005: Implement formatNotes

<!-- BEGIN GENERATED SCOPE -->
| Field | Value |
|---|---|
| Card | T005 (build), phase 2 |
| Depends on | C1 |
| Effort | low |
| Budget | 3 non-test files, ~300 changed lines, 40 turns, 3 fix attempts |
| Requirements | R3 |

**Create:** `tests/cli/format.test.ts`

**Modify:** `src/cli/format.ts`

**Read only:** `src/contracts/cli.ts`

**Forbidden:** every contract file (`src/contracts/notes.ts`, `src/contracts/cli.ts`, `src/contracts/fakes.ts`, `src/contracts/note-store.contract.ts`), everything under `handover/` except PROGRESS.md and BLOCKED.md, `package.json`.

**Verify** (run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card T005`):

1. `node --test --test-reporter=tap tests/cli/format.test.ts` -> exit 0, output contains `# pass 2`, output contains `# fail 0`
<!-- END GENERATED SCOPE -->

## Goal

`formatNotes(notes)` in `src/cli/format.ts` renders notes exactly as the contract specifies,
passing `tests/cli/format.test.ts` (2 tests).

## Context

Module cli. T001 created the stub. Seam S002 will call `formatNotes` from `main` for `list` and
`search` output.

## Contracts (do not modify)

```ts
// src/contracts/cli.ts
/**
 * formatNotes(notes):
 * - [] -> "No notes."
 * - otherwise one line per note, in the given order, joined by "\n", no trailing newline:
 *   `${note.id.slice(0, 8)}  ${note.createdAt.slice(0, 10)}  ${note.text}` followed by `  #${tag}` for each tag.
 *   Example: "00000001  2026-01-01  buy milk  #shopping  #home"
 */
export type FormatNotes = (notes: Note[]) => string;
```

## Current state

`src/cli/format.ts`:

```ts
import type { FormatNotes } from "../contracts/cli.ts";

/** Output formatter. Implemented in T005. */
export const formatNotes: FormatNotes = (_notes) => {
  throw new Error("NotImplemented: formatNotes (T005)");
};
```

## Steps

1. Create `tests/cli/format.test.ts` with exactly this content:

```ts
import { test } from "node:test";
import assert from "node:assert/strict";
import { formatNotes } from "../../src/cli/format.ts";

test("empty list", () => {
  assert.equal(formatNotes([]), "No notes.");
});

test("one line per note with tags", () => {
  const out = formatNotes([
    { id: "00000001-0000-4000-8000-000000000000", text: "buy milk", tags: ["shopping", "home"], createdAt: "2026-01-01T00:00:01.000Z" },
    { id: "00000002-0000-4000-8000-000000000000", text: "call mum", tags: [], createdAt: "2026-01-02T00:00:02.000Z" },
  ]);
  assert.equal(out, "00000001  2026-01-01  buy milk  #shopping  #home\n00000002  2026-01-02  call mum");
});
```

2. In `src/cli/format.ts`, replace the body of `formatNotes` (rename `_notes` to `notes`):
   - If `notes.length === 0` return `"No notes."`.
   - Otherwise map each note `n` to
     `` `${n.id.slice(0, 8)}  ${n.createdAt.slice(0, 10)}  ${n.text}` + n.tags.map((t) => `  #${t}`).join("") ``
     and join the lines with `"\n"`.
3. Run the gate (see Verify).

## Acceptance criteria

- WHEN there are no notes THE SYSTEM SHALL return `No notes.`. (test: "empty list")
- WHEN there are notes THE SYSTEM SHALL return one line per note with two-space separators and tags. (test: "one line per note with tags")

## Verify

Run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card T005`.
The last line must be `GATE PASS T005`. On `GATE FAIL T005 <step>`, open the log the gate names
under `handover/.run/logs/`, fix inside your files only, and run the gate again.

## Do NOT

- Do not edit any file under `src/contracts/` or anything under `handover/` except PROGRESS.md and BLOCKED.md.
- Do not add dependencies or edit `package.json`.
- Do not delete, skip or weaken any test.
- Use `import type { ... }` for type-only imports (Note, NoteStore, CreateNotesService, ParseArgs,
  FormatNotes, Main). A plain `import { Note }` fails at runtime under Node type stripping.
- Keep the `.ts` extension on every relative import.
- Do not add a trailing newline to the output.

## Done when

- `verify.ps1 -Card T005` prints `GATE PASS T005`.
- Only `src/cli/format.ts` and `tests/cli/format.test.ts` changed.
- Your report is appended to `handover/PROGRESS.md`.

## Report

Append to `handover/PROGRESS.md` under `## Log`:

```markdown
### T005: Implement formatNotes
- Result: GATE PASS | GATE FAIL <step>
- Files changed: <list>
- Commands run: <command> -> <result>
- Deviations: none | <each choice this card did not dictate>
- Learnings: none | <one line>
```
