import { test } from "node:test";
import assert from "node:assert/strict";
import { formatNotes } from "../../src/cli/format.ts";

test("empty list", () => {
  assert.equal(formatNotes([]), "No notes.");
});

test("one line per note with tags", () => {
  const out = formatNotes([
    { id: "00000001-0000-4000-8000-000000000000", text: "buy milk", tags: ["shopping", "home"], createdAt: "2026-01-01T00:00:01.000Z" },
    { id: "00000002-0000-4000-8000-000000000000", text: "call mum", tags: [], createdAt: "2026-01-02T00:00:02.000Z" },
  ]);
  assert.equal(out, "00000001  2026-01-01  buy milk  #shopping  #home\n00000002  2026-01-02  call mum");
});
