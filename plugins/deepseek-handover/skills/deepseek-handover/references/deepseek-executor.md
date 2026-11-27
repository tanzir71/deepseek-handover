# DeepSeek executor: facts, setup and prompting rules

Facts below were checked in November 2026. Model names, prices and harness settings change;
re-check the linked pages before relying on a number.

## Contents
1. What the model is
2. What to trust it with
3. Harness setup
4. Effort per card type
5. Session hygiene
6. Prompt layout and caching
7. Known failure modes and mitigations
8. Phrasing rules for cards

---

## 1. What the model is

- **DeepSeek-V4.1-Flash**, released 10 Sep 2026; the model behind API name `deepseek-flash` was
  upgraded to V4.1-Flash-1017 on 17 Oct 2026 (same API, same price, shorter outputs).
  Sources: <https://api-docs.deepseek.com/news/news260910/>,
  <https://api-docs.deepseek.com/news/news261017/>.
- API: OpenAI format at `https://api.deepseek.com`, Anthropic format at
  `https://api.deepseek.com/anthropic`, plus a Responses API.
- Context 1M tokens, max output 384K. Thinking mode is on by default with effort `low`, `high`
  (default) or `max`; other effort names map down (`medium`/`xhigh` → `high`).
- Thinking mode ignores `temperature` and the penalties. Do not tune sampling; steer with
  effort and prompt structure.
- Price (peak, per 1M tokens): input $0.30 on cache miss, $0.006 on cache hit, output $1.20;
  roughly half off-peak. Prefix caching is automatic. Check
  <https://api-docs.deepseek.com/quick_start/pricing/>.
- There is no V4.1 Pro yet; `deepseek-v4-pro` is billed at Pro rates.

## 2. What to trust it with

| Trust it with | Do not trust it with |
|---|---|
| One well-specified card touching a few files, contracts inlined, a runnable verify command | Choosing architecture, names or module boundaries |
| Mechanical wiring at given anchors with given code | Inferring how modules connect |
| Fixing its own test failures within a small retry budget | Long sessions (beyond ~100K tokens of tool history) |
| Following numbered steps with exact paths | Judging its own completion without an external gate |

DeepSeek's own numbers show strong bounded repair (DeepSWE v1.1: 77.0) but weaker from-scratch
construction (NL2Repo-Bench 68.2, ProgramBench 29.1, both below frontier models). The NL2Repo
paper finds whole-repo failures dominated by import errors and signature mismatches, which is
what contracts plus seam cards target.

## 3. Harness setup

Model access belongs to the executor agent. The user sets it up once, outside the handover: an
IDE agent with a DeepSeek provider, or a CLI configured with DeepSeek's integration guide. The
handover never asks for, stores or passes an API key, endpoint or model name, and no preset in
`loop.config.json` sets one. Do not ask the user for a key.

### IDE agent (default: `ide` preset)

The user runs `run-loop.ps1` in the IDE's terminal. The preset has `"mode": "manual"`. For each
card the loop writes `handover/.run/PROMPT-<ID>.md`, prints the preset's `message` with its
placeholders filled (and copies it to the clipboard), then waits for Enter. The user sends the
message in a new agent chat, lets the agent finish, presses Enter, and the loop runs its own gate.

- One new chat per card and per retry (section 5). A reused chat carries the history of the
  previous card or failed attempt.
- The loop prints the card's effort and turn budget. The user applies them if the IDE has those
  settings. The loop cannot enforce `max_turns` or `session_timeout_min` in this mode; the gate
  and the stop rules in EXECUTOR-RULES still apply.
- The IDE agent's own permission settings apply instead of the CLI allow-lists. The scope gate
  still rejects any change outside the card's files.
- The loop refuses to start this preset without an interactive terminal (it has to wait for
  Enter), except with `-DryRun`.

### Claude Code CLI (`claude-code` preset, verified against DeepSeek's docs)

