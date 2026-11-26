# Seam (integration) tasks

Seam cards are where this skill earns its keep. Whole-repo generation fails mostly at the joins:
missing imports, signature mismatches, unregistered routes or commands, missing permissions.
A seam card turns each join into a find-and-apply edit with a test that proves the connection.

## Contents
1. Seam types
2. Rules
3. Anchor syntax per language
4. Touch list format
5. Verifying a join
6. Worked seam card
7. Joining checklist

---

## 1. Seam types

| Type | Example | Executor action |
|---|---|---|
| `register` | Add a route, IPC command, menu item, CLI subcommand to a registry | Insert the given line above anchor `@seam:<name>` |
| `wire-call` | Replace a stub call with a real call (UI → API client, CLI → service) | Replace the given lines with the given code |
| `compose` | Construct a concrete implementation and inject it (DI root, `main`) | Insert the given code above the anchor |
| `provider` | Mount a context provider or state store in the app shell | Insert the given JSX above `{/* @seam:providers */}` |
| `adapt` | Map a DTO to a domain type at a boundary | Implement the given mapper signature against the given test vectors |
| `contract-test` | Prove a real implementation satisfies a port contract | Create the given test file that runs the shared contract suite against the implementation |
| `env-config` | Env var, Tauri capability, CSP entry, feature flag | Set the exact key to the exact value in the exact file |

## 2. Rules

1. **Every producer → consumer edge is planned by exactly one seam card**, generated from the
   seam matrix (`TASK-GRAPH.json` → `seams`). By default the card id equals the seam id. When
   two edges join at the same anchor in the same file and cannot be verified separately (for
   example the composition root constructs two modules and only an end-to-end test proves
   either), point both seam entries at one card with `"card": "S002"`.
2. **Seams depend on both ends.** A seam card depends on the build cards of the producer and
   the consumer (directly or through their phase checkpoint). It never runs against a stub.
3. **Seams are never bundled into build cards.** A build card may not import from another
   module, except through contract types and ports.
4. **Exact code, always.** The card gives the complete code to insert or replace. The executor
   decides nothing about names, imports, argument order or error handling.
5. **Anchors stay.** Insert new code directly above the anchor line and keep the anchor, so later
   seams can insert at the same place. Insertions accumulate in card order.
6. **Small.** Usually 1-3 files and under 60 changed lines. Effort `low` for `register` and
   `env-config`, `high` for `wire-call`, `compose`, `provider`, `contract-test`; `max` only for
   `adapt` with real logic.
7. **Verification crosses the boundary.** A seam passes only if a test exercises both sides
   together: an integration test, an end-to-end CLI or HTTP call, a contract test, or a
   cross-language fixture test. Compilation alone is not proof.

## 3. Anchor syntax per language

Anchors are placed by the skeleton card (or, in brownfield repos, by a dedicated early card).
One anchor per insertion point, named after what gets inserted there.

| File type | Anchor line |
|---|---|
| TS / JS / Rust / C# / Go / Java | `// @seam:<name>` |
| TSX / JSX children | `{/* @seam:<name> */}` |
| CSS / SCSS | `/* @seam:<name> */` |
| HTML / Vue / Svelte templates | `<!-- @seam:<name> -->` |
| Python / TOML / YAML / PowerShell / shell | `# @seam:<name>` |
| JSON (no comments allowed) | No anchor. Give the JSON path and the complete final value of that key. |

Rust macro lists accept comments, so an anchor can sit inside `tauri::generate_handler![...]`:

```rust
.invoke_handler(tauri::generate_handler![
    // @seam:commands
])
```

Each `register` seam then inserts `    notes::list_notes,` above the anchor.

Prefer moving registries out of JSON into code (`src/app/nav.ts` instead of `nav.json`) when you
design the skeleton, so every seam can use an anchor.

## 4. Touch list format

Inside the `## Touch list` section of a seam card, one block per file:

