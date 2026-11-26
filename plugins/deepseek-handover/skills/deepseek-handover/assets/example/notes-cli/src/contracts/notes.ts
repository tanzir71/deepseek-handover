/**
 * Domain contracts for notes-cli. Planner-owned: executors must not edit this file.
 * Runs under Node type stripping: types, constants and one error class only. No enums.
 */

/** A single note. `id` is a UUID string; `createdAt` is an ISO-8601 UTC string. */
export interface Note {
  id: string;
  text: string;
  tags: string[];
  createdAt: string;
}

/** Error codes and their exact user-visible messages. */
export const NOTES_ERRORS = {
  EMPTY_TEXT: "Note text must not be empty.",
  EMPTY_QUERY: "Search query must not be empty.",
  NOT_FOUND: "No note with that id.",
  CORRUPT_DATA: "Data file is corrupt.",
} as const;

export type NotesErrorCode = keyof typeof NOTES_ERRORS;

/** The only error type thrown by storage and core. `message` is always NOTES_ERRORS[code]. */
export class NotesError extends Error {
  readonly code: NotesErrorCode;
  constructor(code: NotesErrorCode) {
    super(NOTES_ERRORS[code]);
    this.name = "NotesError";
    this.code = code;
  }
}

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
