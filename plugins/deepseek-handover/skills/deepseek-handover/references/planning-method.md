# Planning method

The planner's job, in order. Each section says what to produce and where it goes.

## Contents
1. Freeze scope (EARS requirements)
2. Choose and pin the stack
3. Module map
4. Contracts
5. Fakes and contract tests
6. Walking skeleton and seam anchors
7. Phases and ordering
8. Seam matrix
9. Writing the cards
10. Brownfield repos
11. Final self-review

---

## 1. Freeze scope (EARS requirements)

Write requirements in `00-OVERVIEW.md` using EARS (Easy Approach to Requirements Syntax). Each
requirement gets an id so cards can cite it.

| Pattern | Template |
|---|---|
| Ubiquitous | `R1: THE SYSTEM SHALL store notes in a single JSON file.` |
| Event | `R2: WHEN the user runs "notes add <text>" THE SYSTEM SHALL print the new note id.` |
| State | `R3: WHILE the data file is missing THE SYSTEM SHALL treat the note list as empty.` |
| Unwanted | `R4: IF the data file contains invalid JSON THEN THE SYSTEM SHALL exit with code 3 and print "Data file is corrupt".` |
| Optional | `R5: WHERE the NOTES_FILE variable is set THE SYSTEM SHALL use it as the data path.` |

Rules:
- Every requirement is testable by a command. If you cannot imagine the test, rewrite it.
- Exact user-visible strings, exit codes, HTTP statuses and error codes go in the requirement.
  The executor will copy them; it must not invent them.
- Write **Non-goals** explicitly (no auth, no sync, no i18n...). The executor reads them as
  "do not build".
- Write **Assumptions** for every default you chose without asking.

## 2. Choose and pin the stack

- Prefer boring, well-documented tools with headless test runners.
- Pin exact versions in the overview (check current versions with `npm view <pkg> version`,
  `cargo search <crate>`, or the registry, when you have network access; otherwise state the
  major version and tell the user to pin it).
- One package manager, one test runner, one lint tool. Write their exact commands once in the
  overview and reuse them verbatim in cards.
- Avoid interactive scaffolders in cards (`create-*` prompts). Either pass every flag and pin
  the version, or have the skeleton card write `package.json` and config files verbatim.
- Commands must work from Windows PowerShell and from `cmd` (the gate runner uses `cmd /c` on
  Windows). No `&&` chains inside a single verify command; split them into separate commands.
- UI apps: include a component-library phase with Storybook (each shared component card ships
  a story; the phase checkpoint runs the Storybook build). Keep this even if the brief says a
  design system is not needed.
- If the user has design tokens or a visual direction, put the tokens in a contract file
  (`src/contracts/tokens.ts` or CSS variables) so UI cards consume names, not raw values.

## 3. Module map

A module is a folder with one responsibility and an owner. Write the map in `00-OVERVIEW.md`
and in `TASK-GRAPH.json` → `modules`.

```json
{ "name": "storage", "paths": ["src/storage/**"],
  "provides": ["JsonNoteStore"], "consumes": [] }
```

- `paths`: globs owned by the module. Every source file belongs to exactly one module (or to
  the contracts, or to a shared `app`/`shell` module that holds composition code).
- `provides`: runtime symbols implemented in this module that other modules use.
- `consumes`: runtime symbols this module uses from *other* modules. Contract types are not
  listed; they are shared vocabulary.
- Dependencies point one way (UI → application → domain → infrastructure ports). Composition
  (constructing concrete implementations and injecting them) happens only in the shell module
  (`main.ts`, `layout.tsx`, `lib.rs`, `Program.cs`) and only through seam cards.

## 4. Contracts

Contracts are the only shared vocabulary. They are real source files at their final paths,
written by you, compiled by the skeleton checkpoint, and immutable for the executor.

What goes in:
- Domain types and DTOs; validation schemas (zod, serde structs, records).
- Port interfaces (`NoteStore`, `Clock`, `HttpClient`) that modules depend on instead of on
  each other.
- Entry-point signatures of every module (`createNotesService(store, deps?)`, `parseArgs(argv)`,
  Tauri `#[tauri::command]` names and argument structs).
- Name constants: routes, IPC command names, event names, storage keys, env var names,
  feature flags.
- Error codes and error classes, with the exact user-visible message per code.
- DB schema or migrations; OpenAPI fragments for HTTP APIs.
- Design tokens for UI apps.

How to write them:
- They must compile (or type-check) on their own. Bodies are types, interfaces, constants and
  documented signatures. Executable logic appears only in fakes and contract tests (section 5).
- The doc comment on each signature **is the spec**: inputs, outputs, ordering, edge cases,
  errors thrown, with examples. Write it so a test can be derived from it line by line.
- Use the stack's strictest settings (TypeScript `strict`, `verbatimModuleSyntax`; Rust
  `#![deny(warnings)]` in CI gates) so mismatches fail loudly.
- Keep each contract file focused (one per domain area). `01-CONTRACTS.md` is generated from
  them by `sync_cards.py`; do not hand-edit it.
- List every contract file in `TASK-GRAPH.json` → `contracts.files`. They are implicitly
  forbidden for every card.

## 5. Fakes and contract tests

