# Stack note: Tauri v2 desktop app (Rust backend, TypeScript frontend)

## Toolchain

- Rust stable via rustup; Tauri CLI as a pnpm dev dependency (`pnpm tauri ...`).
- Frontend: Vite + React + TypeScript (or the user's framework), tested with Vitest.
- Rust gates always pass `--manifest-path src-tauri/Cargo.toml` so commands run from the repo
  root.
- Windows prerequisites (WebView2, MSVC build tools) are checked in `project.requires`, not
  installed by cards.

## Layout and contracts

```
src-tauri/src/contracts.rs    serde structs for every command payload and result, error enum
                              (thiserror + Serialize), command name constants (planner-owned)
src-tauri/src/<module>/mod.rs backend modules; commands are plain functions + #[tauri::command]
src-tauri/src/lib.rs          builder with // @seam:imports, // @seam:state, // @seam:commands
src-tauri/capabilities/default.json   permissions (JSON: seam cards give exact final values)
src/contracts/ipc.ts          command name constants + TS types mirroring contracts.rs
contracts/fixtures/*.json     sample payloads shared by Rust and TS contract tests
src/lib/ipc.ts                typed invoke wrappers (one function per command)
```

- Contract rule: every command has a Rust signature in `contracts.rs` docs, a TS wrapper
  signature in `src/contracts/ipc.ts`, and at least one fixture JSON per payload and result.
- Keep command handlers thin: `#[tauri::command] fn save_settings(state, payload) ->
  Result<Settings, AppError>` delegates to a pure function the build card tests directly.

## Skeleton anchors

```rust
// src-tauri/src/lib.rs
// @seam:imports

pub fn run() {
    tauri::Builder::default()
        // @seam:plugins
        // @seam:state
        .invoke_handler(tauri::generate_handler![
            // @seam:commands
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
```

Method-chain anchors: seam cards insert whole lines such as `.manage(SettingsState::default())`
above `// @seam:state`.

## Gates

- Card (Rust): `cargo fmt --manifest-path src-tauri/Cargo.toml -- --check`, then
  `cargo clippy --manifest-path src-tauri/Cargo.toml --all-targets -- -D warnings`, then
  `cargo test --manifest-path src-tauri/Cargo.toml <filter>` with
  `expect_contains: ["test result: ok"]`.
- Card (frontend): `pnpm exec tsc --noEmit`, `pnpm exec vitest run <path>`.
- Final checkpoint: `pnpm tauri build --debug` (slow, so only there).

## Seams

| Join | Seam type | Proof |
|---|---|---|
| Command registered | `register` | Rust test calling the handler function with a fixture payload |
| Frontend → command | `wire-call` | Vitest with `mockIPC` from `@tauri-apps/api/mocks` asserting the command name and payload against the fixture |
| Managed state | `compose` | Rust test building the state and calling the handler |
| Capability/permission | `env-config` | Exact JSON value in `capabilities/default.json`; checkpoint build |

## Pitfalls

- First `cargo` build is slow; give skeleton and first Rust cards `timeout_sec` of 900 and run
  `cargo fetch` in `project.init`.
- Serde field naming: fix `#[serde(rename_all = "camelCase")]` in contracts so TS and Rust agree.
- Never let a card add crates; dependencies belong to the skeleton or a dependency card.
