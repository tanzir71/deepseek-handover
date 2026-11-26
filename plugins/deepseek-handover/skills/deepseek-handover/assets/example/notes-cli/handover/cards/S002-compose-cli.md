# S002: Compose the store and service into main and dispatch commands

<!-- BEGIN GENERATED SCOPE -->
| Field | Value |
|---|---|
| Card | S002 (seam), phase 3 |
| Depends on | C2 |
| Effort | high |
| Budget | 3 non-test files, ~300 changed lines, 40 turns, 3 fix attempts |
| Seam | S002: storage -> cli (compose): JsonNoteStore |
| Seam | S002-core: core -> cli (compose): createNotesService |
| Requirements | R2, R3, R4, R5, R6, R7, R8 |

**Create:** `tests/e2e/cli.test.ts`

**Modify:** `src/cli/main.ts`

**Read only:** `src/storage/json-store.ts`, `src/core/notes-service.ts`, `src/cli/format.ts`

**Forbidden:** every contract file (`src/contracts/notes.ts`, `src/contracts/cli.ts`, `src/contracts/fakes.ts`, `src/contracts/note-store.contract.ts`), everything under `handover/` except PROGRESS.md and BLOCKED.md.

**Verify** (run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card S002`):

1. `node --test --test-reporter=tap tests/e2e/cli.test.ts` -> exit 0, output contains `# pass 5`, output contains `# fail 0`
<!-- END GENERATED SCOPE -->

## Goal

`node src/cli/bin.ts add|list|search|remove` works end to end against the JSON file, proven by
`tests/e2e/cli.test.ts` (5 tests).

## Context

Seams storage → cli and core → cli (compose), planned as one card because both joins happen at
the same anchors in `src/cli/main.ts` and only an end-to-end test can prove them. T002 built
`JsonNoteStore`, T003 built `createNotesService`, T004/T005 built `parseArgs`/`formatNotes`, S001
proved the store against the contract. `main` already handles `help`, `error` and every
`NotesError` exit code.

## Contracts (do not modify)

```ts
// src/contracts/cli.ts
/**
 * main(argv, env, io), exported from src/cli/main.ts (composition root). Resolves to the exit code.
 * - Data path: env.NOTES_FILE if it is a non-empty string, else "notes.json" (relative to the working directory).
 * - help    -> io.out(HELP_TEXT); EXIT.OK
 * - error   -> io.err(message); EXIT.USAGE
 * - add     -> io.out(`Added ${note.id.slice(0, 8)}`); EXIT.OK
 * - list    -> io.out(formatNotes(notes)); EXIT.OK
 * - search  -> io.out(formatNotes(matches)); EXIT.OK
 * - remove  -> io.out(`Removed ${note.id.slice(0, 8)}`); EXIT.OK
 * - NotesError EMPTY_TEXT or EMPTY_QUERY -> io.err(error.message); EXIT.USAGE
 * - NotesError CORRUPT_DATA -> io.err(error.message); EXIT.DATA
 * - NotesError NOT_FOUND -> io.err(error.message); EXIT.NOT_FOUND
 */
export type Main = (argv: string[], env: Record<string, string | undefined>, io: Io) => Promise<number>;
```

`JsonNoteStore` (src/storage/json-store.ts): `new JsonNoteStore(filePath: string)`.
`createNotesService` (src/core/notes-service.ts): `createNotesService(store: NoteStore): NotesService`.

## Touch list

### src/cli/main.ts (modify)

Three insertions and one deletion. Keep all three anchor lines.

1. Anchor `// @seam:imports`. Insert directly above it:

```ts
import { JsonNoteStore } from "../storage/json-store.ts";
import { createNotesService } from "../core/notes-service.ts";
```

2. Anchor `// @seam:compose`. Insert directly above it:

```ts
  const store = new JsonNoteStore(dataPath);
  const service = createNotesService(store);
```

3. Anchor `// @seam:dispatch`. Insert directly above it:

```ts
    if (command.kind === "add") {
      const note = await service.add(command.text, command.tags);
      io.out(`Added ${note.id.slice(0, 8)}`);
      return EXIT.OK;
    }
    if (command.kind === "list") {
      io.out(formatNotes(await service.list()));
      return EXIT.OK;
    }
    if (command.kind === "search") {
      io.out(formatNotes(await service.search(command.query)));
      return EXIT.OK;
    }
    const removed = await service.remove(command.id);
    io.out(`Removed ${removed.id.slice(0, 8)}`);
    return EXIT.OK;
```

4. Delete these two lines, which sit directly below `// @seam:dispatch`:

```ts
    io.err("Not wired yet.");
    return EXIT.USAGE;
```

Before (whole file):

```ts
import type { Main } from "../contracts/cli.ts";
import { EXIT, HELP_TEXT } from "../contracts/cli.ts";
import { NotesError } from "../contracts/notes.ts";
import { parseArgs } from "./parse-args.ts";
import { formatNotes } from "./format.ts";
// @seam:imports

/** Composition root. Seam cards insert code at the @seam anchors; keep every anchor line. */
export const main: Main = async (argv, env, io) => {
  const command = parseArgs(argv);
  if (command.kind === "help") {
    io.out(HELP_TEXT);
    return EXIT.OK;
  }
  if (command.kind === "error") {
    io.err(command.message);
    return EXIT.USAGE;
  }
  const dataPath = env.NOTES_FILE ? env.NOTES_FILE : "notes.json";
  // @seam:compose
  try {
    // @seam:dispatch
    io.err("Not wired yet.");
    return EXIT.USAGE;
  } catch (error) {
    if (error instanceof NotesError) {
      io.err(error.message);
      if (error.code === "CORRUPT_DATA") return EXIT.DATA;
      if (error.code === "NOT_FOUND") return EXIT.NOT_FOUND;
      return EXIT.USAGE;
    }
    throw error;
  }
};
```

After (whole file):

```ts
import type { Main } from "../contracts/cli.ts";
import { EXIT, HELP_TEXT } from "../contracts/cli.ts";
import { NotesError } from "../contracts/notes.ts";
import { parseArgs } from "./parse-args.ts";
import { formatNotes } from "./format.ts";
import { JsonNoteStore } from "../storage/json-store.ts";
import { createNotesService } from "../core/notes-service.ts";
// @seam:imports

/** Composition root. Seam cards insert code at the @seam anchors; keep every anchor line. */
export const main: Main = async (argv, env, io) => {
  const command = parseArgs(argv);
  if (command.kind === "help") {
    io.out(HELP_TEXT);
    return EXIT.OK;
  }
  if (command.kind === "error") {
    io.err(command.message);
    return EXIT.USAGE;
  }
  const dataPath = env.NOTES_FILE ? env.NOTES_FILE : "notes.json";
  const store = new JsonNoteStore(dataPath);
  const service = createNotesService(store);
  // @seam:compose
  try {
    if (command.kind === "add") {
      const note = await service.add(command.text, command.tags);
      io.out(`Added ${note.id.slice(0, 8)}`);
      return EXIT.OK;
    }
    if (command.kind === "list") {
      io.out(formatNotes(await service.list()));
      return EXIT.OK;
    }
    if (command.kind === "search") {
      io.out(formatNotes(await service.search(command.query)));
      return EXIT.OK;
    }
    const removed = await service.remove(command.id);
    io.out(`Removed ${removed.id.slice(0, 8)}`);
    return EXIT.OK;
    // @seam:dispatch
  } catch (error) {
    if (error instanceof NotesError) {
      io.err(error.message);
      if (error.code === "CORRUPT_DATA") return EXIT.DATA;
      if (error.code === "NOT_FOUND") return EXIT.NOT_FOUND;
      return EXIT.USAGE;
    }
    throw error;
  }
};
```

### tests/e2e/cli.test.ts (create)

```ts
import { test, after } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const dir = mkdtempSync(join(tmpdir(), "notes-e2e-"));
after(() => rmSync(dir, { recursive: true, force: true }));

function run(dataFile: string, ...args: string[]) {
  const r = spawnSync(process.execPath, ["src/cli/bin.ts", ...args], {
    env: { ...process.env, NOTES_FILE: dataFile },
    encoding: "utf8",
  });
  return { code: r.status, out: r.stdout.trim(), err: r.stderr.trim() };
}

test("list on a missing data file prints No notes.", () => {
  const r = run(join(dir, "empty.json"), "list");
  assert.equal(r.code, 0);
  assert.equal(r.out, "No notes.");
});

test("add, list, search and remove round-trip through the JSON file", () => {
  const file = join(dir, "flow.json");
  const added = run(file, "add", "buy", "milk", "#shopping");
  assert.equal(added.code, 0);
  assert.match(added.out, /^Added [0-9a-f]{8}$/);
  const short = added.out.slice("Added ".length);

  const listed = run(file, "list");
  assert.equal(listed.code, 0);
  assert.match(listed.out, new RegExp(`^${short}  \\d{4}-\\d{2}-\\d{2}  buy milk  #shopping$`));

  assert.equal(run(file, "search", "MILK").out, listed.out);
  assert.equal(run(file, "search", "#shopping").out, listed.out);

  const removed = run(file, "remove", short);
  assert.equal(removed.code, 0);
  assert.equal(removed.out, `Removed ${short}`);
  assert.equal(run(file, "list").out, "No notes.");
});

