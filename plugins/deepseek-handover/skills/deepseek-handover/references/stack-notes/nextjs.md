# Stack note: Next.js web app (TypeScript, App Router)

Pin versions at plan time (`npm view next version`, `npm view vitest version`, ...). The commands
below are stable across recent majors; confirm flags for the pinned versions.

## Toolchain

- pnpm as the only package manager. Every command in cards: `pnpm exec <tool>` or `pnpm <script>`.
- Unit and component tests: Vitest + Testing Library + jsdom (`pnpm exec vitest run <path>`).
- End-to-end smoke: Playwright, Chromium only (`pnpm exec playwright test --project=chromium
  tests/smoke`). The skeleton card installs browsers once: `pnpm exec playwright install chromium`.
- Lint: ESLint flat config (`pnpm exec eslint <paths> --max-warnings 0`).
- Types: `pnpm exec tsc --noEmit` with `strict: true`.
- Component library: shared UI components in `src/components/ui/`, each with a
  `*.stories.tsx` Storybook story. UI phases end with `pnpm exec storybook build --quiet`.

## Bootstrap

Do not run `create-next-app` interactively. The skeleton card either:
- runs it with the pinned version and every flag spelled out (`--ts --app --src-dir --eslint
  --use-pnpm --import-alias "@/*"` plus the Tailwind choice, and `--yes` if the pinned version
  supports it; confirm with `--help`), or
- writes `package.json`, `tsconfig.json`, `next.config.ts`, `eslint.config.mjs`,
  `vitest.config.ts`, `playwright.config.ts` and `src/app/layout.tsx` verbatim, then runs
  `pnpm install`.

The second option is more predictable for the executor; prefer it.

## Layout and contracts

```
src/contracts/        domain types, zod schemas for every API payload, route and key constants,
                      design tokens, fakes (in-memory repositories), contract suites
src/server/<module>/  server-side logic (pure functions + repositories behind ports)
src/app/api/<x>/route.ts   thin route handlers (wired by seam cards)
src/app/<page>/page.tsx    pages
src/components/ui/    component library (+ stories)
src/features/<x>/     client feature components and hooks
src/app/providers.tsx providers with {/* @seam:providers */}
src/app/nav.ts        nav registry with // @seam:nav
```

- API payloads: one zod schema per request and response in contracts; route handlers and the
  client both import the schema. Contract tests parse shared fixtures with the schema.
- Server actions: declare their signatures in contracts and implement them in
  `src/server/<module>/actions.ts`.

## Seams

| Join | Seam type | Proof |
|---|---|---|
| Route handler → server module | `wire-call` | Vitest calling the exported `GET`/`POST` with a `Request` object |
| Client feature → API | `wire-call` | Component test with fetch mocked at the network layer (MSW or a stubbed `fetch`) |
| Provider in layout | `provider` | Render test of `layout`/`providers` with a consumer component |
| Nav item | `register` | Test that the nav registry contains the contract route constant |
| Env var | `env-config` | Test of the config loader + `.env.example` entry |

## Pitfalls

- Server vs client components: every client file starts with `"use client";` and the card says
  so. Never import server modules into client components.
- `fetch` caching defaults differ across Next majors; state the caching option per route in the
  contract doc comment.
- Playwright needs a running server: set `webServer.command` in `playwright.config.ts` to
  `pnpm start`, and put `pnpm build` as the verify item before the Playwright item in the
  checkpoint, so the smoke test runs against a fresh production build.
