# Sizing rules

Cards are sized for a high success rate, not a coin flip. METR's time-horizon data shows models
succeed far more often on tasks a human does in under an hour than on half-day tasks, and the
80%-reliability horizon is roughly an order of magnitude shorter than the 50% one. A mid-tier
model sits well below the frontier, so each card targets well under an hour of human effort.

These limits are starting heuristics. Tune them with your own run data (first-attempt pass rate,
BLOCKED count per phase).

## Hard limits per card

| Limit | Value | Enforced by |
|---|---|---|
| Concepts | 1 (one component, store, command, migration, mapper) | You |
| Non-test files created or modified | ≤ 3 | `validate_handover.py` (ERROR above `budget.max_files`) |
| Changed lines | ≤ ~300 | You (estimate) |
| Card text | ≤ ~6K tokens | Validator WARN |
| Prompt (rules + contracts + card) | ≤ ~15K tokens | Validator WARN |
| Agent turns | ≤ 40 (`max_turns`) | Harness flag |
| Session wall clock | ≤ 30 min (`session_timeout_min`) | `run-loop.ps1` |
| Verify runtime | < 2 min per card | You (`timeout_sec`) |
| Human-equivalent effort | ≤ 30-45 min | You |

Seam cards: 1-3 files, under 60 changed lines.

## Split triggers

Split the card if any of these is true:

- The title needs "and".
- It consumes more than 2 contract interfaces.
- It touches more than one module.
- It needs a new external dependency (put dependency installs in their own card, or in the
  skeleton).
- It mixes UI and persistence, or UI and network.
- A step contains "figure out", "design", "decide", or anything you could not write as code.
- The acceptance criteria list has more than ~6 items.
- The stub it fills has more than ~5 functions.

## How to split

| Situation | Split into |
|---|---|
| Module with several functions | One card per function group that shares state (`load/save`, then `search`) |
| Component with logic | Pure logic/hook card (unit tests), then presentational component card (story + render test) |
| Endpoint | Validation + handler logic card (unit tests on the pure function), then route wiring as a seam |
| Persistence | Schema/migration card, then repository card against the contract suite |
| Feature with an algorithm | Algorithm card (`effort: max`, test vectors given), then integration seam |

Every new card from a split gets its own acceptance criteria and verify commands. If you cannot
write a verify command for a piece, it is not a card; merge it back into the card it serves.

## Do not over-split

Each split adds a join. If two pieces always change together, share private helpers, and live in
one file, keep them in one card. Prefer 15-40 cards for a small app and 40-120 for a medium one.

## Parallel safety

`parallel_safe: true` only when the card's create/modify list does not overlap with any other
card that could be ready at the same time (same phase, satisfied dependencies). Shared files such
as `package.json`, lockfiles, barrel `index.ts` files and composition roots are never parallel
safe: route all edits to them through the skeleton or through seam cards.

## Budget fields

```json
"budget": { "max_files": 3, "max_changed_loc": 300, "max_turns": 40, "max_attempts": 3 }
```

- `max_turns`: passed to the harness (`--max-turns` in Claude Code). Raise to 60 for skeleton
  cards with many files, lower to 20 for `register` seams.
- `max_attempts`: verify-and-fix attempts the executor may make inside one session.
- The loop restarts a failed card in a fresh session at most once (`loop.config.json` →
  `max_session_restarts`), then writes a BLOCKED entry.
