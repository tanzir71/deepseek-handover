import { test } from "node:test";
import assert from "node:assert/strict";
import { parseArgs } from "../../src/cli/parse-args.ts";
import { USAGE } from "../../src/contracts/cli.ts";

test("help forms", () => {
  for (const argv of [[], ["help"], ["--help"], ["-h"]]) assert.deepEqual(parseArgs(argv), { kind: "help" });
});

test("add splits text and tags", () => {
  assert.deepEqual(parseArgs(["add", "buy", "#shopping", "milk", "#home"]), { kind: "add", text: "buy milk", tags: ["shopping", "home"] });
});

test("add without text is a usage error", () => {
  assert.deepEqual(parseArgs(["add", "#only"]), { kind: "error", message: USAGE.ADD });
  assert.deepEqual(parseArgs(["add"]), { kind: "error", message: USAGE.ADD });
});

test("list takes no arguments", () => {
  assert.deepEqual(parseArgs(["list"]), { kind: "list" });
  assert.deepEqual(parseArgs(["list", "x"]), { kind: "error", message: USAGE.LIST });
});

test("search joins words", () => {
  assert.deepEqual(parseArgs(["search", "buy", "milk"]), { kind: "search", query: "buy milk" });
  assert.deepEqual(parseArgs(["search"]), { kind: "error", message: USAGE.SEARCH });
});

test("remove takes exactly one id", () => {
  assert.deepEqual(parseArgs(["remove", "0000abcd"]), { kind: "remove", id: "0000abcd" });
  assert.deepEqual(parseArgs(["remove"]), { kind: "error", message: USAGE.REMOVE });
  assert.deepEqual(parseArgs(["remove", "a", "b"]), { kind: "error", message: USAGE.REMOVE });
});

test("unknown command", () => {
  assert.deepEqual(parseArgs(["frobnicate"]), { kind: "error", message: "Unknown command: frobnicate" });
});
