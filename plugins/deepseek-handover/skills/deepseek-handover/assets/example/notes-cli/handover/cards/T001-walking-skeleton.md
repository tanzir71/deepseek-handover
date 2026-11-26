# T001: Create the walking skeleton

<!-- BEGIN GENERATED SCOPE -->
| Field | Value |
|---|---|
| Card | T001 (skeleton), phase 1 |
| Depends on | none |
| Effort | high |
| Budget | 3 non-test files, ~300 changed lines, 60 turns, 3 fix attempts |
| Requirements | R1 |

**Create:** `package.json`, `tsconfig.json`, `src/storage/json-store.ts`, `src/core/notes-service.ts`, `src/cli/parse-args.ts`, `src/cli/format.ts`, `src/cli/main.ts`, `src/cli/bin.ts`, `tests/skeleton.test.ts`

**Modify:** `.gitignore`

**Read only:** `src/contracts/notes.ts`, `src/contracts/cli.ts`

**Forbidden:** every contract file (`src/contracts/notes.ts`, `src/contracts/cli.ts`, `src/contracts/fakes.ts`, `src/contracts/note-store.contract.ts`), everything under `handover/` except PROGRESS.md and BLOCKED.md.

**Verify** (run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card T001`):

1. `node --test --test-reporter=tap tests/skeleton.test.ts` -> exit 0, output contains `# pass 6`, output contains `# fail 0`
<!-- END GENERATED SCOPE -->

## Goal

Every module file exists as a stub with its final export name, `src/cli/main.ts` holds the
three `@seam:` anchors, and `tests/skeleton.test.ts` passes (6 tests).

## Context

First card. The planner already wrote the contracts in `src/contracts/`. Phase 2 fills the stubs
(T002 storage, T003 core, T004 parse-args, T005 format). Seam card S002 later inserts code at the
anchors in `src/cli/main.ts`. Every file below is given in full: create it byte for byte.

## Contracts (do not modify)

The stubs reference these contract names (full text is in the Contracts section of your rules):

```ts
// src/contracts/notes.ts
export interface Note { id: string; text: string; tags: string[]; createdAt: string; }
export interface NoteStore { load(): Promise<Note[]>; save(notes: Note[]): Promise<void>; }
export type CreateNotesService = (store: NoteStore, deps?: NotesServiceDeps) => NotesService;
export class NotesError extends Error { readonly code: NotesErrorCode; }
// src/contracts/cli.ts
export type ParseArgs = (argv: string[]) => Command;
export type FormatNotes = (notes: Note[]) => string;
export type Main = (argv: string[], env: Record<string, string | undefined>, io: Io) => Promise<number>;
export const HELP_TEXT: string;  export const EXIT: { OK: 0; USAGE: 2; DATA: 3; NOT_FOUND: 4 };
```

## Current state

The repo contains `src/contracts/` (4 files), `handover/`, `AGENTS.md`, `CLAUDE.md` and this
`.gitignore`:

```gitignore
# deepseek-handover run artifacts (logs, prompts)
handover/.run/
```

## Steps

1. Replace the whole content of `.gitignore` with exactly:

```gitignore
# deepseek-handover run artifacts (logs, prompts)
handover/.run/
node_modules/
notes.json
```

2. Create `package.json` with exactly this content:

```json
{
  "name": "notes-cli",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "engines": {
    "node": ">=22.18"
  },
  "scripts": {
    "notes": "node src/cli/bin.ts"
  }
}
```

3. Create `tsconfig.json` with exactly this content:

```json
{
  "compilerOptions": {
    "target": "es2022",
    "module": "nodenext",
    "moduleResolution": "nodenext",
    "strict": true,
    "noEmit": true,
    "allowImportingTsExtensions": true,
    "verbatimModuleSyntax": true,
    "erasableSyntaxOnly": true,
    "skipLibCheck": true
  },
  "include": ["src", "tests"]
}
```

4. Create `src/storage/json-store.ts` with exactly this content:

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

5. Create `src/core/notes-service.ts` with exactly this content:

```ts
import type { CreateNotesService } from "../contracts/notes.ts";

/** Application service factory. Implemented in T003. */
export const createNotesService: CreateNotesService = (_store, _deps) => {
  throw new Error("NotImplemented: createNotesService (T003)");
};
```

6. Create `src/cli/parse-args.ts` with exactly this content:

```ts
import type { ParseArgs } from "../contracts/cli.ts";

/** Argument parser. Implemented in T004. */
export const parseArgs: ParseArgs = (_argv) => {
  throw new Error("NotImplemented: parseArgs (T004)");
};
```

7. Create `src/cli/format.ts` with exactly this content:

```ts
import type { FormatNotes } from "../contracts/cli.ts";

/** Output formatter. Implemented in T005. */
export const formatNotes: FormatNotes = (_notes) => {
  throw new Error("NotImplemented: formatNotes (T005)");
};
```

8. Create `src/cli/main.ts` with exactly this content:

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

9. Create `src/cli/bin.ts` with exactly this content:

```ts
import { main } from "./main.ts";

process.exitCode = await main(process.argv.slice(2), process.env, {
  out: (line) => console.log(line),
  err: (line) => console.error(line),
});
```

10. Create `tests/skeleton.test.ts` with exactly this content:

```ts
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runNoteStoreContract } from "../src/contracts/note-store.contract.ts";
import { InMemoryNoteStore } from "../src/contracts/fakes.ts";
import { JsonNoteStore } from "../src/storage/json-store.ts";
import { createNotesService } from "../src/core/notes-service.ts";
import { parseArgs } from "../src/cli/parse-args.ts";
import { formatNotes } from "../src/cli/format.ts";
import { main } from "../src/cli/main.ts";

test("every module entry point is exported", () => {
  assert.equal(typeof JsonNoteStore, "function");
  assert.equal(typeof createNotesService, "function");
  assert.equal(typeof parseArgs, "function");
  assert.equal(typeof formatNotes, "function");
  assert.equal(typeof main, "function");
});

runNoteStoreContract("InMemoryNoteStore", async () => new InMemoryNoteStore());

test("main.ts has every seam anchor", () => {
  const source = readFileSync("src/cli/main.ts", "utf8");
  for (const anchor of ["// @seam:imports", "// @seam:compose", "// @seam:dispatch"]) {
    assert.ok(source.includes(anchor), `missing ${anchor}`);
  }
});
```

11. Run the gate (see Verify). Do not run any install command; this project has no dependencies.

## Acceptance criteria

- THE SYSTEM SHALL export every module entry point under its contract name. (test: "every module entry point is exported")
- THE SYSTEM SHALL place `// @seam:imports`, `// @seam:compose` and `// @seam:dispatch` in `src/cli/main.ts`. (test: "main.ts has every seam anchor")
- WHEN the contract suite runs against `InMemoryNoteStore` THE SYSTEM SHALL pass all 4 contract tests. (test: "NoteStore contract: InMemoryNoteStore")

## Verify

Run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card T001`.
The last line must be `GATE PASS T001`. On `GATE FAIL T001 <step>`, open the log the gate names
under `handover/.run/logs/`, fix inside your files only, and run the gate again.

## Do NOT

- Do not implement any stub. Each stub must keep throwing its `NotImplemented` error.
- Do not change a single character of the file contents given above.
- Do not create any file that is not listed in the scope block.
- Do not edit any file under `src/contracts/` or anything under `handover/` except PROGRESS.md and BLOCKED.md.
- Do not run `npm install` or add dependencies.

## Done when

- `verify.ps1 -Card T001` prints `GATE PASS T001`.
- Only `.gitignore` and the 9 new files changed.
- Your report is appended to `handover/PROGRESS.md`.

## Report

Append to `handover/PROGRESS.md` under `## Log`:

```markdown
### T001: Create the walking skeleton
- Result: GATE PASS | GATE FAIL <step>
- Files changed: <list>
- Commands run: <command> -> <result>
- Deviations: none | <each choice this card did not dictate>
- Learnings: none | <one line>
```
