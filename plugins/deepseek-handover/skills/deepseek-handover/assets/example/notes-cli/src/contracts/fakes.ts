/**
 * Test doubles for the contracts. Planner-owned: executors must not edit this file.
 */
import type { Note, NoteStore } from "./notes.ts";

/** In-memory NoteStore. Stores deep copies so callers cannot mutate stored notes. */
export class InMemoryNoteStore implements NoteStore {
  private notes: Note[];
  saveCount = 0;
  constructor(initial: Note[] = []) {
    this.notes = structuredClone(initial);
  }
  async load(): Promise<Note[]> {
    return structuredClone(this.notes);
  }
  async save(notes: Note[]): Promise<void> {
    this.saveCount += 1;
    this.notes = structuredClone(notes);
  }
}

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
      t += 1;
      return new Date(Date.UTC(2026, 0, 1, 0, 0, t));
    },
  };
}
