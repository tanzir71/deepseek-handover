# T004: Implement parseArgs

<!-- BEGIN GENERATED SCOPE -->
| Field | Value |
|---|---|
| Card | T004 (build), phase 2 |
| Depends on | C1 |
| Effort | high |
| Budget | 3 non-test files, ~300 changed lines, 40 turns, 3 fix attempts |
| Requirements | R8 |

**Create:** `tests/cli/parse-args.test.ts`

**Modify:** `src/cli/parse-args.ts`

**Read only:** `src/contracts/cli.ts`

**Forbidden:** every contract file (`src/contracts/notes.ts`, `src/contracts/cli.ts`, `src/contracts/fakes.ts`, `src/contracts/note-store.contract.ts`), everything under `handover/` except PROGRESS.md and BLOCKED.md, `package.json`.

**Verify** (run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card T004`):

1. `node --test --test-reporter=tap tests/cli/parse-args.test.ts` -> exit 0, output contains `# pass 7`, output contains `# fail 0`
<!-- END GENERATED SCOPE -->

## Goal

`parseArgs(argv)` in `src/cli/parse-args.ts` turns command-line words into a `Command` exactly as
the contract specifies, passing `tests/cli/parse-args.test.ts` (7 tests).

## Context

Module cli. T001 created the stub. `main` (composition root) already calls `parseArgs`; nothing
else changes in this card.

## Contracts (do not modify)

```ts
// src/contracts/cli.ts
export type Command =
  | { kind: "add"; text: string; tags: string[] }
  | { kind: "list" }
  | { kind: "search"; query: string }
  | { kind: "remove"; id: string }
  | { kind: "help" }
  | { kind: "error"; message: string };

/** Exact usage messages returned in { kind: "error" } commands. */
export const USAGE = {
  ADD: "Usage: notes add <text> [#tag ...]",
  LIST: "Usage: notes list",
  SEARCH: "Usage: notes search <query>",
  REMOVE: "Usage: notes remove <id>",
} as const;

/**
 * parseArgs(argv): argv excludes the node binary and the script path. Never throws.
 * - [] or ["help"] or ["--help"] or ["-h"]  -> { kind: "help" }
 * - ["add", ...words]: tags = words starting with "#", with the "#" removed, in order;
 *   text = the other words joined by " ", trimmed. If text is "" -> { kind: "error", message: USAGE.ADD }.
 * - ["list"] -> { kind: "list" }; any extra word -> { kind: "error", message: USAGE.LIST }
 * - ["search", ...words] -> { kind: "search", query: words joined by " " and trimmed };
 *   if the query is "" -> { kind: "error", message: USAGE.SEARCH }
 * - ["remove", id] -> { kind: "remove", id }; zero or 2+ words after "remove" -> { kind: "error", message: USAGE.REMOVE }
 * - any other first word w -> { kind: "error", message: `Unknown command: ${w}` }
 */
export type ParseArgs = (argv: string[]) => Command;
```

## Current state

`src/cli/parse-args.ts`:

```ts
import type { ParseArgs } from "../contracts/cli.ts";

/** Argument parser. Implemented in T004. */
export const parseArgs: ParseArgs = (_argv) => {
  throw new Error("NotImplemented: parseArgs (T004)");
};
```

## Steps

1. Create `tests/cli/parse-args.test.ts` with exactly this content:

```ts
import { test } from "node:test";
import assert from "node:assert/strict";
import { parseArgs } from "../../src/cli/parse-args.ts";
import { USAGE } from "../../src/contracts/cli.ts";

test("help forms", () => {
  for (const argv of [[], ["help"], ["--help"], ["-h"]]) assert.deepEqual(parseArgs(argv), { kind: "help" });
});

test("add splits text and tags", () => {
  assert.deepEqual(parseArgs(["add", "buy", "#shopping", "milk", "#home"]), { kind: "add", text: "buy milk", tags: ["shopping", "home"] });
});

test("add without text is a usage error", () => {
  assert.deepEqual(parseArgs(["add", "#only"]), { kind: "error", message: USAGE.ADD });
  assert.deepEqual(parseArgs(["add"]), { kind: "error", message: USAGE.ADD });
});

test("list takes no arguments", () => {
  assert.deepEqual(parseArgs(["list"]), { kind: "list" });
  assert.deepEqual(parseArgs(["list", "x"]), { kind: "error", message: USAGE.LIST });
});

test("search joins words", () => {
  assert.deepEqual(parseArgs(["search", "buy", "milk"]), { kind: "search", query: "buy milk" });
  assert.deepEqual(parseArgs(["search"]), { kind: "error", message: USAGE.SEARCH });
});

test("remove takes exactly one id", () => {
  assert.deepEqual(parseArgs(["remove", "0000abcd"]), { kind: "remove", id: "0000abcd" });
  assert.deepEqual(parseArgs(["remove"]), { kind: "error", message: USAGE.REMOVE });
  assert.deepEqual(parseArgs(["remove", "a", "b"]), { kind: "error", message: USAGE.REMOVE });
});

test("unknown command", () => {
  assert.deepEqual(parseArgs(["frobnicate"]), { kind: "error", message: "Unknown command: frobnicate" });
});
```

2. In `src/cli/parse-args.ts`, add this import directly below the existing import line:

```ts
import { USAGE } from "../contracts/cli.ts";
```

3. Replace the body of `parseArgs` (rename `_argv` to `argv`) with these branches, in this order:
   1. `argv.length === 0` -> `{ kind: "help" }`.
   2. `const [first, ...rest] = argv;` If `first` is `"help"`, `"--help"` or `"-h"` -> `{ kind: "help" }`.
   3. `"add"`: `tags = rest.filter(w => w.startsWith("#")).map(w => w.slice(1))`;
      `text = rest.filter(w => !w.startsWith("#")).join(" ").trim()`. If `text === ""` return
      `{ kind: "error", message: USAGE.ADD }`, else `{ kind: "add", text, tags }`.
   4. `"list"`: `rest.length === 0` -> `{ kind: "list" }`, else `{ kind: "error", message: USAGE.LIST }`.
   5. `"search"`: `query = rest.join(" ").trim()`; `""` -> `{ kind: "error", message: USAGE.SEARCH }`,
      else `{ kind: "search", query }`.
   6. `"remove"`: `rest.length === 1` -> `{ kind: "remove", id: rest[0] }`, else
      `{ kind: "error", message: USAGE.REMOVE }`.
   7. Anything else -> `{ kind: "error", message: `Unknown command: ${first}` }`.
4. Run the gate (see Verify).

## Acceptance criteria

- WHEN argv is empty or a help word THE SYSTEM SHALL return help. (test: "help forms")
- WHEN add has words THE SYSTEM SHALL split text and tags. (test: "add splits text and tags")
- IF add has no text THEN THE SYSTEM SHALL return USAGE.ADD. (test: "add without text is a usage error")
- THE SYSTEM SHALL accept list without arguments only. (test: "list takes no arguments")
- WHEN search has words THE SYSTEM SHALL join them. (test: "search joins words")
- THE SYSTEM SHALL accept exactly one id for remove. (test: "remove takes exactly one id")
- IF the command is unknown THEN THE SYSTEM SHALL return `Unknown command: <word>`. (test: "unknown command")

## Verify

Run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card T004`.
The last line must be `GATE PASS T004`. On `GATE FAIL T004 <step>`, open the log the gate names
under `handover/.run/logs/`, fix inside your files only, and run the gate again.

## Do NOT

- Do not edit any file under `src/contracts/` or anything under `handover/` except PROGRESS.md and BLOCKED.md.
- Do not add dependencies or edit `package.json`.
- Do not delete, skip or weaken any test.
- Use `import type { ... }` for type-only imports (Note, NoteStore, CreateNotesService, ParseArgs,
  FormatNotes, Main). A plain `import { Note }` fails at runtime under Node type stripping.
- Keep the `.ts` extension on every relative import.
- Do not throw from `parseArgs`; every invalid input returns an `error` command.
- Do not edit `src/cli/main.ts`.

## Done when

- `verify.ps1 -Card T004` prints `GATE PASS T004`.
- Only `src/cli/parse-args.ts` and `tests/cli/parse-args.test.ts` changed.
- Your report is appended to `handover/PROGRESS.md`.

## Report

Append to `handover/PROGRESS.md` under `## Log`:

```markdown
### T004: Implement parseArgs
- Result: GATE PASS | GATE FAIL <step>
- Files changed: <list>
- Commands run: <command> -> <result>
- Deviations: none | <each choice this card did not dictate>
- Learnings: none | <one line>
```
