# Research behind the design

Checked November 2026. Paraphrased findings with sources; numbers that come from a vendor or from
community reports are labelled as such.

## 1. The executor: DeepSeek V4.1 Flash

- DeepSeek-V4.1-Flash shipped on 10 Sep 2026 and is served as `deepseek-flash`. On 17 Oct 2026 the
  model behind that name became V4.1-Flash-1017, with the same API and price and shorter outputs.
  ([launch](https://api-docs.deepseek.com/news/news260910/),
  [1017 update](https://api-docs.deepseek.com/news/news261017/))
- 1M context, 384K max output, thinking mode on by default with `low`/`high`/`max` effort.
  Thinking mode ignores temperature and penalties.
  ([models and pricing](https://api-docs.deepseek.com/quick_start/pricing/),
  [thinking mode](https://api-docs.deepseek.com/guides/thinking_mode/))
- Automatic prefix caching makes cache hits roughly 50× cheaper than misses, so the loop keeps
  rules and contracts as a byte-stable prefix and puts the card last.
- DeepSeek's own scores (max effort, harnesses it chose): strong bounded repo repair (DeepSWE v1.1
  77.0) and weaker from-scratch construction (NL2Repo-Bench 68.2, ProgramBench 29.1), both below
  the frontier models it compares against. Independent indices rate it well below frontier models.
- Community and issue-tracker evidence, unconfirmed by DeepSeek:
  - Reasoning loops in long tool sessions: the model announces an action again and again without
    calling a tool. Keeping the looping turn in history made it worse; dropping it fixed the
    request. ([deepseek-recipe #24](https://github.com/deepseek-ai/deepseek-recipe/issues/24),
    [harness discussion #11943](https://github.com/deepseek-ai/deepseek-harness/discussions/11943))
  - Tool-argument errors reportedly climb once the context passes roughly 125K tokens.
- The previous generation (V4-Flash vs V4-Pro) showed weaker step gating and file-boundary
  compliance in Flash. ([AgentLens, arXiv 2607.06624](https://arxiv.org/pdf/2607.06624))
- Claude Code works against DeepSeek's Anthropic-compatible endpoint. Model names starting with
  `claude-opus` route to `deepseek-v4-pro` and bill at Pro rates, so every slot is pinned to
  `deepseek-flash`.
  ([Claude Code guide](https://api-docs.deepseek.com/quick_start/agent_integrations/claude_code/))

**Design consequences:**
- one card per fresh session;
- session caps (turns, wall clock) instead of compaction;
- never resume a failed session;
- closed file lists enforced by a scope gate;
- explicit stop rules, including the reasoning-loop symptom.

## 2. Why whole-app builds fail

- NL2Repo-Bench gives agents a requirements document and an empty workspace. Even the strongest
  agent in the original paper averaged about 40% of tests passing, with very few full passes.
  The failures it reports:
  - premature termination;
  - loss of global architectural consistency;
  - fragile cross-file dependencies.

  The failure taxonomy is dominated by import errors and signature mismatches, not logic errors.
  ([ICML 2026](https://proceedings.mlr.press/v306/ding26j.html))
- METR's time-horizon data: success at the 80% level holds only for tasks roughly an order of
  magnitude shorter than at the 50% level, so cards are sized for a high success rate (well under
  an hour of human effort each).
- Anthropic's long-running harness guidance names premature "done" as a top failure and uses a
  pass/fail feature list, an init script and a session-start smoke test.
  ([Anthropic engineering](https://anthropic.com/engineering/effective-harnesses-for-long-running-agents))
- Roo Code isolates subtasks in fresh contexts to prevent context poisoning.
  ([Boomerang tasks](https://docs.roocode.com/features/boomerang-tasks))

**Design consequences:**
- contracts first, as real source;
- seams as first-class verified tasks;
- an external gate, where only the loop marks a card passed;
- fresh context per card.

## 3. What existing spec-driven systems contribute

| System | Borrowed | Gap this skill fills |
|---|---|---|
| Amazon Kiro (`requirements.md`, `design.md`, `tasks.md`) | EARS acceptance criteria | Contracts referenced, not inlined; seams implicit |
| GitHub Spec Kit (`spec.md`, `plan.md`, `contracts/`, `tasks.md`) | Exact-path task lines, `[P]` parallel rule, contracts folder, phase checkpoints | One-line tasks too thin for a mid-tier model; integration only a checkpoint |
| BMAD Method (sharded story files) | Context copied into each card instead of referenced | Cross-story wiring left to the dev agent |
| Taskmaster AI (`tasks.json`) | Machine-readable dependency DAG, next-task selection | No file scopes, no contracts, no seam type |
| Anthropic harness, Ralph loop (`prd.json`, `progress.txt`) | Failing-by-default ledger, append-only learnings, fresh instance per iteration | Integration not planned |
| Roo Orchestrator / Boomerang | Subtask message must carry everything | Decomposition improvised live; nothing persisted |

Sources: [Kiro specs](https://kiro.dev/docs/specs/feature-specs/),
[Spec Kit tasks template](https://raw.githubusercontent.com/github/spec-kit/main/templates/commands/tasks.md),
[Taskmaster task structure](https://docs.task-master.dev/capabilities/task-structure),
[Ralph](https://github.com/snarktank/ralph).

None of these plan the joins as typed, separately verified tasks. That is what seam cards add.

## 4. Skill authoring

Anthropic's guidance:
- keep SKILL.md short (under 500 lines);
- write a third-person description that says what the skill does and when to use it;
- use progressive disclosure through one-level-deep `references/`;
- have Claude run scripts rather than read them.

([best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices),
[Claude Code skills](https://code.claude.com/docs/en/skills.md))

claude.ai uploads accept only `name`, `description`, `license`, `compatibility`, `metadata` and
`allowed-tools` in the frontmatter, so this skill uses only `name` and `description`.
