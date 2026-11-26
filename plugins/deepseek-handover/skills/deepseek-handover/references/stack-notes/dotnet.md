# Stack note: .NET Windows tool (console, WPF/WinUI, or service)

## Toolchain

- One solution file; pin the SDK in `global.json`.
- Tests: xUnit (`dotnet test <proj> --filter "FullyQualifiedName~<Class>"`).
- Gates treat warnings as errors: `dotnet build <proj> -warnaserror`.
- Enable nullable reference types and `TreatWarningsAsErrors` in `Directory.Build.props`
  (skeleton card writes it verbatim).

## Layout and contracts

```
src/App.Contracts/      interfaces (ports), records (DTOs), error codes, constants  (planner-owned)
src/App.Contracts/Fakes/   in-memory fakes
tests/App.Contracts.Tests/ shared contract test base classes (abstract xUnit classes)
src/App.<Module>/       one project per module, referencing only App.Contracts
src/App.Host/Program.cs composition root with // @seam:services and // @seam:commands
tests/App.<Module>.Tests/
```

- Contract tests: an abstract test class per port (`NoteStoreContract`) with a
  `protected abstract INoteStore CreateStore();`. Contract-test seams add a one-line subclass for
  the real implementation.
- Modules never reference each other's projects. Only `App.Host` references modules; seam cards
  add the `<ProjectReference>` (exact XML line) and the DI registration.

## Seams

| Join | Seam type | Proof |
|---|---|---|
| DI registration | `compose` | Test building the service provider and resolving the interface |
| Command/verb registration | `register` | Test invoking the root command with the verb |
| Project reference | `env-config` | Exact `<ProjectReference Include="..." />` line above `<!-- @seam:refs -->` |

## PowerShell modules

For PowerShell tooling, contracts are function signatures with comment-based help in a
`Contracts.psd1`/`.ps1`; tests use Pester 5 (`Invoke-Pester -Path <file> -Output Detailed`,
`"shell": "powershell"`, `expect_contains: ["Failed: 0"]`).
