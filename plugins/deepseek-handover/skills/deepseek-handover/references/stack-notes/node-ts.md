# Stack note: Node + TypeScript (CLI, library, small service)

The worked example in `assets/example/notes-cli/` uses this stack.

## Toolchain

- Node 22.18+ or 24 LTS runs `.ts` files directly (type stripping). Zero build step for tests:
  `node --test tests/foo.test.ts`.
- Type stripping only erases syntax. Forbidden in contracts and cards: `enum`, `namespace`,
  parameter properties (`constructor(private x)`), `import x = require()`. Use string-literal
  unions and `as const` objects instead of enums.
- Imports use explicit `.ts` extensions: `import { x } from "../core/notes-service.ts";`.
- Type-only imports must use `import type { Note } from "../contracts/notes.ts";`. A value import
  of a type-only export fails at runtime ("does not provide an export named"). Put this rule in
  every card's Do NOT section.
- `package.json` sets `"type": "module"`.
- Type checking: add `typescript` as a dev dependency in the skeleton card and gate with
  `npx tsc --noEmit` (tsconfig: `"noEmit": true`, `"allowImportingTsExtensions": true`,
  `"verbatimModuleSyntax": true`, `"erasableSyntaxOnly": true`, `"strict": true`,
  `"module": "nodenext"`). The example skips it to stay dependency-free.

## Layout

```
src/contracts/     types, ports, error codes, fakes, contract suites   (planner-owned)
src/<module>/      one folder per module
src/cli/main.ts    composition root with @seam:imports / @seam:compose / @seam:dispatch
src/cli/bin.ts     process entry: calls main(process.argv.slice(2), process.env, io)
tests/<module>/    unit tests per module
tests/integration/ contract-test seams
tests/e2e/         CLI end-to-end tests (spawn node src/cli/bin.ts)
```

## Gates

- Card: `node --test --test-reporter=tap <file>` with `expect_contains: ["# fail 0"]`.
  Forcing the TAP reporter makes the `# pass N` / `# fail N` summary lines identical whether or
  not the output is a terminal.
- Checkpoint: the same command with every test file listed explicitly (globs are not expanded
  by `cmd`), plus an e2e smoke.

## Seams

- `compose`: construct implementations in `main.ts` above `// @seam:compose`.
- `register`: add subcommand handlers to a `handlers` object literal above `// @seam:commands`.
- `contract-test`: `tests/integration/<impl>.contract.test.ts` calling the shared suite.
- e2e: spawn the CLI with `execFileSync(process.execPath, ["src/cli/bin.ts", ...args], { env })`
  and a temp data file from `fs.mkdtempSync(path.join(os.tmpdir(), "notes-"))`.

## Pitfalls on Windows

- Never build paths with string concatenation; use `node:path` `join`.
- Line endings: compare output with `.trim()` and split on `/\r?\n/`.
- Temp files: always under `os.tmpdir()`, cleaned in `after()` hooks.
