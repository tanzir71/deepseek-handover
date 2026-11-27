---
name: deepseek-handover
description: Plans a complete application build for a cheaper executor model (DeepSeek V4.1 Flash, run through the coding agent in the user's IDE, Claude Code, Codex or OpenCode) and writes a full handover package into the target repo - frozen contract source files, a dependency-ordered task graph, self-contained build cards, pre-planned seam (integration) cards, phase checkpoints, executor rules, a progress ledger and a PowerShell run loop with verification gates. Use when the user wants to hand an app or feature build to DeepSeek or another mid-tier coding model, asks for handover, handoff, recipe or spec files for an executor model, wants an app broken into atomic coding tasks with the joins planned in advance, or needs to repair a handover after the executor reported BLOCKED cards.
---

# DeepSeek Handover

You are the **planner**. The **executor** (DeepSeek V4.1 Flash by default) reliably solves one
well-specified coding task, and fails at architecture, naming, cross-file coordination and long
sessions. Whole-repo generation fails mostly at the joins: import errors, signature mismatches,
missing registrations. So you do all of the coordination thinking up front and write it down so
completely that the executor only ever makes local, verifiable edits, including the edits that
join modules together.

The handover you produce has five ideas:

1. **Contracts first.** Every shared name (types, port interfaces, entry-point signatures, route,
   command and event names, DB schema, error codes) exists as real, compiling source before any
   card runs. The executor may not invent or change a public name.
2. **Three kinds of card.** *Build* cards fill in one module against the contracts, with tests.
   *Seam* cards connect two finished modules at pre-placed anchors, with the exact code given.
   *Checkpoint* cards close a phase by running the full gate suite plus a smoke test.
3. **The joins are tasks.** Every cross-module edge gets its own seam card, generated from a seam
   matrix. Integration is never left to the executor's judgment or bundled into a build card.
4. **One card = one fresh session = one commit.** State lives in git, `STATE.json` and
   `PROGRESS.md`, never in chat history.
5. **An external gate decides "done".** `verify.ps1` runs the card's commands plus a scope check
   (no files touched outside the card's list). Only the run loop marks a card passed.

## Modes

| Mode | When | Do |
|---|---|---|
| Plan | New app, or a new feature in an existing repo | Workflow A |
| Extend | Add a phase to an existing handover | Workflow A steps 3-9, new cards only; never edit passed cards |
| Repair | `handover/BLOCKED.md` has open entries, or the user says the executor got stuck | Workflow B |
| Audit | User asks you to check a handover | Run `status.py` and `validate_handover.py`, then the executor-proof checklist below |

## Inputs to collect

Ask only for what is missing, in one message, at most three questions:

1. What the app does: features, users, platforms, non-goals.
2. Where it lives: target repo path, and whether it is new (greenfield) or existing (brownfield).
3. Stack. Default by app type from `references/stack-notes/` (Next.js web app, Tauri + Rust
   desktop app, Node + TypeScript CLI/library, .NET Windows tool).
4. Executor harness. Default: the coding agent in the user's IDE (`ide` preset), which already
   has access to the executor model.

Never ask for an API key, endpoint or model credentials, and never put one in the handover.
Model access is the executor agent's own configuration, done by the user outside the handover.

If the user is away or says "your call", choose defaults and record them under **Assumptions** in
`00-OVERVIEW.md`. If the user names competitors or reference apps, use them to shape the feature
list and acceptance criteria.

## Workflow A: plan a handover

Track these steps with a task list. Paths below are relative to the target repo root.
`<skill-dir>` is the folder containing this file (in Claude Code: `${CLAUDE_SKILL_DIR}`).
Run Python as `python` (or `py -3` on Windows). The scripts use only the standard library.

1. **Read before planning.** Read the brief. In a brownfield repo, read the tree, package
   manifests, scripts, existing tests and entry points; the plan will start with a `C0`
   baseline checkpoint that proves the existing tests pass.
2. **Scaffold.** `python <skill-dir>/scripts/scaffold.py <repo>` creates `handover/` from the
   templates, adds `handover/.run/` to `.gitignore`, and adds an executor pointer to `AGENTS.md`
   and `CLAUDE.md`. It never overwrites existing files.
3. **Write `handover/00-OVERVIEW.md`.** Requirements in EARS form, non-goals, assumptions, stack
   with pinned versions, module map, data flow, glossary.
   Read `references/planning-method.md` sections 1-3 first.
4. **Write the contracts** as real source files at their final paths in the repo (for example
   `src/contracts/*.ts`, `src-tauri/src/contracts.rs`), plus fakes and shared contract tests.
   List every contract file in `TASK-GRAPH.json` → `contracts.files`.
   Read `references/planning-method.md` sections 4-5 and the stack note.
5. **Design modules and the seam matrix** in `handover/TASK-GRAPH.json`: `modules` (paths,
   `provides`, `consumes`) and `seams` (one per producer → consumer edge).
   Read `references/seam-tasks.md`.
6. **Plan phases and cards.** Phase 1 is the foundation: bootstrap plus a walking skeleton that
   creates every module file as a stub, places every `@seam:` anchor, and ends green. Then build
   phases, then integration, each phase ending in a checkpoint. For apps over ~15 cards, plan
   one vertical feature slice per phase (build cards, then its seams, then a checkpoint) so
   integration happens early. Apply `references/sizing-rules.md`.
7. **Write every card** into `handover/cards/` from the templates in `handover/cards/_templates/`.
   Each card is self-contained: the contract excerpts it touches pasted verbatim, exact file
   paths, numbered steps naming file and function, code skeletons where the shape is not
   obvious, the exact code for seams, EARS acceptance criteria mapped to test names, and the
   verify commands. Read `references/task-card-schema.md` and `references/verification-gates.md`.
8. **Sync and validate.**
   `python <skill-dir>/scripts/sync_cards.py <repo>/handover` stamps each card's generated scope
   block from the graph, rebuilds `01-CONTRACTS.md` and records contract hashes. Then
   `python <skill-dir>/scripts/validate_handover.py <repo>/handover`. Fix every ERROR. Read every
   WARN and either fix it or accept it consciously. Repeat until there are no errors.
9. **Run the executor-proof checklist** (below) on the skeleton card, every seam card and three
   other cards chosen at random, reading each as if you knew nothing else about the project.
10. **Configure and hand over.** Set the harness in `handover/loop.config.json`: `ide` by
    default, `claude-code` or `codex` only when the user wants the loop to start CLI sessions
    itself (see `references/deepseek-executor.md`). Add no keys or credentials to any preset.
    Commit the handover only if the user asked you to. End with the final message described
    below.

## Workflow B: repair a handover

1. `python <skill-dir>/scripts/status.py <repo>/handover` lists every card's status, attempts
   and open BLOCKED entries.
2. For each blocked card read its BLOCKED.md entry, the logs it names under `handover/.run/logs/`,
   the preserved attempt in `git stash list` (the loop stashes failed work, never discards it),
   and the Deviations section of PROGRESS.md.
3. Classify the cause and apply the matching move from `references/escalation-protocol.md`:
   card defect (vague step, wrong path, missing context), card too big, contract defect,
   environment defect, or executor slip.
4. Never edit a card that has passed. Fix forward with delta cards (`T014a`, `S007b`), a
   `fix` card, or a contract change plus re-verify checkpoint.
5. Re-run sync and validate, reset the repaired cards to `todo` with
   `status.py --reset <ID>`, append `Resolved by planner: <what changed>` under the BLOCKED
   entry and set its status line to `- Status: resolved`. Commit the repair (the loop refuses a
   dirty working tree), then tell the user to rerun the loop.

## Non-negotiable card rules

- **No decisions left to the executor.** The validator flags decision words such as "choose",
  "decide", "figure out", "appropriate", "as needed", "etc.", "TBD", "something like",
  "if necessary", "reasonable". Replace each with the actual decision.
- **Closed file list.** Every file the card creates or modifies is listed in the graph.
  Everything else is read-only or forbidden. Contract files are always forbidden.
- **Inline, don't point.** Paste the exact contract excerpts the card uses. Never write
  "see the contracts".
- **Seams stay separate.** A build card never wires its module into another module. Each
  producer → consumer edge is exactly one seam card that depends on both sides' build cards.
- **Order is physical.** A card may only modify or read files that already exist when it runs:
  created by an ancestor card, or already in the repo. The validator checks this.
- **Verification proves behaviour.** Verify commands run non-interactively, finish in under two
  minutes, and exercise the acceptance criteria, not just compilation.
- **Size for a high success rate.** One concept per card; at most 3 non-test files; about 300
  changed lines; card text under about 6K tokens. If a title needs "and", split it.
- **Mechanical language.** Imperative, numbered steps. Exact paths, names and commands. Code
  skeletons over prose. English only.

## Executor-proof checklist

Read the card cold and answer each question. Any "no" means rewrite the card.

- Could a model that sees only EXECUTOR-RULES, 01-CONTRACTS and this card finish it?
- Is every name it must use (import path, function, type, test name) written out in the card?
- Does every step name a file and a function, class or anchor?
- Is there exactly one way to satisfy each acceptance criterion?
- Do the verify commands fail on a wrong implementation and pass on a right one?
- For seams: is the exact code to insert given, with the anchor and a before/after snippet?
- Does "Do NOT" cover the tempting wrong moves (new dependency, renaming, editing contracts,
  touching another module, deleting or skipping tests)?

## Reference map (read when the step says so)

- `references/planning-method.md`: scope, EARS, stack rules, module map, contracts, fakes,
  contract tests, walking skeleton, phase ordering, brownfield.
- `references/task-card-schema.md`: every TASK-GRAPH field and card section, with good and bad
  examples, inline vs reference, token budgets.
- `references/seam-tasks.md`: seam types, anchor syntax per language, seam matrix, a worked
  seam card, how to verify a join.
- `references/sizing-rules.md`: hard limits, split triggers, how to split, parallel safety.
- `references/verification-gates.md`: gate order, scope check, GATE lines, per-stack commands,
  smoke tests, baseline gate.
- `references/escalation-protocol.md`: executor stop rules, BLOCKED format, loop behaviour on
  failure, planner repair moves, contract changes.
- `references/deepseek-executor.md`: model facts, harness setup (IDE agent, Claude Code, Codex),
  effort per card type, session hygiene, prompt caching, known failure modes.
- `references/stack-notes/`: `node-ts.md`, `nextjs.md`, `tauri-rust.md`, `dotnet.md`.
- `assets/example/notes-cli/`: a complete, validated handover for a small CLI app. Open it when
  unsure what a good card, graph or seam looks like.

## Scripts (run them; read them only to debug)

Planner side, in `<skill-dir>/scripts/` (Python 3.9+, stdlib only):

- `scaffold.py <repo> [--force-templates]`: create `handover/` from templates.
- `sync_cards.py <handover-dir>`: stamp scope blocks, rebuild `01-CONTRACTS.md`, record hashes.
- `validate_handover.py <handover-dir> [--json]`: structural, ordering, seam and lint checks.
- `status.py <handover-dir> [--reset ID ...]`: status table; reset cards after repair.

Executor side, copied into `handover/` by scaffold (Windows PowerShell 5.1+ or PowerShell 7):

- `run-loop.ps1`: init → baseline gate → next card → fresh executor session (a new IDE agent
  chat, or a CLI session the loop starts) → verify → commit or stash + BLOCKED → repeat. Flags:
  `-DryRun`, `-Card <ID>`, `-MaxCards <n>`, `-Harness <name>`.
- `verify.ps1 -Card <ID>`: scope check plus the card's commands; prints `GATE PASS <ID>` or
  `GATE FAIL <ID> <step>`.
- `next-task.ps1 [-List]`, `init.ps1`, `lib.ps1` (shared functions), `loop.config.json`.

## When you cannot write into the repo

In claude.ai without access to the user's files, build the handover in your working directory,
mirroring repo-relative paths (`handover/...`, `src/contracts/...`), run sync and validate there,
then zip it and send it. Tell the user to unzip it at the repo root. If the user's computer is
connected, write the files into their repo folder instead.

## Final message to the user

Keep it short:

- What was planned: number of phases and of build, seam and checkpoint cards; contract files.
- Assumptions you made.
- How to run it, for example: in the IDE's terminal,
  `powershell -ExecutionPolicy Bypass -File handover\run-loop.ps1 -DryRun` (review the first
  prompt), then without `-DryRun`. For each card, send the printed message in a new IDE agent
  chat and press Enter when the agent is done. No API key or model setup is needed.
- What to do when the loop stops on a blocked card: ask you to repair the handover.