````markdown
### src/cli/main.ts (modify)

Anchor: `// @seam:compose` (line inside `main`, after the `dataPath` line)

Insert directly above the anchor:

```ts
const store = new JsonNoteStore(dataPath);
```

Anchor: `// @seam:imports` (last line of the import block)

Insert directly above the anchor:

```ts
import { JsonNoteStore } from "../storage/json-store.ts";
```

Every composition file gets an `@seam:imports` anchor at the end of its import block, so imports
are inserted at an anchor too, never "somewhere at the top".

Before:

```ts
  const dataPath = env.NOTES_FILE ?? "notes.json";
  // @seam:compose
```

After:

```ts
  const dataPath = env.NOTES_FILE ?? "notes.json";
  const store = new JsonNoteStore(dataPath);
  // @seam:compose
```
````

For `wire-call` seams that replace a stub, show the exact lines to remove and the exact lines that
replace them, with two lines of unchanged context on each side.

## 5. Verifying a join

| Boundary | Proof |
|---|---|
| Port + implementation | Shared contract suite run against the real implementation |
| CLI composition | End-to-end test spawning the CLI with a temp data path, asserting stdout and exit code |
| UI → API route (Next.js) | Route handler test with a real request object, plus a component test with the API client mocked at the network layer; Playwright smoke at the checkpoint |
| Frontend → Tauri command | Rust test calling the command function directly with a fixture payload; TS test with `mockIPC` asserting command name and payload shape; both read the same JSON fixture |
| Registry (`register`) | Test that looks up the registered item by its contract name constant |
| Env/config | Test or smoke command that reads the value through the app's own config loader |

## 6. Worked seam card

````markdown
# S002: Compose JsonNoteStore into the CLI

<!-- BEGIN GENERATED SCOPE -->
<!-- END GENERATED SCOPE -->

## Goal
`src/cli/main.ts` constructs a `JsonNoteStore` from the data path so later seams can use it.

## Context
Seam storage → cli. JsonNoteStore was built in T002 and passed the contract suite in S001.
S003 will use `store` to build the service and dispatch commands.

## Contracts (do not modify)
```ts
// src/contracts/notes.ts
export interface NoteStore {
  load(): Promise<Note[]>;
  save(notes: Note[]): Promise<void>;
}
```

## Touch list
(as in section 4)

## Steps
1. Open `src/cli/main.ts`.
2. Insert the import line exactly as given, directly above `// @seam:imports`.
3. Insert `const store = new JsonNoteStore(dataPath);` directly above `// @seam:compose`.
   Keep the anchor line.
4. Run the verify command.

## Acceptance criteria
- WHEN main runs "list" with NOTES_FILE pointing to a missing file THE SYSTEM SHALL print
  "No notes." and exit 0. (test: "list on empty store")

## Verify
Run `powershell -NoProfile -ExecutionPolicy Bypass -File handover/verify.ps1 -Card S002`.
If it prints `GATE FAIL S002 scope`, you changed a file outside the touch list: revert it.

## Do NOT
- Do not change any other line of `main.ts`.
- Do not remove or move the `@seam:` anchor lines.
- Do not edit `src/storage/` or any contract file.

## Done when
All verify commands pass, only `src/cli/main.ts` and the new test changed, report appended.

## Report
(template)
````

## 7. Joining checklist

When building the seam matrix, check each edge for every kind of join it needs. Each item is
either in one seam card or explicitly not needed:

- Import added in the consumer, with the exact relative path and extension rules of the stack.
- Construction or injection in the composition root.
- Registration (routes, commands, menu, DI container, plugin list).
- Configuration: env var names, defaults, `.env.example`, config schema.
- Permissions: Tauri capabilities, CSP, OS permissions, CORS.
- Error mapping: producer error codes to consumer behaviour (messages, HTTP status, exit code).
- Data shape mapping (`adapt`) if the producer's DTO differs from the consumer's model.
- A test that crosses the boundary.
