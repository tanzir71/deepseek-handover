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
