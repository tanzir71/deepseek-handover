import type { Main } from "../contracts/cli.ts";
import { EXIT, HELP_TEXT } from "../contracts/cli.ts";
import { NotesError } from "../contracts/notes.ts";
import { parseArgs } from "./parse-args.ts";
import { formatNotes } from "./format.ts";
// @seam:imports

/** Composition root. Seam cards insert code at the @seam anchors; keep every anchor line. */
export const main: Main = async (argv, env, io) => {
  const command = parseArgs(argv);
  if (command.kind === "help") {
    io.out(HELP_TEXT);
    return EXIT.OK;
  }
  if (command.kind === "error") {
    io.err(command.message);
    return EXIT.USAGE;
  }
  const dataPath = env.NOTES_FILE ? env.NOTES_FILE : "notes.json";
  // @seam:compose
  try {
    // @seam:dispatch
    io.err("Not wired yet.");
    return EXIT.USAGE;
  } catch (error) {
    if (error instanceof NotesError) {
      io.err(error.message);
      if (error.code === "CORRUPT_DATA") return EXIT.DATA;
      if (error.code === "NOT_FOUND") return EXIT.NOT_FOUND;
      return EXIT.USAGE;
    }
    throw error;
  }
};
