import { test, after } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const dir = mkdtempSync(join(tmpdir(), "notes-e2e-"));
after(() => rmSync(dir, { recursive: true, force: true }));

function run(dataFile: string, ...args: string[]) {
  const r = spawnSync(process.execPath, ["src/cli/bin.ts", ...args], {
    env: { ...process.env, NOTES_FILE: dataFile },
    encoding: "utf8",
  });
  return { code: r.status, out: r.stdout.trim(), err: r.stderr.trim() };
}

test("list on a missing data file prints No notes.", () => {
  const r = run(join(dir, "empty.json"), "list");
  assert.equal(r.code, 0);
  assert.equal(r.out, "No notes.");
});

test("add, list, search and remove round-trip through the JSON file", () => {
  const file = join(dir, "flow.json");
  const added = run(file, "add", "buy", "milk", "#shopping");
  assert.equal(added.code, 0);
  assert.match(added.out, /^Added [0-9a-f]{8}$/);
  const short = added.out.slice("Added ".length);

  const listed = run(file, "list");
  assert.equal(listed.code, 0);
  assert.match(listed.out, new RegExp(`^${short}  \\d{4}-\\d{2}-\\d{2}  buy milk  #shopping$`));

  assert.equal(run(file, "search", "MILK").out, listed.out);
  assert.equal(run(file, "search", "#shopping").out, listed.out);

  const removed = run(file, "remove", short);
  assert.equal(removed.code, 0);
  assert.equal(removed.out, `Removed ${short}`);
  assert.equal(run(file, "list").out, "No notes.");
});

test("usage errors exit 2", () => {
  const r = run(join(dir, "usage.json"), "add");
  assert.equal(r.code, 2);
  assert.equal(r.err, "Usage: notes add <text> [#tag ...]");
});

test("unknown id exits 4", () => {
  const r = run(join(dir, "missing-id.json"), "remove", "abcdef12");
  assert.equal(r.code, 4);
  assert.equal(r.err, "No note with that id.");
});

test("corrupt data file exits 3", () => {
  const file = join(dir, "corrupt.json");
  writeFileSync(file, "{oops", "utf8");
  const r = run(file, "list");
  assert.equal(r.code, 3);
  assert.equal(r.err, "Data file is corrupt.");
});
