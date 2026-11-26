# Verification gates

`handover/verify.ps1 -Card <ID>` is the only judge of a card. The executor runs it for feedback;
the run loop runs it again independently after the session and only then marks the card passed.

## Contents
1. Gate order and output
2. Scope check
3. Writing verify commands
4. Per-stack defaults
5. Checkpoints, smoke tests and the baseline gate
6. Tests the executor writes

---

## 1. Gate order and output

`verify.ps1` runs, in order, and stops at the first failure:

1. **scope**: every changed file (from `git status --porcelain -z -uall`) is in the card's
   `create` or `modify` list or in `always_allowed`, and none matches a forbidden glob
   (card `forbidden` + `protected` + contract files).
2. **contracts**: no contract file differs from `HEAD`.
3. **verify[0..n]**: each command in the card's `verify` list, with its expectations.

Output ends with exactly one line:

```
GATE PASS T014
GATE FAIL T014 scope
GATE FAIL T014 verify-2
```

Logs go to `handover/.run/logs/<ID>-verify-<n>.log`. Exit code is 0 on pass, 1 on fail.

## 2. Scope check

- Paths are compared case-insensitively with forward slashes.
- Globs: `*` matches any run of characters including `/` (so `src/contracts/*` covers nested
  files); `**` is treated the same as `*`.
- Deleted files count as changed. A card that must delete a file lists it in `modify`.
- Generated files must be gitignored (`node_modules/`, `dist/`, `target/`, `.next/`,
  `coverage/`, `storybook-static/`, `handover/.run/`). The skeleton card writes `.gitignore`
  entries for the stack before anything generates files.
- Lockfiles change when dependencies change. Only the skeleton card (or a dedicated dependency
  card) lists the lockfile in `create`/`modify`; every other card has it forbidden.

## 3. Writing verify commands

Each item: `{ "cmd": "...", "expect_exit": 0, "expect_contains": ["..."], "timeout_sec": 120 }`.

- **Non-interactive and terminating.** No watch modes, no dev servers, no prompts. Use
  `vitest run`, `node --test`, `cargo test`, `playwright test`, `dotnet test`.
- **Targeted.** Name the test file or filter. Full suites belong to checkpoints.
- **One command per item.** No `&&`, `;` or pipes. On Windows each command runs through
  `cmd /d /c`; set `"shell": "powershell"` for PowerShell syntax.
- **Prove the acceptance criteria.** Use `expect_contains` to pin the pass summary
  (`"# fail 0"`, `"Tests  4 passed"`, `"test result: ok"`) so an empty or skipped suite cannot
  pass. Use `expect_not_contains` for things like `"skipped"` where the runner reports skips.
- **Fast.** Under two minutes per card in total.
- **Windows-safe.** Forward slashes in paths work for node, pnpm, cargo and dotnet. Quote paths
  with spaces. Never rely on `rm -rf`, `export`, or bash-only syntax.

## 4. Per-stack defaults

| Stack | Per-card gates | Checkpoint additions |
|---|---|---|
| Node + TS (type stripping) | `node --test --test-reporter=tap <file>` (+ `npx tsc --noEmit` when TypeScript is a dev dependency) | Same command over all test files; CLI smoke |
| Next.js | `pnpm exec tsc --noEmit`; `pnpm exec eslint <paths> --max-warnings 0`; `pnpm exec vitest run <path>` | `pnpm build`; `pnpm exec playwright test --project=chromium tests/smoke`; `pnpm exec storybook build --quiet` (UI phases) |
| Tauri + Rust | `cargo fmt --manifest-path src-tauri/Cargo.toml -- --check`; `cargo clippy --manifest-path src-tauri/Cargo.toml --all-targets -- -D warnings`; `cargo test --manifest-path src-tauri/Cargo.toml <filter>`; frontend gates as Next.js/Vite | `pnpm tauri build --debug` (final checkpoint only; it is slow) |
| .NET | `dotnet build <proj> -warnaserror`; `dotnet test <proj> --filter "FullyQualifiedName~<Class>"` | `dotnet test` (all); `dotnet publish -c Release` smoke |
| PowerShell module | `Invoke-Pester -Path <file> -Output Detailed` (with `"shell": "powershell"`) | `Invoke-Pester` (all) |

Confirm the exact pass-summary strings for the pinned tool versions and put them in
`expect_contains`.

## 5. Checkpoints, smoke tests and the baseline gate

- A checkpoint card's verify list runs the full suite for everything built so far, plus a smoke
  test that boots the app or runs the CLI end to end.
- Checkpoints use `"scope": "phase"`: they may fix code only inside files their phase created or
  modified. Anything else goes to BLOCKED for the planner.
- `TASK-GRAPH.json` → `baseline` holds the commands the loop runs before resuming work after any
  card has passed. Point it at the latest checkpoint's fast tests. If the baseline fails, the
  loop stops: something outside the handover broke the repo.

## 6. Tests in cards

- **Preferred: the planner writes the test file.** Give the complete test file in the card
  ("Create `tests/x.test.ts` with exactly this content"). The tests are the executable spec, the
  executor cannot weaken them, and `expect_contains: ["# pass N"]` pins the exact count. The
  worked example does this for every build and seam card.
- Minimum: the card names every test (`test("add trims text")`) and states exactly what it
  arranges, calls and asserts. The executor writes the bodies; it never invents the cases.
- Test files are listed in `create` like any other file.
- The executor never deletes, skips (`.skip`, `#[ignore]`, `[Fact(Skip=...)]`) or weakens a
  test, and never edits a test it did not create in this card. EXECUTOR-RULES says so, and the
  scope check catches edits to other cards' test files.
- Flaky tests: a checkpoint that fails, then passes on rerun, is still reported in PROGRESS.md
  under Deviations. The planner fixes flakiness with a fix card.