The loop runs `claude -p` headless and adds no environment variables, so Claude Code uses the
model access it is already configured with. For DeepSeek that is DeepSeek's guide
(<https://api-docs.deepseek.com/quick_start/agent_integrations/claude_code/>), done once in the
user's own Claude Code settings. Check it before the first run: a Claude Code that is not set up
for DeepSeek runs the cards on its normal Claude model.

- Keep every model slot on `deepseek-flash`. Names starting with `claude-opus` route to
  `deepseek-v4-pro` and bill at Pro rates.
- DeepSeek's page sets `CLAUDE_CODE_EFFORT_LEVEL=max` globally. The loop instead passes
  `--effort` per card (section 4).
- DeepSeek's page sets `CLAUDE_CODE_AUTO_COMPACT_WINDOW=786432`. The loop never relies on
  compaction: sessions are capped by `--max-turns` and a wall-clock timeout instead.

Headless flags the loop uses (Claude Code CLI reference):
`-p`, `--append-system-prompt-file` (rules + contracts prefix), `--permission-mode acceptEdits`,
`--allowedTools` (file tools plus the gate commands), `--disallowedTools` (git commit/push/
reset/checkout/stash/clean, web tools), `--max-turns`, `--effort`, `--no-session-persistence`.
The card arrives on stdin.

### Codex CLI (`codex` preset; flags not verified by DeepSeek)

Codex uses the model access it is already configured with. DeepSeek publishes a Codex setup
(Responses API, provider id `deepseek`, model `deepseek-flash`):
<https://api-docs.deepseek.com/quick_start/agent_integrations/codex/>. The `codex` preset runs
`codex exec` with the card file referenced in the prompt. Check `codex exec --help` for your
version and adjust the preset's args.

### OpenCode and others

DeepSeek lists OpenCode as an official V4.1 partner. For a chat-only agent, copy the `ide`
preset. For a CLI, add a preset with the non-interactive command of your version and
`prompt_mode: "file-ref"`, so the prompt only tells the agent to read
`handover/.run/PROMPT-<ID>.md`. Either way, put no credentials in the preset.

## 4. Effort per card type

| Card | Effort |
|---|---|
| `register`, `env-config` seams | `low` |
| Skeleton, build, `wire-call`, `compose`, `provider`, `contract-test`, checkpoint | `high` |
| Algorithmic build card (parsing, scheduling, diffing), `adapt` with logic | `max` |

Higher effort costs more reasoning tokens and, in community reports, stalls more in long
contexts. Start with these defaults and move individual cards up only after a failure.

## 5. Session hygiene

- **One card per fresh session.** Never continue a session across cards.
- **Never resume a failed or looping session.** Restart from the card with a short note about
  the previous failure. Issue reports show that keeping a looping turn in history makes the next
  turn loop harder; removing it lets the request complete.
- **Cap sessions** with `max_turns` and `session_timeout_min` (CLI presets). In an IDE chat,
  stop the agent yourself if it loops or runs long, then press Enter. Restart instead of
  compacting.
- Custom harnesses only: in thinking mode with tools, pass back each assistant message's
  `reasoning_content`, or the API returns 400. Set `max_tokens` generously.

## 6. Prompt layout and caching

- `handover/.run/PREFIX.md` = `EXECUTOR-RULES.md` + `01-CONTRACTS.md`, byte-identical for every
  card in a run. With `claude-code` it goes into the system prompt
  (`--append-system-prompt-file`), so it is a stable cached prefix at $0.006 per 1M tokens. With
  `ide` and `codex` the agent reads it as its first file; keep it byte-identical anyway so the
  agent's own prefix caching can apply.
- The card goes last (stdin, or the prompt file). Never put timestamps, run ids or attempt
  counters in the prefix.
- When you change contracts mid-run, the prefix changes once and is cached again.

## 7. Known failure modes and mitigations

| Failure | Evidence | Mitigation in this skill |
|---|---|---|
| Reasoning loops: announces "Let me write..." repeatedly without a tool call | deepseek-recipe issue #24 (5/100 loops in long tool sessions); harness discussion #11943 | Fresh session per card, small prompts, max turns, wall-clock timeout, stop rule 7 in EXECUTOR-RULES |
| Tool-argument errors climb past ~125K context | Community reports (unverified) | Session ceiling well below that; prompt ≤ ~15K tokens |
| Weaker file-boundary and step-gating compliance than V4-Pro | AgentLens (arXiv 2607.06624), previous generation | Closed file lists, scope gate, numbered steps, "STOP and write BLOCKED" rules |
| Premature "done" | Anthropic long-running harness guidance | Only the loop marks cards passed, after its own verify |
| Inventing names and imports | NL2Repo failure taxonomy | Contracts first; exact import lines in seam cards |

## 8. Phrasing rules for cards

- Imperative, numbered steps. One action per step.
- Exact paths, exact names, exact commands, exact strings.
- Code skeletons and exact code beat prose. For seams, always exact code.
- "Edit ONLY these files: ..."; "Run exactly: ..."; "If X, STOP and write BLOCKED.md".
- No hedges or choices: no "you may", "optionally", "consider", "if you think".
- English only for code comments, commit messages and reports.
- Same report template in every card.
