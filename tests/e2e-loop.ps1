# e2e-loop.ps1 - end-to-end test of the executor-side PowerShell scripts.
#
# Builds throwaway git repos from the worked example (assets/example/notes-cli), installs the
# handover templates into them, and drives run-loop.ps1 with replay-executor.ps1 standing in for
# DeepSeek. No API key or network needed. Requires git and Node.js 22.18+ on PATH.
#
# Usage (from the repo root):
#   powershell -NoProfile -ExecutionPolicy Bypass -File tests\e2e-loop.ps1
#   pwsh -NoProfile -File tests/e2e-loop.ps1            (PowerShell 7, any OS)
# Add -Keep to leave the temp repos on disk for inspection.
param([switch]$Keep)
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$skill = Join-Path $root 'plugins/deepseek-handover/skills/deepseek-handover'
$example = Join-Path $skill 'assets/example/notes-cli'
$templates = Join-Path $skill 'assets/templates/handover'
$solutions = Join-Path $PSScriptRoot 'fixtures/notes-cli-solution'
$replay = Join-Path $PSScriptRoot 'replay-executor.ps1'
$psExe = 'powershell'
if ($PSVersionTable.PSEdition -ne 'Desktop') { $psExe = 'pwsh' }

$script:failures = 0
$script:temps = @()
function Assert-True([bool]$Condition, [string]$Message) {
    if ($Condition) { Write-Host "  PASS  $Message" -ForegroundColor Green }
    else { Write-Host "  FAIL  $Message" -ForegroundColor Red; $script:failures++ }
}

function Invoke-Native([string]$Exe, [string[]]$ArgList) {
    $ErrorActionPreference = 'Continue'
    $out = & $Exe @ArgList 2>&1 | ForEach-Object { "$_" }
    return [pscustomobject]@{ Code = $LASTEXITCODE; Out = (@($out) -join "`n") }
}

function New-TestRepo([string]$Name) {
    $dir = Join-Path ([System.IO.Path]::GetTempPath()) ("dh-e2e-$Name-" + [guid]::NewGuid().ToString('N').Substring(0, 6))
    $script:temps += $dir
    Copy-Item -LiteralPath $example -Destination $dir -Recurse
    # Install executor-side templates without overwriting planner files (what scaffold.py does).
    Get-ChildItem -LiteralPath $templates -Recurse -File | ForEach-Object {
        $rel = $_.FullName.Substring($templates.Length).TrimStart('\', '/')
        $dest = Join-Path (Join-Path $dir 'handover') $rel
        if (-not (Test-Path -LiteralPath $dest)) {
            $d = Split-Path -Parent $dest
            if (-not (Test-Path -LiteralPath $d)) { New-Item -ItemType Directory -Path $d -Force | Out-Null }
            Copy-Item -LiteralPath $_.FullName -Destination $dest
        }
    }
    $shipped = [System.IO.File]::ReadAllText((Join-Path $templates 'loop.config.json')) | ConvertFrom-Json
    $cfg = [ordered]@{
        harness = 'replay'; session_timeout_min = 5; max_session_restarts = 1; stop_after_blocked = 3
        harnesses = [ordered]@{
            replay = [ordered]@{
                exe = $psExe; prompt_mode = 'file-ref'
                args = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $replay, '-Card', '{CARD_ID}', '-SolutionDir', $solutions)
                env = [ordered]@{}
            }
            ide = $shipped.harnesses.ide
        }
    }
    $run = Join-Path $dir 'handover/.run'
    New-Item -ItemType Directory -Path $run -Force | Out-Null
    [System.IO.File]::WriteAllText((Join-Path $run 'replay.config.json'), ($cfg | ConvertTo-Json -Depth 6), (New-Object System.Text.UTF8Encoding($false)))
    Push-Location $dir
    try {
        $null = Invoke-Native 'git' @('init', '-q')
        $null = Invoke-Native 'git' @('config', 'user.email', 'e2e@example.invalid')
        $null = Invoke-Native 'git' @('config', 'user.name', 'e2e')
        $null = Invoke-Native 'git' @('config', 'core.autocrlf', 'false')
        $null = Invoke-Native 'git' @('add', '-A')
        $null = Invoke-Native 'git' @('commit', '-q', '-m', 'handover: plan')
    } finally { Pop-Location }
    return $dir
}

function Invoke-Loop([string]$Dir, [string[]]$Extra) {
    $args2 = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $Dir 'handover/run-loop.ps1'),
               '-ConfigPath', (Join-Path $Dir 'handover/.run/replay.config.json')) + $Extra
    Push-Location $Dir
    try { return Invoke-Native $psExe $args2 } finally { Pop-Location }
}

