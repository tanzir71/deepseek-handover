# notes-cli: overview

> Planner-owned. The executor reads this for context only; it never edits it.
> Worked example shipped with the deepseek-handover skill.

## Product

A command-line notes app for one user on Windows, macOS or Linux. Notes have text, optional
tags and a creation time, and live in one JSON file. Commands: add, list, search, remove, help.

## Requirements (EARS)

| Id | Requirement |
|---|---|
| R1 | THE SYSTEM SHALL store all notes in one JSON file whose path is `NOTES_FILE` if set, else `notes.json` in the working directory. |
| R2 | WHEN the user runs `notes add <words...>` THE SYSTEM SHALL save a note whose text is the words not starting with `#`, whose tags are the words starting with `#` (without `#`, lower-cased, de-duplicated), and print `Added <first 8 id chars>`. |
| R3 | WHEN the user runs `notes list` THE SYSTEM SHALL print one line per note, oldest first, as `<id8>  <yyyy-mm-dd>  <text>  #tag...`, or `No notes.` when there are none. |
| R4 | WHEN the user runs `notes search <query>` THE SYSTEM SHALL print the notes whose text contains the query or that have the query as a tag, case-insensitive, in list format. |
| R5 | WHEN the user runs `notes remove <id or 4+ char prefix>` THE SYSTEM SHALL delete the single matching note and print `Removed <id8>`. |
| R6 | IF no note or several notes match a remove argument THEN THE SYSTEM SHALL print `No note with that id.` and exit 4. |
| R7 | IF the data file is not a JSON array THEN THE SYSTEM SHALL print `Data file is corrupt.` and exit 3. |
| R8 | IF arguments are invalid THEN THE SYSTEM SHALL print the exact usage line for the command and exit 2. |

## Non-goals

- No editing of notes, no sync, no encryption, no colours, no config file.
- No npm dependencies (Node built-ins only).

## Assumptions

- Node 22.18+ (or 24 LTS) runs the TypeScript sources directly via type stripping.
- No TypeScript compiler gate, to keep the example dependency-free. A real project adds
  `typescript` as a dev dependency and a `npx tsc --noEmit` gate (see stack-notes/node-ts.md).

## Stack (pinned)

| Tool | Version | Used for |
|---|---|---|
| Node.js | >= 22.18 | Runtime and test runner (`node:test`) |
| git | any | Run loop |

Commands used in cards (copy these exactly):

| Purpose | Command |
|---|---|
| Unit tests (one file) | `node --test --test-reporter=tap <file>` |
| Run the CLI | `node src/cli/bin.ts <args>` |

## Module map

| Module | Paths | Responsibility | Provides | Consumes |
|---|---|---|---|---|
| contracts | `src/contracts/**` | Types, ports, error codes, fakes, contract suite (planner-owned) | - | - |
| storage | `src/storage/**` | JSON file persistence behind `NoteStore` | `JsonNoteStore` | - |
| core | `src/core/**` | Note rules: add, list, search, remove | `createNotesService` | - (gets a `NoteStore` injected) |
| cli | `src/cli/**` | Argument parsing, formatting, composition root | `parseArgs`, `formatNotes`, `main` | `JsonNoteStore`, `createNotesService` |

## Data flow

1. `src/cli/bin.ts` calls `main(process.argv.slice(2), process.env, io)`.
2. `main` calls `parseArgs(argv)` (cli) and handles `help` and `error` itself.
3. `main` builds `new JsonNoteStore(dataPath)` (storage) and `createNotesService(store)` (core).
4. `main` calls the service method for the command and prints with `formatNotes` (cli).
5. `NotesError` codes map to exit codes in `main`'s catch block (already in the skeleton).

## Seam matrix

| Seam | Producer → Consumer | Symbols | Type | Card |
|---|---|---|---|---|
| S001 | storage → core | `JsonNoteStore` satisfies `NoteStore` | contract-test | S001 |
| S002 | storage → cli | `JsonNoteStore` | compose | S002 |
| S002-core | core → cli | `createNotesService` | compose | S002 |

## Phases

| Phase | Cards | Checkpoint | Delivers |
|---|---|---|---|
| 1 Foundation | T001 | C1 | Every file exists as a stub, anchors placed, skeleton test green |
| 2 Modules | T002, T003, T004, T005 | C2 | Each module implemented and unit-tested against fakes |
| 3 Integration | S001, S002 | C3 | Real store passes the contract suite; CLI works end to end |

## Glossary

| Term | Meaning |
|---|---|
| id8 | The first 8 characters of a note id |
| data file | The JSON file holding the note array |
