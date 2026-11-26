/**
 * Shared contract suite for every NoteStore implementation. Planner-owned: executors must not edit this file.
 * Usage in a test file: runNoteStoreContract("JsonNoteStore", async () => new JsonNoteStore(tempPath()));
 * makeStore must return a store over EMPTY storage (for a file store: a path that does not exist yet).
 */
import { describe, it } from "node:test";
import assert from "node:assert/strict";
import type { Note, NoteStore } from "./notes.ts";

const SAMPLE: Note[] = [
  { id: "00000001-0000-4000-8000-000000000000", text: "buy milk", tags: ["shopping"], createdAt: "2026-01-01T00:00:01.000Z" },
  { id: "00000002-0000-4000-8000-000000000000", text: "call mum", tags: [], createdAt: "2026-01-01T00:00:02.000Z" },
];

export function runNoteStoreContract(name: string, makeStore: () => Promise<NoteStore>): void {
  describe(`NoteStore contract: ${name}`, () => {
    it("load on empty storage returns []", async () => {
      const store = await makeStore();
      assert.deepEqual(await store.load(), []);
    });
    it("save then load returns the same notes in order", async () => {
      const store = await makeStore();
      await store.save(SAMPLE);
      assert.deepEqual(await store.load(), SAMPLE);
    });
    it("save replaces the previous list", async () => {
      const store = await makeStore();
      await store.save(SAMPLE);
      await store.save([SAMPLE[1]]);
      assert.deepEqual(await store.load(), [SAMPLE[1]]);
    });
    it("loaded notes are copies", async () => {
      const store = await makeStore();
      await store.save(SAMPLE);
      const first = await store.load();
      first[0].text = "changed";
      assert.equal((await store.load())[0].text, "buy milk");
    });
  });
}
