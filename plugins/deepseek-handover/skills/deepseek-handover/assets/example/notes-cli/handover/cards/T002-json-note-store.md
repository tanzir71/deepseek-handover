# T002: Implement JsonNoteStore

<!-- BEGIN GENERATED SCOPE -->
| Field | Value |
|---|---|
| Card | T002 (build), phase 2 |
| Depends on | C1 |
| Effort | high |
| Budget | 3 non-test files, ~300 changed lines, 40 turns, 3 fix attempts |
| Requirements | R1, R7 |

**Create:** `tests/storage/json-store.test.ts`

**Modify:** `src/storage/json-store.ts`

**Read only:** `src/contracts/notes.ts`

**Forbidden:** every contract file (`src/contracts/notes.ts`, `src/contracts/cli.ts`, `src/contracts/fakes.ts`, `src/contracts/note-store.contract.ts`), everything under `handover/` except PROGRESS.md and BLOCKED.md, `package.json`.

**Verify** (run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card T002`):

1. `node --test --test-reporter=tap tests/storage/json-store.test.ts` -> exit 0, output contains `# pass 5`, output contains `# fail 0`
<!-- END GENERATED SCOPE -->

## Goal

`JsonNoteStore` in `src/storage/json-store.ts` reads and writes the note list as one JSON file and
passes `tests/storage/json-store.test.ts` (5 tests).

## Context

Module storage. T001 created the stub. Seam S001 will later run the shared contract suite against
this class, and seam S002 will construct it in `main`. Do not touch either of those here.

## Contracts (do not modify)

```ts
// src/contracts/notes.ts
/** Error codes and their exact user-visible messages. */
export const NOTES_ERRORS = {
  EMPTY_TEXT: "Note text must not be empty.",
  EMPTY_QUERY: "Search query must not be empty.",
  NOT_FOUND: "No note with that id.",
  CORRUPT_DATA: "Data file is corrupt.",
} as const;

export type NotesErrorCode = keyof typeof NOTES_ERRORS;
```

```ts
// src/contracts/notes.ts
/** Port: persistence for the whole note list. */
export interface NoteStore {
  /**
   * Returns all stored notes in stored order.
   * - If the data file does not exist, returns [].
   * - If the file exists but is not valid JSON or not a JSON array, throws new NotesError("CORRUPT_DATA").
   */
  load(): Promise<Note[]>;
  /**
   * Replaces the stored list with `notes`.
   * Writes JSON.stringify(notes, null, 2) + "\n". Creates the parent directory if it is missing.
   */
  save(notes: Note[]): Promise<void>;
}
```

`NotesError` is exported from the same file: `new NotesError("CORRUPT_DATA")`.

## Current state

`src/storage/json-store.ts`:

```ts
import type { Note, NoteStore } from "../contracts/notes.ts";

/** NoteStore backed by one JSON file. Implemented in T002. */
export class JsonNoteStore implements NoteStore {
  readonly filePath: string;

  constructor(filePath: string) {
    this.filePath = filePath;
  }

  async load(): Promise<Note[]> {
    throw new Error("NotImplemented: JsonNoteStore.load (T002)");
  }

  async save(_notes: Note[]): Promise<void> {
    throw new Error("NotImplemented: JsonNoteStore.save (T002)");
  }
}
```

## Steps

1. Create `tests/storage/json-store.test.ts` with exactly this content:

```ts
import { test, after } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { JsonNoteStore } from "../../src/storage/json-store.ts";
import { NotesError } from "../../src/contracts/notes.ts";

const dir = mkdtempSync(join(tmpdir(), "notes-store-"));
after(() => rmSync(dir, { recursive: true, force: true }));

const note = { id: "00000001-0000-4000-8000-000000000000", text: "buy milk", tags: ["shopping"], createdAt: "2026-01-01T00:00:01.000Z" };

test("load returns [] when the file is missing", async () => {
  const store = new JsonNoteStore(join(dir, "missing.json"));
  assert.deepEqual(await store.load(), []);
});

test("save writes pretty JSON with a trailing newline", async () => {
  const file = join(dir, "pretty.json");
  await new JsonNoteStore(file).save([note]);
  assert.equal(readFileSync(file, "utf8"), JSON.stringify([note], null, 2) + "\n");
});

test("save creates a missing parent directory", async () => {
  const file = join(dir, "nested", "deeper", "notes.json");
  const store = new JsonNoteStore(file);
  await store.save([note]);
  assert.deepEqual(await store.load(), [note]);
});

test("load throws CORRUPT_DATA on invalid JSON", async () => {
  const file = join(dir, "bad.json");
  writeFileSync(file, "{not json", "utf8");
  await assert.rejects(new JsonNoteStore(file).load(), (e: unknown) => e instanceof NotesError && e.code === "CORRUPT_DATA");
});

test("load throws CORRUPT_DATA when the JSON is not an array", async () => {
  const file = join(dir, "object.json");
  writeFileSync(file, '{"a":1}', "utf8");
  await assert.rejects(new JsonNoteStore(file).load(), (e: unknown) => e instanceof NotesError && e.code === "CORRUPT_DATA");
});
```

2. In `src/storage/json-store.ts`, replace the import block with exactly:

```ts
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname } from "node:path";
import type { Note, NoteStore } from "../contracts/notes.ts";
import { NotesError } from "../contracts/notes.ts";
```

3. Implement `load()` in this order:
   1. `raw = await readFile(this.filePath, "utf8")` inside `try`. In the `catch`, if
      `(error as NodeJS.ErrnoException).code === "ENOENT"` return `[]`; otherwise rethrow.
   2. `JSON.parse(raw)` inside its own `try`; if it throws, `throw new NotesError("CORRUPT_DATA")`.
   3. If the parsed value is not an array (`!Array.isArray(data)`), `throw new NotesError("CORRUPT_DATA")`.
   4. Return the parsed value as `Note[]`.
4. Implement `save(notes)`:
   1. `await mkdir(dirname(this.filePath), { recursive: true });`
   2. `await writeFile(this.filePath, JSON.stringify(notes, null, 2) + "\n", "utf8");`
5. Keep the class name, the `readonly filePath` field and the constructor exactly as they are.
   Rename the `_notes` parameter of `save` to `notes`.
6. Run the gate (see Verify).

## Acceptance criteria

- WHILE the data file is missing THE SYSTEM SHALL load `[]`. (test: "load returns [] when the file is missing")
- WHEN notes are saved THE SYSTEM SHALL write pretty JSON with a trailing newline. (test: "save writes pretty JSON with a trailing newline")
- WHEN the parent directory is missing THE SYSTEM SHALL create it on save. (test: "save creates a missing parent directory")
- IF the file is not valid JSON THEN THE SYSTEM SHALL throw NotesError CORRUPT_DATA. (test: "load throws CORRUPT_DATA on invalid JSON")
- IF the JSON is not an array THEN THE SYSTEM SHALL throw NotesError CORRUPT_DATA. (test: "load throws CORRUPT_DATA when the JSON is not an array")

## Verify

Run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card T002`.
The last line must be `GATE PASS T002`. On `GATE FAIL T002 <step>`, open the log the gate names
under `handover/.run/logs/`, fix inside your files only, and run the gate again.

## Do NOT

- Do not edit any file under `src/contracts/` or anything under `handover/` except PROGRESS.md and BLOCKED.md.
- Do not add dependencies or edit `package.json`.
- Do not delete, skip or weaken any test.
- Use `import type { ... }` for type-only imports (Note, NoteStore, CreateNotesService, ParseArgs,
  FormatNotes, Main). A plain `import { Note }` fails at runtime under Node type stripping.
- Keep the `.ts` extension on every relative import.
- Do not import from `src/core/` or `src/cli/`.
- Do not validate the shape of each note; only check that the JSON value is an array.

## Done when

- `verify.ps1 -Card T002` prints `GATE PASS T002`.
- Only `src/storage/json-store.ts` and `tests/storage/json-store.test.ts` changed.
- Your report is appended to `handover/PROGRESS.md`.

## Report

Append to `handover/PROGRESS.md` under `## Log`:

```markdown
### T002: Implement JsonNoteStore
- Result: GATE PASS | GATE FAIL <step>
- Files changed: <list>
- Commands run: <command> -> <result>
- Deviations: none | <each choice this card did not dictate>
- Learnings: none | <one line>
```
