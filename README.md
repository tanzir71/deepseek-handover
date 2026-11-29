# DeepSeek Handover

A Claude skill that turns an app idea into a **complete, pre-planned build** that a cheaper coding
model can execute one small task at a time. Claude plans; DeepSeek V4.1 Flash (or another
mid-tier model) implements; a PowerShell run loop checks every step.

The point is the joins. Mid-tier models solve single coding tasks well but fail at coordinated
whole-app builds, and the failures cluster at integration: wrong imports, mismatched signatures,
modules that were never wired together. This skill makes every integration step its own
pre-planned **seam card** with the exact code to insert at a pre-placed anchor, so the executor
never has to work out how the pieces fit.

```
 You + Claude (planner, this skill)                     DeepSeek (executor)
 ─────────────────────────────────                     ─────────────────────
 brief ─► contracts (real source) ─► task graph         one fresh session per card
        ─► build cards  ─► seam cards ─► checkpoints    │
        ─► validate ─► handover/ in your repo ──────────►  run-loop.ps1
                                                        │   prompt = rules + contracts + card
                ▲                                       │   executor edits only its files
                │  repair (split, fix, delta cards)     │   verify.ps1: scope + tests
                └──────── handover/BLOCKED.md ◄─────────┤   pass → commit   fail → stash, retry once, BLOCKED
```

## What the planner produces

| Artifact | Purpose |
|---|---|
| `handover/00-OVERVIEW.md` | EARS requirements, non-goals, pinned stack, module map, seam matrix, phases |
| Contract files (e.g. `src/contracts/*.ts`) | Every shared name as real, compiling source: types, ports, signatures, error codes, fakes, shared contract tests. Frozen for the executor |
| `handover/TASK-GRAPH.json` | Cards, dependencies, exact file scopes, verify commands, budgets |
| `handover/cards/T###-*.md` | **Build cards**: one module, one concept, tests given verbatim |
| `handover/cards/S###-*.md` | **Seam cards**: one join between two finished modules, exact code at `@seam:` anchors, a test that crosses the boundary |
| `handover/cards/C#-*.md` | **Checkpoint cards**: full suite plus smoke test at the end of each phase |
| `handover/EXECUTOR-RULES.md` | The rules every DeepSeek session follows (stop conditions, file boundaries, BLOCKED format) |
| `handover/*.ps1` | Run loop, verify gate, init, next-task (Windows PowerShell 5.1+ or PowerShell 7) |
| `handover/PROGRESS.md`, `BLOCKED.md`, `STATE.json` | Ledgers: reports, escalations, status. State lives in git, never in chat history |

The validator checks the plan before anything runs: dependency cycles, a file used before the card
that creates it, contract files in a card's scope, stale generated blocks, every consumed symbol
having a planned seam, checkpoints covering their phase, card size limits, and decision words
("choose", "as needed", "etc.") that would leave a choice to the executor.

## Install

### Claude on the web, desktop or mobile (claude.ai)

1. Settings → Capabilities: turn on **Code execution and file creation** (called **Create and
   edit files** in the newer settings layout).
