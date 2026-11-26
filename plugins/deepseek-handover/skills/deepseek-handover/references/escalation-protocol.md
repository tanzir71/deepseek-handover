# Failure, escalation and repair

## Contents
1. Executor stop rules
2. BLOCKED.md entry format
3. What the run loop does on failure
4. Planner repair moves
5. Contract changes
6. Recovering preserved work

---

## 1. Executor stop rules

The executor stops working on a card, writes a BLOCKED entry and ends the session when any of
these happens (EXECUTOR-RULES.md carries the same list):

1. The same gate fails with the same error twice in a row.
2. It has made `max_attempts` fix attempts (default 3) and the gate still fails.
3. A fix needs a file that is not in the card's create/modify list.
4. A contract looks wrong, incomplete or contradicts the card.
5. A fix needs a new dependency, a config change or an environment change.
6. The card is ambiguous: two readings are possible and the card does not settle it.
7. It catches itself repeating an intention ("Let me write...", "Now I will...") without making
   the tool call.

Before ending, the executor reverts its own unfinished edits only if the card says so; by default
it leaves them for the loop, which stashes them (nothing is discarded).

## 2. BLOCKED.md entry format

Appended to `handover/BLOCKED.md`:

```markdown
## T014: Implement settings store persistence
- Status: open
- Raised by: executor | loop
- Attempts: 3
- Failing gate: verify-2 (`pnpm exec vitest run src/features/settings`)
- Error (last 30 lines): see handover/.run/logs/T014-verify-2.log
- Suspected cause: SettingsStore.load contract returns Settings but card step 3 says Settings | null
- Proposed fix: change the contract to Settings | null, or tell me to return defaults
- Files I wanted to touch: src/contracts/settings.ts
- Preserved work: stash@{0} "handover T014 attempt 1"
```

The heading must be `## <ID>: <title>` so `status.py` and the loop can find it.

## 3. What the run loop does on failure

After each executor session the loop runs `verify.ps1` itself.

| Outcome | Loop action |
|---|---|
| Gate passes, no new BLOCKED entry for the card | Commit `<ID>: <title>`, mark `passed` in STATE.json |
| Executor wrote a BLOCKED entry for the card | Stash the work (`git stash push -u -m "handover <ID> attempt <n>"`), keep the ledgers, mark `blocked`, commit the ledgers |
| Gate fails, first time | Stash the work, restart the card in a fresh session with a short note naming the failed gate and its log (at most `max_session_restarts`, default 1) |
| Gate fails again | Stash, write a BLOCKED entry itself (`Raised by: loop`), mark `blocked` |
| Session timed out | Same as a gate failure; the log notes the timeout |

The loop then continues with the next ready card (cards that depend on a blocked card are not
ready). It stops when nothing is ready, when a checkpoint is blocked, or after
`stop_after_blocked` blocked cards in a row (default 2), which usually means a plan-level
problem.

## 4. Planner repair moves

Read the entry, its logs, the stash (`git stash show -p stash@{n}`) and PROGRESS.md deviations.
Then pick a move. Never edit a card that has passed; fix forward.

| Cause | Move |
|---|---|
| Card is vague or wrong (missing step, wrong path, wrong test name) | Edit the blocked card in place, `status.py --reset <ID>` |
| Card is too big | Split into `<ID>a`, `<ID>b`; repoint dependents; the original id's file becomes the first part |
| Missing context (executor didn't know a fact) | Inline the fact in the card; add it to PROGRESS.md "Codebase Patterns" if it affects later cards |
| Contract defect | Section 5 |
| Earlier passed card is wrong | New fix card `F###` that depends on the faulty card, modifies only its files, ships a regression test; the blocked card depends on the fix |
| Environment (tool missing, version, path) | Fix `project.requires` / `project.init`, or tell the user what to install |
| Executor slip (ignored a rule) | Reset and rerun once; if it repeats, make the card more mechanical (exact code) and lower its scope |
| Flaky test | Fix card that makes the test deterministic (inject clock, temp dirs, fixed seeds) |

After repairs: `sync_cards.py`, `validate_handover.py`, reset the cards, and append
`Resolved by planner: <what changed>` and change the entry's status line to `- Status: resolved`.
`status.py` lists an entry as open until then. Commit the repair (`git add handover src/contracts`,
`git commit -m "handover: repair <ids>"`): the run loop refuses to start on a dirty working tree.

## 5. Contract changes

Contracts are frozen for the executor, not for you. To change one:

1. Edit the contract file yourself (the planner), keeping the change minimal.
2. List every card that read or implemented the changed symbols (`grep` the cards and the graph
   `read_only` lists).
3. For each affected card that already passed, add a fix card `F###` that updates its code and
   tests to the new contract.
4. Add a checkpoint (or reuse the next one) whose verify list re-runs every affected card's
   tests.
5. Run `sync_cards.py` (it updates the contract hashes and `01-CONTRACTS.md`), then validate.
6. Commit the contract change and the plan update together: `handover: contract change <what>`.

## 6. Recovering preserved work

Failed attempts are stashed, never deleted:

```powershell
git stash list                       # find "handover T014 attempt 1"
git stash show -p stash@{0}          # inspect the attempt
git stash apply stash@{0}            # bring it back if it is worth keeping
```

If you apply an attempt as the starting point, say so in the repaired card's `## Current state`
section so the next session knows what already exists. Leave stashes in place; the user decides
when to drop them.
