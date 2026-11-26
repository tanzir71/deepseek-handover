import { test, after } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { JsonNoteStore } from "../../src/storage/json-store.ts";
import { NotesError } from "../../src/contracts/notes.ts";

const dir = mkdtempSync(join(tmpdir(), "notes-store-"));
after(() => rmSync(dir, { recursive: true, force: true }));

const note = { id: "00000001-0000-4000-8000-000000000000", text: "buy milk", tags: ["shopping"], createdAt: "2026-01-01T00:00:01.000Z" };

test("load returns [] when the file is missing", async () => {
  const store = new JsonNoteStore(join(dir, "missing.json"));
  assert.deepEqual(await store.load(), []);
});

test("save writes pretty JSON with a trailing newline", async () => {
  const file = join(dir, "pretty.json");
  await new JsonNoteStore(file).save([note]);
  assert.equal(readFileSync(file, "utf8"), JSON.stringify([note], null, 2) + "\n");
});

test("save creates a missing parent directory", async () => {
  const file = join(dir, "nested", "deeper", "notes.json");
  const store = new JsonNoteStore(file);
  await store.save([note]);
  assert.deepEqual(await store.load(), [note]);
});

test("load throws CORRUPT_DATA on invalid JSON", async () => {
  const file = join(dir, "bad.json");
  writeFileSync(file, "{not json", "utf8");
  await assert.rejects(new JsonNoteStore(file).load(), (e: unknown) => e instanceof NotesError && e.code === "CORRUPT_DATA");
});

test("load throws CORRUPT_DATA when the JSON is not an array", async () => {
  const file = join(dir, "object.json");
  writeFileSync(file, '{"a":1}', "utf8");
  await assert.rejects(new JsonNoteStore(file).load(), (e: unknown) => e instanceof NotesError && e.code === "CORRUPT_DATA");
});