function Get-StateMap([string]$Dir) {
    $p = Join-Path $Dir 'handover/STATE.json'
    $m = @{}
    if (-not (Test-Path -LiteralPath $p)) { return $m }
    $obj = [System.IO.File]::ReadAllText($p) | ConvertFrom-Json
    foreach ($pr in $obj.cards.PSObject.Properties) { $m[$pr.Name] = $pr.Value.status }
    return $m
}

try {
    Write-Host "`n== Scenario 1: dry run renders the first prompt and changes nothing"
    $d1 = New-TestRepo 'dry'
    $r = Invoke-Loop $d1 @('-DryRun')
    Assert-True ($r.Code -eq 0) "dry run exits 0 (exit $($r.Code))"
    Assert-True ($r.Out -match 'next card: T001') 'dry run picks T001 first'
    Assert-True (Test-Path (Join-Path $d1 'handover/.run/PROMPT-T001.md')) 'prompt file rendered'
    $prefix = [System.IO.File]::ReadAllText((Join-Path $d1 'handover/.run/PREFIX.md'))
    Assert-True ($prefix.Contains('# Executor rules') -and $prefix.Contains('## src/contracts/notes.ts')) 'prefix = executor rules + contracts'
    $st = Invoke-Native 'git' @('-C', $d1, 'status', '--porcelain')
    Assert-True ([string]::IsNullOrWhiteSpace($st.Out)) 'working tree still clean'
    if ($r.Code -ne 0) { Write-Host $r.Out }

    Write-Host "`n== Scenario 1b: the default ide harness needs no API key"
    $shippedText = [System.IO.File]::ReadAllText((Join-Path $templates 'loop.config.json'))
    Assert-True ((($shippedText | ConvertFrom-Json).harness) -eq 'ide') 'shipped loop.config.json defaults to the ide harness'
    Assert-True ($shippedText -notmatch '\$\{env:|API_KEY|AUTH_TOKEN|BASE_URL') 'shipped loop.config.json sets no key, token or endpoint'
    $r = Invoke-Loop $d1 @('-DryRun', '-Harness', 'ide')
    Assert-True ($r.Code -eq 0) "ide dry run exits 0 (exit $($r.Code))"
    Assert-True ($r.Out -match 'message to send: Read handover/\.run/PREFIX\.md.*handover/\.run/PROMPT-T001\.md') 'ide dry run prints the message for a new agent chat'
    $loopArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $d1 'handover/run-loop.ps1'),
                  '-ConfigPath', (Join-Path $d1 'handover/.run/replay.config.json'), '-Harness', 'ide')
    Push-Location $d1
    try {
        $ErrorActionPreference = 'Continue'
        $out = (@('' | & $psExe @loopArgs 2>&1 | ForEach-Object { "$_" }) -join "`n")
        $code = $LASTEXITCODE
        $ErrorActionPreference = 'Stop'
    } finally { Pop-Location }
    Assert-True ($code -ne 0 -and $out -match 'interactive terminal') 'ide harness refuses to run without an interactive terminal'
    Assert-True (-not (Test-Path (Join-Path $d1 'handover/STATE.json'))) 'no card state written by the refused run'
    if ($r.Code -ne 0) { Write-Host $r.Out }

    Write-Host "`n== Scenario 2: full run, every card passes and is committed"
    $d2 = New-TestRepo 'full'
    $r = Invoke-Loop $d2 @()
    $state = Get-StateMap $d2
    $passed = @($state.Keys | Where-Object { $state[$_] -eq 'passed' })
    Assert-True ($r.Code -eq 0) "loop exits 0 (exit $($r.Code))"
    Assert-True ($passed.Count -eq 10) "all 10 cards passed (got $($passed.Count): $($passed -join ','))"
    $log = Invoke-Native 'git' @('-C', $d2, 'log', '--oneline')
    foreach ($id in @('T001', 'C1', 'T002', 'T003', 'T004', 'T005', 'C2', 'S001', 'S002', 'C3')) {
        Assert-True ($log.Out -match "\b${id}: ") "commit for $id"
    }
    $st = Invoke-Native 'git' @('-C', $d2, 'status', '--porcelain')
    Assert-True ([string]::IsNullOrWhiteSpace($st.Out)) 'working tree clean after run'
    Push-Location $d2
    try { $cli = Invoke-Native 'node' @('src/cli/bin.ts', 'help') } finally { Pop-Location }
    Assert-True ($cli.Out -match 'notes search <query>') 'built CLI runs'
    $progress = [System.IO.File]::ReadAllText((Join-Path $d2 'handover/PROGRESS.md'))
    Assert-True ($progress -match '\[loop\] C3 PASSED') 'loop log written to PROGRESS.md'
    if ($r.Code -ne 0 -or $passed.Count -ne 10) { Write-Host $r.Out }

    Write-Host "`n== Scenario 3: rerun is a no-op and the baseline gate runs"
    $r = Invoke-Loop $d2 @()
    Assert-True ($r.Code -eq 0) "rerun exits 0 (exit $($r.Code))"
    Assert-True ($r.Out -match 'Baseline gate') 'baseline gate ran'
    Assert-True ($r.Out -match 'No ready card left') 'nothing left to do'

    Write-Host "`n== Scenario 4: a scope violation is retried once, then blocked and preserved"
    $d4 = New-TestRepo 'scope'
    $env:REPLAY_BREAK = 'T004'
    try { $r = Invoke-Loop $d4 @() } finally { Remove-Item Env:REPLAY_BREAK }
    $state = Get-StateMap $d4
    Assert-True ($state['T004'] -eq 'blocked') "T004 blocked (got '$($state['T004'])')"
    Assert-True ($state['T002'] -eq 'passed' -and $state['T003'] -eq 'passed' -and $state['T005'] -eq 'passed') 'independent cards still passed'
    Assert-True (-not $state.ContainsKey('C2') -or $state['C2'] -ne 'passed') 'C2 waits on the blocked card'
    $blocked = [System.IO.File]::ReadAllText((Join-Path $d4 'handover/BLOCKED.md'))
    Assert-True ($blocked -match '(?m)^## T004: ' -and $blocked -match 'Raised by: loop') 'loop wrote a BLOCKED entry'
    $stash = Invoke-Native 'git' @('-C', $d4, 'stash', 'list')
    Assert-True (($stash.Out -split "`n" | Where-Object { $_ -match 'handover T004 session' }).Count -eq 2) 'both failed sessions preserved as stashes'
    Assert-True ($r.Out -match 'GATE FAIL T004 scope') 'gate reported the scope failure'
    $st = Invoke-Native 'git' @('-C', $d4, 'status', '--porcelain')
    Assert-True ([string]::IsNullOrWhiteSpace($st.Out)) 'working tree clean after blocking'

    Write-Host "`n== Scenario 5: an executor BLOCKED entry stops the card immediately"
    $d5 = New-TestRepo 'block'
    $env:REPLAY_BLOCK = 'T001'
    try { $r = Invoke-Loop $d5 @() } finally { Remove-Item Env:REPLAY_BLOCK }
    $state = Get-StateMap $d5
    Assert-True ($state['T001'] -eq 'blocked') "T001 blocked by executor (got '$($state['T001'])')"
    $progress = [System.IO.File]::ReadAllText((Join-Path $d5 'handover/PROGRESS.md'))
    Assert-True ($progress -match 'T001 BLOCKED by executor \(session 1\)') 'no restart after an executor block'
    Assert-True ($r.Out -match 'No ready card left') 'loop stops when nothing else is ready'

    Write-Host "`n== Scenario 6: verify.ps1 on its own"
    Push-Location $d2
    try { $v = Invoke-Native $psExe @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'handover/verify.ps1', '-Card', 'C3') } finally { Pop-Location }
    Assert-True ($v.Code -eq 0 -and $v.Out -match 'GATE PASS C3') 'verify.ps1 -Card C3 passes on the finished repo'
    [System.IO.File]::AppendAllText((Join-Path $d2 'src/contracts/notes.ts'), "`n// tamper`n")
    Push-Location $d2
    try { $v = Invoke-Native $psExe @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'handover/verify.ps1', '-Card', 'T005') } finally { Pop-Location }
    Assert-True ($v.Code -eq 1 -and $v.Out -match 'forbidden: src/contracts/notes.ts' -and $v.Out -match 'GATE FAIL T005 scope') 'editing a contract fails the scope gate'
}
finally {
    if (-not $Keep) {
        foreach ($t in $script:temps) { Remove-Item -LiteralPath $t -Recurse -Force -ErrorAction SilentlyContinue }
    } else {
        Write-Host "`nKept temp repos:"; $script:temps | ForEach-Object { Write-Host "  $_" }
    }
}

Write-Host ''
if ($script:failures -eq 0) { Write-Host 'E2E RESULT: ALL PASSED' -ForegroundColor Green; exit 0 }
Write-Host "E2E RESULT: $script:failures FAILED" -ForegroundColor Red
exit 1
