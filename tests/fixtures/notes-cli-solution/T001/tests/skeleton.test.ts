import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runNoteStoreContract } from "../src/contracts/note-store.contract.ts";
import { InMemoryNoteStore } from "../src/contracts/fakes.ts";
import { JsonNoteStore } from "../src/storage/json-store.ts";
import { createNotesService } from "../src/core/notes-service.ts";
import { parseArgs } from "../src/cli/parse-args.ts";
import { formatNotes } from "../src/cli/format.ts";
import { main } from "../src/cli/main.ts";

test("every module entry point is exported", () => {
  assert.equal(typeof JsonNoteStore, "function");
  assert.equal(typeof createNotesService, "function");
  assert.equal(typeof parseArgs, "function");
  assert.equal(typeof formatNotes, "function");
  assert.equal(typeof main, "function");
});

runNoteStoreContract("InMemoryNoteStore", async () => new InMemoryNoteStore());

test("main.ts has every seam anchor", () => {
  const source = readFileSync("src/cli/main.ts", "utf8");
  for (const anchor of ["// @seam:imports", "// @seam:compose", "// @seam:dispatch"]) {
    assert.ok(source.includes(anchor), `missing ${anchor}`);
  }
});
