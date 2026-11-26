import { after } from "node:test";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { runNoteStoreContract } from "../../src/contracts/note-store.contract.ts";
import { JsonNoteStore } from "../../src/storage/json-store.ts";

const dir = mkdtempSync(join(tmpdir(), "notes-contract-"));
after(() => rmSync(dir, { recursive: true, force: true }));

let n = 0;
runNoteStoreContract("JsonNoteStore", async () => {
  n += 1;
  return new JsonNoteStore(join(dir, `store-${n}`, "notes.json"));
});
