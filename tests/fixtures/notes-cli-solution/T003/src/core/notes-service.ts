import type { CreateNotesService, Note } from "../contracts/notes.ts";
import { NotesError } from "../contracts/notes.ts";

function normalizeTags(tags: string[]): string[] {
  const out: string[] = [];
  for (const raw of tags) {
    const tag = raw.trim().replace(/^#/, "").toLowerCase();
    if (tag !== "" && !out.includes(tag)) out.push(tag);
  }
  return out;
}

function sortByCreatedAt(notes: Note[]): Note[] {
  return notes
    .map((note, index) => ({ note, index }))
    .sort((a, b) => (a.note.createdAt < b.note.createdAt ? -1 : a.note.createdAt > b.note.createdAt ? 1 : a.index - b.index))
    .map((entry) => entry.note);
}

/** Application service factory. */
export const createNotesService: CreateNotesService = (store, deps = {}) => {
  const now = deps.now ?? (() => new Date());
  const newId = deps.newId ?? (() => globalThis.crypto.randomUUID());

  return {
    async add(text, tags = []) {
      const trimmed = text.trim();
      if (trimmed === "") throw new NotesError("EMPTY_TEXT");
      const note: Note = { id: newId(), text: trimmed, tags: normalizeTags(tags), createdAt: now().toISOString() };
      const notes = await store.load();
      notes.push(note);
      await store.save(notes);
      return note;
    },

    async list() {
      return sortByCreatedAt(await store.load());
    },

    async search(query) {
      const trimmed = query.trim();
      if (trimmed === "") throw new NotesError("EMPTY_QUERY");
      const q = trimmed.toLowerCase().replace(/^#/, "");
      const notes = sortByCreatedAt(await store.load());
      return notes.filter((n) => n.text.toLowerCase().includes(q) || n.tags.includes(q));
    },

    async remove(idOrPrefix) {
      const key = idOrPrefix.trim();
      const notes = await store.load();
      let index = notes.findIndex((n) => n.id === key);
      if (index === -1 && key.length >= 4) {
        const matches = notes.map((n, i) => (n.id.startsWith(key) ? i : -1)).filter((i) => i !== -1);
        if (matches.length === 1) index = matches[0];
      }
      if (index === -1) throw new NotesError("NOT_FOUND");
      const [removed] = notes.splice(index, 1);
      await store.save(notes);
      return removed;
    },
  };
};
