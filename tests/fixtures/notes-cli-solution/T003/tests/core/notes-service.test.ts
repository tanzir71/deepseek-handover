import { test } from "node:test";
import assert from "node:assert/strict";
import { createNotesService } from "../../src/core/notes-service.ts";
import { InMemoryNoteStore, fixedDeps } from "../../src/contracts/fakes.ts";
import { NotesError } from "../../src/contracts/notes.ts";

function setup() {
  const store = new InMemoryNoteStore();
  return { store, service: createNotesService(store, fixedDeps()) };
}

const isCode = (code: string) => (e: unknown) => e instanceof NotesError && e.code === code;

test("add trims text and stores the note", async () => {
  const { store, service } = setup();
  const note = await service.add("  buy milk  ");
  assert.deepEqual(note, { id: "00000001-0000-4000-8000-000000000000", text: "buy milk", tags: [], createdAt: "2026-01-01T00:00:01.000Z" });
  assert.deepEqual(await store.load(), [note]);
});

test("add normalizes tags", async () => {
  const { service } = setup();
  const note = await service.add("x", [" #Home", "home", "", "Work "]);
  assert.deepEqual(note.tags, ["home", "work"]);
});

test("add rejects blank text", async () => {
  const { service } = setup();
  await assert.rejects(service.add("   "), isCode("EMPTY_TEXT"));
});

test("list sorts by createdAt and keeps stored order for ties", async () => {
  const store = new InMemoryNoteStore([
    { id: "b", text: "second", tags: [], createdAt: "2026-01-02T00:00:00.000Z" },
    { id: "a", text: "first", tags: [], createdAt: "2026-01-01T00:00:00.000Z" },
    { id: "c", text: "tie", tags: [], createdAt: "2026-01-02T00:00:00.000Z" },
  ]);
  const service = createNotesService(store, fixedDeps());
  assert.deepEqual((await service.list()).map((n) => n.id), ["a", "b", "c"]);
});

test("search is case-insensitive on text", async () => {
  const { service } = setup();
  await service.add("Buy MILK");
  await service.add("call mum");
  assert.deepEqual((await service.search("milk")).map((n) => n.text), ["Buy MILK"]);
});

test("search matches tags with or without #", async () => {
  const { service } = setup();
  await service.add("a", ["home"]);
  await service.add("b", ["work"]);
  assert.deepEqual((await service.search("#Home")).map((n) => n.text), ["a"]);
  assert.deepEqual((await service.search("work")).map((n) => n.text), ["b"]);
});

test("search rejects blank query", async () => {
  const { service } = setup();
  await assert.rejects(service.search("  "), isCode("EMPTY_QUERY"));
});

test("remove by full id", async () => {
  const { store, service } = setup();
  const a = await service.add("a");
  await service.add("b");
  assert.deepEqual(await service.remove(a.id), a);
  assert.deepEqual((await store.load()).map((n) => n.text), ["b"]);
});

test("remove by unique prefix of 4+ characters", async () => {
  const { service } = setup();
  await service.add("a");
  const b = await service.add("b");
  assert.deepEqual(await service.remove("00000002"), b);
});

test("remove throws NOT_FOUND for short, missing or ambiguous ids", async () => {
  const { service } = setup();
  await service.add("a");
  await service.add("b");
  await assert.rejects(service.remove("000"), isCode("NOT_FOUND"));
  await assert.rejects(service.remove("ffffffff"), isCode("NOT_FOUND"));
  await assert.rejects(service.remove("0000"), isCode("NOT_FOUND"));
});
