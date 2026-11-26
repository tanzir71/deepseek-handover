# {{APP_NAME}}: overview

> Planner-owned. The executor reads this for context only; it never edits it.

## Product

One paragraph: what the app does, for whom, on which platforms.

## Requirements (EARS)

| Id | Requirement |
|---|---|
| R1 | THE SYSTEM SHALL ... |
| R2 | WHEN ... THE SYSTEM SHALL ... |
| R3 | IF ... THEN THE SYSTEM SHALL ... |

## Non-goals

- ...

## Assumptions

- ...

## Stack (pinned)

| Tool | Version | Used for |
|---|---|---|
| ... | ... | ... |

Commands used in cards (copy these exactly):

| Purpose | Command |
|---|---|
| Install | ... |
| Unit tests (one file) | ... |
| Typecheck | ... |
| Lint | ... |
| Build | ... |
| Smoke | ... |

## Module map

| Module | Paths | Responsibility | Provides | Consumes |
|---|---|---|---|---|
| contracts | `src/contracts/**` | Shared types, ports, constants, fakes (planner-owned) | - | - |
| ... | ... | ... | ... | ... |

## Data flow

Describe the main flows in numbered steps, naming the module and function at each step.

## Seam matrix

| Seam | Producer → Consumer | Symbols | Type | Card |
|---|---|---|---|---|
| S001 | ... → ... | ... | ... | S001 |

## Phases

| Phase | Cards | Checkpoint | Delivers |
|---|---|---|---|
| 1 Foundation | T001 | C1 | Installable skeleton, all stubs, all anchors, green smoke test |

## Glossary

| Term | Meaning |
|---|---|
| ... | ... |
