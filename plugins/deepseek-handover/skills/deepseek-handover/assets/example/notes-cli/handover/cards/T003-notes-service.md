# T003: Implement NotesService

<!-- BEGIN GENERATED SCOPE -->
| Field | Value |
|---|---|
| Card | T003 (build), phase 2 |
| Depends on | C1 |
| Effort | high |
| Budget | 3 non-test files, ~300 changed lines, 40 turns, 3 fix attempts |
| Requirements | R2, R3, R4, R5, R6 |

**Create:** `tests/core/notes-service.test.ts`

**Modify:** `src/core/notes-service.ts`

**Read only:** `src/contracts/notes.ts`, `src/contracts/fakes.ts`

**Forbidden:** every contract file (`src/contracts/notes.ts`, `src/contracts/cli.ts`, `src/contracts/fakes.ts`, `src/contracts/note-store.contract.ts`), everything under `handover/` except PROGRESS.md and BLOCKED.md, `package.json`.

**Verify** (run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card T003`):

1. `node --test --test-reporter=tap tests/core/notes-service.test.ts` -> exit 0, output contains `# pass 10`, output contains `# fail 0`
<!-- END GENERATED SCOPE -->

## Goal

`createNotesService(store, deps)` in `src/core/notes-service.ts` returns a `NotesService` that
passes `tests/core/notes-service.test.ts` (10 tests) against the in-memory fake store.

## Context

Module core. T001 created the stub. The service only talks to the `NoteStore` port it receives;
seam S002 will inject the real `JsonNoteStore` later. Tests use `InMemoryNoteStore` and
`fixedDeps()` from the contracts.

## Contracts (do not modify)

```ts
// src/contracts/notes.ts
/** Optional dependencies for createNotesService, injected for deterministic tests. */
export interface NotesServiceDeps {
  /** Defaults to () => new Date(). */
  now?: () => Date;
  /** Defaults to () => crypto.randomUUID() (globalThis.crypto). */
  newId?: () => string;
}

/** Application service, implemented in src/core/notes-service.ts by createNotesService. */
export interface NotesService {
  /**
   * Trims `text`; if the result is empty throws new NotesError("EMPTY_TEXT").
   * Normalizes tags: trim each, remove one leading "#", lower-case, drop empty ones, drop duplicates (keep first).
   * Creates { id: newId(), text, tags, createdAt: now().toISOString() }, appends it to the stored list,
   * saves, and returns it.
   */
  add(text: string, tags?: string[]): Promise<Note>;
  /** Returns all notes sorted by createdAt ascending; notes with equal createdAt keep stored order. */
  list(): Promise<Note[]>;
  /**
   * Trims `query`; if the result is empty throws new NotesError("EMPTY_QUERY").
   * Let q = the trimmed query lower-cased with one leading "#" removed.
   * Returns notes whose lower-cased text contains q, or that have a tag equal to q, in list() order.
   */
  search(query: string): Promise<Note[]>;
  /**
   * Removes one note and returns it. Matching, on the trimmed argument:
   * 1. a note whose id equals it exactly; otherwise
   * 2. if it has at least 4 characters, the single note whose id starts with it.
   * Throws new NotesError("NOT_FOUND") if nothing matches or more than one note matches the prefix.
   */
  remove(idOrPrefix: string): Promise<Note>;
}

/** Signature of the factory exported as `createNotesService` from src/core/notes-service.ts. */
export type CreateNotesService = (store: NoteStore, deps?: NotesServiceDeps) => NotesService;
```

```ts
// src/contracts/fakes.ts
/**
 * Deterministic deps for createNotesService.
 * newId() returns "00000001-0000-4000-8000-000000000000", then "00000002-...", ...
 * now() returns 2026-01-01T00:00:01.000Z, then 2026-01-01T00:00:02.000Z, ...
 */
export function fixedDeps(): { now: () => Date; newId: () => string } {
  let n = 0;
  let t = 0;
  return {
    newId: () => {
      n += 1;
      return `${String(n).padStart(8, "0")}-0000-4000-8000-000000000000`;
    },
    now: () => {
```

## Current state

`src/core/notes-service.ts`:

```ts
import type { CreateNotesService } from "../contracts/notes.ts";

/** Application service factory. Implemented in T003. */
export const createNotesService: CreateNotesService = (_store, _deps) => {
  throw new Error("NotImplemented: createNotesService (T003)");
};
```

## Steps

1. Create `tests/core/notes-service.test.ts` with exactly this content:

```ts
import { test } from "node:test";
import assert from "node:assert/strict";
import { createNotesService } from "../../src/core/notes-service.ts";
import { InMemoryNoteStore, fixedDeps } from "../../src/contracts/fakes.ts";
import { NotesError } from "../../src/contracts/notes.ts";

function setup() {
  const store = new InMemoryNoteStore();
  return { store, service: createNotesService(store, fixedDeps()) };
}

const isCode = (code: string) => (e: unknown) => e instanceof NotesError && e.code === code;

test("add trims text and stores the note", async () => {
  const { store, service } = setup();
  const note = await service.add("  buy milk  ");
  assert.deepEqual(note, { id: "00000001-0000-4000-8000-000000000000", text: "buy milk", tags: [], createdAt: "2026-01-01T00:00:01.000Z" });
  assert.deepEqual(await store.load(), [note]);
});

test("add normalizes tags", async () => {
  const { service } = setup();
  const note = await service.add("x", [" #Home", "home", "", "Work "]);
  assert.deepEqual(note.tags, ["home", "work"]);
});

test("add rejects blank text", async () => {
  const { service } = setup();
  await assert.rejects(service.add("   "), isCode("EMPTY_TEXT"));
});

test("list sorts by createdAt and keeps stored order for ties", async () => {
  const store = new InMemoryNoteStore([
    { id: "b", text: "second", tags: [], createdAt: "2026-01-02T00:00:00.000Z" },
    { id: "a", text: "first", tags: [], createdAt: "2026-01-01T00:00:00.000Z" },
    { id: "c", text: "tie", tags: [], createdAt: "2026-01-02T00:00:00.000Z" },
  ]);
  const service = createNotesService(store, fixedDeps());
  assert.deepEqual((await service.list()).map((n) => n.id), ["a", "b", "c"]);
});

test("search is case-insensitive on text", async () => {
  const { service } = setup();
  await service.add("Buy MILK");
  await service.add("call mum");
  assert.deepEqual((await service.search("milk")).map((n) => n.text), ["Buy MILK"]);
});

test("search matches tags with or without #", async () => {
  const { service } = setup();
  await service.add("a", ["home"]);
  await service.add("b", ["work"]);
  assert.deepEqual((await service.search("#Home")).map((n) => n.text), ["a"]);
  assert.deepEqual((await service.search("work")).map((n) => n.text), ["b"]);
});

test("search rejects blank query", async () => {
  const { service } = setup();
  await assert.rejects(service.search("  "), isCode("EMPTY_QUERY"));
});

test("remove by full id", async () => {
  const { store, service } = setup();
  const a = await service.add("a");
  await service.add("b");
  assert.deepEqual(await service.remove(a.id), a);
  assert.deepEqual((await store.load()).map((n) => n.text), ["b"]);
});

test("remove by unique prefix of 4+ characters", async () => {
  const { service } = setup();
  await service.add("a");
  const b = await service.add("b");
  assert.deepEqual(await service.remove("00000002"), b);
});

test("remove throws NOT_FOUND for short, missing or ambiguous ids", async () => {
  const { service } = setup();
  await service.add("a");
  await service.add("b");
  await assert.rejects(service.remove("000"), isCode("NOT_FOUND"));
  await assert.rejects(service.remove("ffffffff"), isCode("NOT_FOUND"));
  await assert.rejects(service.remove("0000"), isCode("NOT_FOUND"));
});
```

2. In `src/core/notes-service.ts`, replace the import line with exactly:

```ts
import type { CreateNotesService, Note } from "../contracts/notes.ts";
import { NotesError } from "../contracts/notes.ts";
```

3. Above `createNotesService`, add two private helper functions (not exported):
   - `function normalizeTags(tags: string[]): string[]`: for each tag in order: `trim()`, remove one
     leading `#` (`.replace(/^#/, "")`), `toLowerCase()`; skip it if it is `""` or already in the output.
   - `function sortByCreatedAt(notes: Note[]): Note[]`: return a new array sorted by `createdAt`
     ascending (string comparison); for equal `createdAt`, keep the original index order.
4. Replace the body of `createNotesService` so it takes `(store, deps = {})` and:
   - sets `const now = deps.now ?? (() => new Date());`
   - sets `const newId = deps.newId ?? (() => globalThis.crypto.randomUUID());`
   - returns an object literal with the four async methods below.
5. `add(text, tags = [])`: `trimmed = text.trim()`; if `""` throw `new NotesError("EMPTY_TEXT")`.
   Build `{ id: newId(), text: trimmed, tags: normalizeTags(tags), createdAt: now().toISOString() }`
   (call `newId()` before `now()`), then `notes = await store.load()`, `notes.push(note)`,
   `await store.save(notes)`, return the note.
6. `list()`: return `sortByCreatedAt(await store.load())`.
7. `search(query)`: `trimmed = query.trim()`; if `""` throw `new NotesError("EMPTY_QUERY")`.
   `q = trimmed.toLowerCase().replace(/^#/, "")`. Return the `list()` order filtered to notes where
   `note.text.toLowerCase().includes(q) || note.tags.includes(q)`.
8. `remove(idOrPrefix)`: `key = idOrPrefix.trim()`; `notes = await store.load()`;
   `index` = index of the note whose `id === key`. If not found and `key.length >= 4`, collect the
   indexes of notes whose `id.startsWith(key)`; if exactly one, use it. If `index` is still `-1`,
   throw `new NotesError("NOT_FOUND")`. Otherwise remove it with `splice`, `await store.save(notes)`,
   return the removed note.
9. Run the gate (see Verify).

## Acceptance criteria

- WHEN add receives padded text THE SYSTEM SHALL store and return a trimmed note. (test: "add trims text and stores the note")
- WHEN add receives tags THE SYSTEM SHALL normalize them. (test: "add normalizes tags")
- IF add receives blank text THEN THE SYSTEM SHALL throw EMPTY_TEXT. (test: "add rejects blank text")
- THE SYSTEM SHALL list notes oldest first, stable for ties. (test: "list sorts by createdAt and keeps stored order for ties")
- WHEN searching THE SYSTEM SHALL match text case-insensitively and tags with or without `#`. (test: "search is case-insensitive on text", "search matches tags with or without #")
- IF the query is blank THEN THE SYSTEM SHALL throw EMPTY_QUERY. (test: "search rejects blank query")
- WHEN remove gets a full id or a unique 4+ character prefix THE SYSTEM SHALL remove that note. (test: "remove by full id", "remove by unique prefix of 4+ characters")
- IF remove matches nothing or several notes THEN THE SYSTEM SHALL throw NOT_FOUND. (test: "remove throws NOT_FOUND for short, missing or ambiguous ids")

## Verify

Run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card T003`.
The last line must be `GATE PASS T003`. On `GATE FAIL T003 <step>`, open the log the gate names
under `handover/.run/logs/`, fix inside your files only, and run the gate again.

## Do NOT

- Do not edit any file under `src/contracts/` or anything under `handover/` except PROGRESS.md and BLOCKED.md.
- Do not add dependencies or edit `package.json`.
- Do not delete, skip or weaken any test.
- Use `import type { ... }` for type-only imports (Note, NoteStore, CreateNotesService, ParseArgs,
  FormatNotes, Main). A plain `import { Note }` fails at runtime under Node type stripping.
- Keep the `.ts` extension on every relative import.
- Do not import from `src/storage/` or `src/cli/`. Use only the `store` argument.
- Do not export the helper functions.

## Done when

- `verify.ps1 -Card T003` prints `GATE PASS T003`.
- Only `src/core/notes-service.ts` and `tests/core/notes-service.test.ts` changed.
- Your report is appended to `handover/PROGRESS.md`.

## Report

Append to `handover/PROGRESS.md` under `## Log`:

```markdown
### T003: Implement NotesService
- Result: GATE PASS | GATE FAIL <step>
- Files changed: <list>
- Commands run: <command> -> <result>
- Deviations: none | <each choice this card did not dictate>
- Learnings: none | <one line>
```
