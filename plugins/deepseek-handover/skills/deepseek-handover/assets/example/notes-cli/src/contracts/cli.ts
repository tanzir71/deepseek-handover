/**
 * CLI contracts for notes-cli. Planner-owned: executors must not edit this file.
 */
import type { Note } from "./notes.ts";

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

/**
 * formatNotes(notes):
 * - [] -> "No notes."
 * - otherwise one line per note, in the given order, joined by "\n", no trailing newline:
 *   `${note.id.slice(0, 8)}  ${note.createdAt.slice(0, 10)}  ${note.text}` followed by `  #${tag}` for each tag.
 *   Example: "00000001  2026-01-01  buy milk  #shopping  #home"
 */
export type FormatNotes = (notes: Note[]) => string;

export const HELP_TEXT = [
  "notes add <text> [#tag ...]   add a note",
  "notes list                    list notes",
  "notes search <query>          search text and tags",
  "notes remove <id>             remove a note (full id or 4+ character prefix)",
].join("\n");

/** Process exit codes. */
export const EXIT = { OK: 0, USAGE: 2, DATA: 3, NOT_FOUND: 4 } as const;

/** Output sink, so main() can be tested without a process. */
export interface Io {
  out(line: string): void;
  err(line: string): void;
}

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