test("usage errors exit 2", () => {
  const r = run(join(dir, "usage.json"), "add");
  assert.equal(r.code, 2);
  assert.equal(r.err, "Usage: notes add <text> [#tag ...]");
});

test("unknown id exits 4", () => {
  const r = run(join(dir, "missing-id.json"), "remove", "abcdef12");
  assert.equal(r.code, 4);
  assert.equal(r.err, "No note with that id.");
});

test("corrupt data file exits 3", () => {
  const file = join(dir, "corrupt.json");
  writeFileSync(file, "{oops", "utf8");
  const r = run(file, "list");
  assert.equal(r.code, 3);
  assert.equal(r.err, "Data file is corrupt.");
});
```

## Steps

1. Open `src/cli/main.ts` and apply insertions 1, 2 and 3 from the touch list, each directly above its anchor.
2. Delete the two placeholder lines below `// @seam:dispatch` (touch list item 4).
3. Compare the file with the "After" block in the touch list. They must be identical.
4. Create `tests/e2e/cli.test.ts` with exactly the content in the touch list.
5. Run the gate (see Verify).

## Acceptance criteria

- WHILE the data file is missing THE SYSTEM SHALL print `No notes.` for list. (test: "list on a missing data file prints No notes.")
- WHEN a note is added THE SYSTEM SHALL list, find, and remove it through the JSON file. (test: "add, list, search and remove round-trip through the JSON file")
- IF arguments are invalid THEN THE SYSTEM SHALL exit 2 with the usage line. (test: "usage errors exit 2")
- IF the id matches no note THEN THE SYSTEM SHALL exit 4. (test: "unknown id exits 4")
- IF the data file is corrupt THEN THE SYSTEM SHALL exit 3. (test: "corrupt data file exits 3")

## Verify

Run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card S002`.
The last line must be `GATE PASS S002`. On `GATE FAIL S002 <step>`, open the log the gate names
under `handover/.run/logs/`, fix inside your files only, and run the gate again.

## Do NOT

- Do not change any line of `src/cli/main.ts` other than the touch-list insertions and the two deleted lines.
- Do not move, rename or delete any `@seam:` anchor line.
- Do not edit `src/storage/`, `src/core/`, `src/cli/parse-args.ts` or `src/cli/format.ts`.
- Do not edit any file under `src/contracts/` or anything under `handover/` except PROGRESS.md and BLOCKED.md.

## Done when

- `verify.ps1 -Card S002` prints `GATE PASS S002`.
- Only `src/cli/main.ts` and `tests/e2e/cli.test.ts` changed.
- Your report is appended to `handover/PROGRESS.md`.

## Report

Append to `handover/PROGRESS.md` under `## Log`:

```markdown
### S002: Compose the store and service into main and dispatch commands
- Result: GATE PASS | GATE FAIL <step>
- Files changed: <list>
- Commands run: <command> -> <result>
- Deviations: none | <each choice this card did not dictate>
- Learnings: none | <one line>
```
