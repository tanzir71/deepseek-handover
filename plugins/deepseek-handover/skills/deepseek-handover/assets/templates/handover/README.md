# Handover

This folder is a complete, pre-planned build for an executor model (DeepSeek V4.1 Flash by
default). It was written by a planner (Claude with the `deepseek-handover` skill).

| File | Owner | Purpose |
|---|---|---|
| `00-OVERVIEW.md` | planner | Requirements, stack, module map, seam matrix, phases |
| `01-CONTRACTS.md` | generated | Every contract file, verbatim (part of every executor prompt) |
| `TASK-GRAPH.json` | planner | Cards, dependencies, file scopes, verify commands |
| `cards/` | planner | One instruction file per card |
| `EXECUTOR-RULES.md` | planner | Rules every executor session follows |
| `PROGRESS.md` | executor + loop | Append-only reports and run log |
| `BLOCKED.md` | executor + loop | Cards that could not pass, for the planner to repair |
| `STATE.json` | loop | Card status (todo / passed / blocked) |
| `loop.config.json` | you | Which harness runs the executor (default `ide`), timeouts |
| `*.ps1` | planner | Run loop, gate, init, next-task |
| `.run/` | loop (gitignored) | Rendered prompts, logs, temp files |

## Run it

No API key or model setup is needed here. The executor is the coding agent in your IDE, which
already has access to the model.

Run the loop in your IDE's terminal. For each card it prints a one-line message (and copies it to
the clipboard). Send that message in a **new** chat of your IDE agent, let the agent finish, then
press Enter in the terminal. The loop runs its own gate and commits the card or stashes the attempt.

```powershell
# See what would run, without starting anything
powershell -NoProfile -ExecutionPolicy Bypass -File handover\run-loop.ps1 -DryRun

# Run until done, blocked, or stopped
powershell -NoProfile -ExecutionPolicy Bypass -File handover\run-loop.ps1

# Useful variants
powershell -NoProfile -ExecutionPolicy Bypass -File handover\run-loop.ps1 -MaxCards 3
powershell -NoProfile -ExecutionPolicy Bypass -File handover\run-loop.ps1 -Card T004
powershell -NoProfile -ExecutionPolicy Bypass -File handover\next-task.ps1 -List
powershell -NoProfile -ExecutionPolicy Bypass -File handover\verify.ps1 -Card T004
```

Use a new agent chat for every card and every retry. To let the loop start the sessions itself,
add `-Harness claude-code` or `-Harness codex`: the loop then runs that CLI headless with the
model access the CLI is already configured with.

The repo must be a git repository with a clean working tree. Each passed card becomes one
commit. Failed attempts are stashed (`git stash list`), never discarded.

## When it stops

If cards are blocked, give `handover/BLOCKED.md` back to the planner ("repair the handover").
The planner edits or splits cards, then resets them; you rerun the loop.
