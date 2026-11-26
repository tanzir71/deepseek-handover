import type { ParseArgs } from "../contracts/cli.ts";
import { USAGE } from "../contracts/cli.ts";

/** Argument parser. */
export const parseArgs: ParseArgs = (argv) => {
  if (argv.length === 0) return { kind: "help" };
  const [first, ...rest] = argv;
  if (first === "help" || first === "--help" || first === "-h") return { kind: "help" };
  if (first === "add") {
    const tags = rest.filter((w) => w.startsWith("#")).map((w) => w.slice(1));
    const text = rest.filter((w) => !w.startsWith("#")).join(" ").trim();
    if (text === "") return { kind: "error", message: USAGE.ADD };
    return { kind: "add", text, tags };
  }
  if (first === "list") {
    return rest.length === 0 ? { kind: "list" } : { kind: "error", message: USAGE.LIST };
  }
  if (first === "search") {
    const query = rest.join(" ").trim();
    return query === "" ? { kind: "error", message: USAGE.SEARCH } : { kind: "search", query };
  }
  if (first === "remove") {
    return rest.length === 1 ? { kind: "remove", id: rest[0] } : { kind: "error", message: USAGE.REMOVE };
  }
  return { kind: "error", message: `Unknown command: ${first}` };
};
