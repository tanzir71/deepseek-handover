import type { Main } from "../contracts/cli.ts";
import { EXIT, HELP_TEXT } from "../contracts/cli.ts";
import { NotesError } from "../contracts/notes.ts";
import { parseArgs } from "./parse-args.ts";
import { formatNotes } from "./format.ts";
import { JsonNoteStore } from "../storage/json-store.ts";
import { createNotesService } from "../core/notes-service.ts";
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
  const store = new JsonNoteStore(dataPath);
  const service = createNotesService(store);
  // @seam:compose
  try {
    if (command.kind === "add") {
      const note = await service.add(command.text, command.tags);
      io.out(`Added ${note.id.slice(0, 8)}`);
      return EXIT.OK;
    }
    if (command.kind === "list") {
      io.out(formatNotes(await service.list()));
      return EXIT.OK;
    }
    if (command.kind === "search") {
      io.out(formatNotes(await service.search(command.query)));
      return EXIT.OK;
    }
    const removed = await service.remove(command.id);
    io.out(`Removed ${removed.id.slice(0, 8)}`);
    return EXIT.OK;
    // @seam:dispatch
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