2. Download [`dist/deepseek-handover.zip`](https://github.com/tanzir71/deepseek-handover/raw/main/dist/deepseek-handover.zip)
   from this repo (rebuild it any time with `python tools/package_skill.py`).
3. Customize → Skills → **+** → **Create skill** → **Upload a skill**, and choose the zip.
4. Make sure the skill is toggled on. Claude uses it automatically when you ask for a handover.

Custom skills you upload are private to your account.

### Claude Code: as a plugin (recommended)

```powershell
claude plugin marketplace add tanzir71/deepseek-handover
claude plugin install deepseek-handover@tanzir71-skills
```

Inside a session the same works with `/plugin marketplace add tanzir71/deepseek-handover`.
Claude loads the skill when your request matches it, or you can call it directly with
`/deepseek-handover:deepseek-handover`. If the repo is private, Claude Code uses your git
credentials to fetch it.

### Claude Code: as a personal skill

```powershell
git clone https://github.com/tanzir71/deepseek-handover
cd deepseek-handover
powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1
```

This copies the skill to `%USERPROFILE%\.claude\skills\deepseek-handover` (call it with
`/deepseek-handover`). Rerun with `-Force` to update; the previous copy is kept as a backup.

## Requirements

| Side | Needs |
|---|---|
| Planner (Claude) | Python 3.9+ for the planner scripts (standard library only). claude.ai's sandbox already has it |
| Executor (your PC) | git, Windows PowerShell 5.1 or PowerShell 7, the app's toolchain (Node, pnpm, Rust...), and a coding agent that already has access to the executor model: the agent in your IDE (default), or Claude Code / Codex CLI. The handover needs no API key |

## Use it

### 1. Plan

Ask Claude, naming the app, the repo and (ideally) reference products:

> Use deepseek-handover to plan a Tauri + React desktop app that tracks reading time per book,
> with a library view, a timer and weekly stats. Repo: `C:\Users\tanzir\Developer\readtime`
> (new). Reference apps: Bookly, Literal.

Claude asks at most three questions if something important is missing, then:

1. scaffolds `handover/` in the repo,
2. writes the overview and the contract files,
3. builds the task graph and seam matrix,
4. writes every card,
5. runs `sync_cards.py` and `validate_handover.py` until there are no errors,
6. reviews the seam cards and a sample of the others as if it knew nothing else.

In claude.ai without access to your files, Claude builds the same tree in its sandbox and gives
you a zip to unzip at your repo root. With the Claude desktop app connected to a folder, it
writes straight into the repo.

Read `handover/00-OVERVIEW.md` and skim a few cards before you run anything. A worked example
lives in `plugins/deepseek-handover/skills/deepseek-handover/assets/example/notes-cli/`.

### 2. The executor

There is nothing to set up in the handover. It never asks for, stores or passes an API key, an
endpoint or a model name: the executor is a coding agent you have already configured with access
to the model (DeepSeek V4.1 Flash, for example).

The default harness is `ide`, the coding agent in your IDE. You run the loop in the IDE's
terminal and the cards in the IDE's agent chat. For each card the loop prints a one-line message
(also copied to the clipboard) that tells the agent to read the rules, the contracts and the
card. Send it in a **new** chat, let the agent finish, then press Enter in the terminal and the
loop runs its own gate. Use a new chat for every card and every retry. If your IDE has
reasoning-effort or turn-limit settings, the loop prints the card's suggested values.

To let the loop start the sessions itself, use `-Harness claude-code` or `-Harness codex` (or
set `harness` in `handover/loop.config.json`). Those presets run the CLI headless with the model
access it is already configured with; the loop adds no environment variables. Check that the CLI
really points at the executor model first: a Claude Code that is not set up for DeepSeek runs the
cards on its normal Claude model. The `claude-code` preset runs `claude -p` with the card on
stdin, rules and contracts appended to the system prompt (a byte-stable prefix that DeepSeek
caches), `--permission-mode acceptEdits`, an allow-list that only permits file edits and the
verify script, git history commands denied, `--max-turns` from the card budget and `--effort`
from the card.

### 3. Run

From the repo root, in your IDE's terminal:

```powershell
git add -A; git commit -m "handover: plan"     # the loop needs a clean working tree

powershell -NoProfile -ExecutionPolicy Bypass -File handover\run-loop.ps1 -DryRun   # see the first prompt
powershell -NoProfile -ExecutionPolicy Bypass -File handover\run-loop.ps1           # run until done or blocked
```

For every card the loop:

1. picks the first card whose dependencies have passed,
2. renders `handover/.run/PROMPT-<ID>.md`,
3. hands it to a fresh executor session: with `ide` it shows you the message for a new agent
   chat and waits for Enter; with a CLI preset it starts the session itself, with a timeout,
4. runs `verify.ps1` itself.

On a pass it commits `<ID>: <title>`. On a fail it stashes the attempt (`git stash push -u`) and
retries once in a new session, with a note about what failed. If the retry fails too, it writes a
BLOCKED entry and moves on to cards that don't depend on the blocked one. Nothing is deleted:
attempts stay in `git stash list` and logs stay in `handover\.run\logs`.

| Command | What it does |
|---|---|
| `run-loop.ps1 -MaxCards 3` | Stop after three cards |
| `run-loop.ps1 -Card T004` | Run one specific card (its dependencies must have passed) |
| `run-loop.ps1 -Harness claude-code` | Use another preset from `loop.config.json` (`claude-code`, `codex`) |
| `next-task.ps1 -List` | Status table and the next ready card |
| `verify.ps1 -Card T004` | Run one card's gate by hand |
| `init.ps1` | Check tools and run the project's init commands |

### 4. When a card blocks

Give it back to the planner:

> Repair the handover in `C:\Users\tanzir\Developer\readtime`.

Claude reads `BLOCKED.md`, the logs and the stashed attempt, then fixes forward. It can edit or
split the card, add a fix card, or change a contract and add re-verify checkpoints. It never
edits a card that has passed. It resets the repaired cards and commits the repair; then you rerun
the loop.

## Configuration: `handover/loop.config.json`

| Key | Default | Meaning |
|---|---|---|
| `harness` | `ide` | Preset used by the loop |
| `session_timeout_min` | 30 | Wall-clock limit per CLI executor session; the process tree is killed after it (not enforced for `ide`) |
| `max_session_restarts` | 1 | Fresh-session retries after a failed gate before BLOCKED |
| `stop_after_blocked` | 2 | Stop after this many blocked cards in a row (usually a plan problem) |
| `harnesses.<name>` | | Manual (IDE) presets: `"mode": "manual"` and `message`. CLI presets: `exe`, `args`, `prompt_mode` (`stdin` or `file-ref`), optional `env` (values may use `${env:NAME}`). Placeholders in `message` and `args`: `{PREFIX_FILE}`, `{PROMPT_FILE}`, `{CARD_ID}`, `{MAX_TURNS}`, `{EFFORT}` |

No preset sets a key, endpoint or model. The `claude-code` and `codex` presets assume the CLI is
already configured for the executor model (DeepSeek's
[Claude Code](https://api-docs.deepseek.com/quick_start/agent_integrations/claude_code/) and
[Codex](https://api-docs.deepseek.com/quick_start/agent_integrations/codex/) guides); check
`codex exec --help` for your version and adjust its args.

## Repository layout

```
.claude-plugin/marketplace.json            Claude Code marketplace (this repo)
plugins/deepseek-handover/
  .claude-plugin/plugin.json               plugin manifest
  skills/deepseek-handover/                THE SKILL (this folder is what the zip contains)
    SKILL.md                               workflow: plan, extend, repair, audit
    references/                            planning method, card schema, seams, sizing, gates,
                                           escalation, DeepSeek executor notes, stack notes
    assets/templates/handover/             everything scaffolded into a target repo
    assets/example/notes-cli/              complete worked handover (validated, 10 cards)
    scripts/                               scaffold.py, sync_cards.py, validate_handover.py, status.py
tests/                                     unit tests (planner scripts) and the run-loop e2e test
tools/package_skill.py                     builds dist/deepseek-handover.zip
install.ps1                                copies the skill into ~/.claude/skills
docs/RESEARCH.md                           the research behind the design, with sources
```

## Test the skill itself

```powershell
python -m unittest discover -s tests -v                                     # planner scripts
powershell -NoProfile -ExecutionPolicy Bypass -File tests\e2e-loop.ps1      # run loop, no API key needed
python tools\package_skill.py                                               # rebuild the zip
```

The e2e test builds throwaway git repos from the worked example and drives the real run loop with
a scripted stand-in for DeepSeek. It covers a dry run, a full 10-card run, a rerun with the
baseline gate, a scope violation that is retried once and then blocked with both attempts
stashed, an executor-raised BLOCKED entry, and a tampered contract failing the gate.

## Limits and caveats

- The sizing numbers (3 non-test files, ~300 changed lines, ~6K-token cards, 30-minute sessions)
  are starting heuristics. Calibrate them with your own first-attempt pass rate and BLOCKED count.
- DeepSeek's benchmark numbers for V4.1 Flash are vendor-reported. The loop and drift failure
  modes come from issue trackers and community reports. See `docs/RESEARCH.md`.
- With the CLI presets the executor can only edit files and run the verify script. With `ide`,
  your IDE agent's own permission settings apply; either way the scope gate rejects any change
  outside the card's files. Dependency installs belong in the skeleton card's verify list or in
  `project.init`, not in the executor's hands.
- In `ide` mode the loop cannot cap turns or time. Stop a chat that loops or stalls, then press
  Enter; the gate decides as usual.
- Model names, prices and harness flags change. `references/deepseek-executor.md` is dated;
  re-check DeepSeek's docs before relying on a number.

<!-- claude-skills-index:start -->
## Skills built with Claude

Every Claude Code skill in this collection, kept in sync from [tanzir71/claude-skills](https://github.com/tanzir71/claude-skills).

| Skill | What it does |
|---|---|
| [tanziro-brand](https://github.com/tanzir71/tanziro-brand) | The Tanziro brand design system for any visual work: Figma tokens as CSS/TS/JSON, components, script patterns, icons, templates, a renderer and a brand linter. |
| [explainer-video](https://github.com/tanzir71/explainer-video) | Research a topic and build a 5–6 minute Remotion explainer in the light brand, with a cloned Speechify voiceover, analyst charts and Pexels media. |
| [fireship-video](https://github.com/tanzir71/fireship-video) | Fireship-paced developer explainer in Remotion, in the dark brand: code focus, live terminals, architecture diagrams and kinetic callouts. |
| [publish-video](https://github.com/tanzir71/publish-video) | Publish a finished video to YouTube and a Facebook Page with SEO titles, descriptions, chapters and tags, through the built-in browser. |
| [social-post](https://github.com/tanzir71/social-post) | Daily content engine: research 316 sources, write copy and build brand posts in Figma from kit parts with fitted script-pattern fades. Runs from a scheduled task. |
| [deepseek-handover](https://github.com/tanzir71/deepseek-handover) (this repo) | Plan a full app build for a cheaper executor model: frozen contracts, build and seam cards, checkpoints and a PowerShell run loop. |
<!-- claude-skills-index:end -->
