import type { FormatNotes } from "../contracts/cli.ts";

/** Output formatter. */
export const formatNotes: FormatNotes = (notes) => {
  if (notes.length === 0) return "No notes.";
  return notes
    .map((n) => `${n.id.slice(0, 8)}  ${n.createdAt.slice(0, 10)}  ${n.text}` + n.tags.map((t) => `  #${t}`).join(""))
    .join("\n");
};
