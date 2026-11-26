import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname } from "node:path";
import type { Note, NoteStore } from "../contracts/notes.ts";
import { NotesError } from "../contracts/notes.ts";

/** NoteStore backed by one JSON file. */
export class JsonNoteStore implements NoteStore {
  readonly filePath: string;

  constructor(filePath: string) {
    this.filePath = filePath;
  }

  async load(): Promise<Note[]> {
    let raw: string;
    try {
      raw = await readFile(this.filePath, "utf8");
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === "ENOENT") return [];
      throw error;
    }
    let data: unknown;
    try {
      data = JSON.parse(raw);
    } catch {
      throw new NotesError("CORRUPT_DATA");
    }
    if (!Array.isArray(data)) throw new NotesError("CORRUPT_DATA");
    return data as Note[];
  }

  async save(notes: Note[]): Promise<void> {
    await mkdir(dirname(this.filePath), { recursive: true });
    await writeFile(this.filePath, JSON.stringify(notes, null, 2) + "\n", "utf8");
  }
}