- **Fakes**: an in-memory implementation of every port interface (`InMemoryNoteStore`), placed
  with the contracts (`src/contracts/fakes.ts`). Build cards test their module against fakes, so
  no build card waits for another module.
- **Contract tests**: a shared test suite per port (`runNoteStoreContract(makeStore)`) that any
  implementation must pass. The skeleton card runs it against the fake (proving the suite and
  the fake agree); a seam card of type `contract-test` runs it against the real implementation.
- For cross-language boundaries (Tauri IPC, HTTP), put sample payloads in shared JSON fixtures
  (`contracts/fixtures/*.json`) parsed by both sides' tests (zod on the TS side, serde on the Rust
  side).

## 6. Walking skeleton and seam anchors

The first cards (`T001`, sometimes `T002`) produce an app that installs, builds, boots and passes
a smoke test while doing nothing useful:

- Bootstrap: package manifest, lockfile-producing install command, compiler and test config,
  `.gitignore` additions, scripts. Give exact file contents.
- One stub file per module entry point, exporting the contract signature and throwing a
  `NotImplemented` error (or `todo!()` / `throw new NotImplementedException()`).
- The shell/composition files with **seam anchors**: comment lines such as `// @seam:compose`,
  `// @seam:routes`, `{/* @seam:providers */}`, placed exactly where later seam cards insert
  code. See `seam-tasks.md` for syntax per language.
- A skeleton smoke test that imports every module and runs the fake contract suite.

Give the exact contents of every skeleton file in the card. The executor creates them verbatim,
runs install and the gates. After the skeleton checkpoint (`C1`) passes, every later card starts
from green.

## 7. Phases and ordering

Default phase plan:

| Phase | Cards | Ends with |
|---|---|---|
| 1 Foundation | `T001` bootstrap + skeleton (split into 2 cards if big) | `C1` skeleton checkpoint |
| 2..n Build | Build cards per module, ordered by dependency direction (domain → infrastructure → application → UI) | `Cn` phase checkpoint |
| Integration | Seam cards in dependency order | `Cn` with end-to-end smoke |
| Polish (optional) | Error-path cards, empty states, packaging | final checkpoint |

For apps over ~15 cards, use **vertical slices** after the foundation: each phase delivers one
feature end to end (its build cards, then its seam cards, then a checkpoint with a smoke test
for that feature). Integration errors then surface early, while the plan can still change.

Ordering rules:
- Inside a phase, list cards in a valid execution order; the loop picks the first ready card in
  list order.
- A card's `depends_on` lists direct prerequisites. The checkpoint of a phase depends on every
  card of that phase.
- A file may be created by exactly one card. Later cards may modify it only if they depend
  (directly or transitively) on the creating card.
- Two cards may run in parallel (`parallel_safe: true`) only if their create/modify lists do not
  overlap. The default loop runs sequentially anyway; the flag is for future fan-out.

## 8. Seam matrix

For every module, for every symbol in `consumes`, find the providing module. Each
(provider, consumer) pair with its symbols is one seam entry and one seam card:

```json
"seams": [
  { "id": "S002", "producer": "storage", "consumer": "cli",
    "symbols": ["JsonNoteStore"], "type": "wire-call" }
]
```

Add `contract-test` seams for every port with a real implementation, even when no module lists
the implementation in `consumes` (the composition root injects it). Two entries may share one
card (`"card": "S002"`) when they join at the same anchor and only one test can prove them. The
validator fails if a consumed symbol has no seam, or if a seam entry has no seam card. See
`seam-tasks.md`.

## 9. Writing the cards

Write in this order: skeleton, build cards, seam cards, checkpoints. Then fill the graph entry
for each card (`files`, `verify`, `depends_on`, `effort`, `budget`). Then run `sync_cards.py`.

- Id scheme: `T001...` build/skeleton, `S001...` seam, `C1...` checkpoint, `F001...` fix,
  `T014a` delta cards in repair mode.
- Title: verb first, one concept ("Implement JsonNoteStore load and save").
- Card files: `handover/cards/<ID>-<kebab-title>.md`.
- Templates: `handover/cards/_templates/{build,seam,checkpoint}.md`. Keep every heading; the
  validator checks them.

## 10. Brownfield repos

- Start with `C0`: a checkpoint card whose verify commands are the repo's existing test, lint
  and build commands. It proves the baseline is green before any change. If it fails, fix the
  baseline first (yourself or with a `F000` fix card).
- Extract contracts from the existing code: write new contract files for new boundaries, and
  for existing boundaries copy the current signatures into contract files only if the cards
  will depend on them. Do not move existing code in a card unless a card is dedicated to it.
- Seam anchors in existing files: have one early card (`T001`) insert all anchors, with the exact
  before/after snippet for each insertion.
- Add `handover/` without touching unrelated files. The scope check protects the rest.

## 11. Final self-review

Before handing over:
- `sync_cards.py` then `validate_handover.py` → zero errors.
- Every requirement id in the overview is cited by at least one acceptance criterion.
- Every acceptance criterion maps to a named test or a verify command.
- Every module has at least one build card; every seam entry has one seam card; every phase
  ends in a checkpoint.
- The executor-proof checklist in SKILL.md passes for the skeleton, all seams and three random
  cards.
