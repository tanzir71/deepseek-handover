# replay-executor.ps1 - a scripted stand-in for DeepSeek, used by e2e-loop.ps1.
# It "executes" a card by copying the tested reference solution for that card into the repo,
# then appends a report to handover/PROGRESS.md, exactly as the executor rules require.
# REPLAY_BREAK=<card id> makes it also edit package.json for that card (a scope violation).
# REPLAY_BLOCK=<card id> makes it write a BLOCKED entry for that card instead of working.
param(
    [Parameter(Mandatory = $true)][string]$Card,
    [Parameter(Mandatory = $true)][string]$SolutionDir
)
$ErrorActionPreference = 'Stop'
$repo = (Get-Location).Path
$enc = New-Object System.Text.UTF8Encoding($false)
Write-Host "[replay] executing $Card in $repo"

if ($env:REPLAY_BLOCK -eq $Card) {
    $entry = "`n## ${Card}: replay block`n- Status: open`n- Raised by: executor`n- Attempts: 1`n- Suspected cause: scripted block for testing`n"
    [System.IO.File]::AppendAllText((Join-Path $repo 'handover/BLOCKED.md'), $entry, $enc)
    Write-Host "[replay] wrote BLOCKED entry"
    exit 0
}

$src = Join-Path $SolutionDir $Card
$changed = @()
if (Test-Path -LiteralPath $src) {
    Get-ChildItem -LiteralPath $src -Recurse -File -Force | ForEach-Object {
        $rel = $_.FullName.Substring($src.Length).TrimStart('\', '/')
        $dest = Join-Path $repo $rel
        $dir = Split-Path -Parent $dest
        if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
        Copy-Item -LiteralPath $_.FullName -Destination $dest -Force
        $changed += ($rel -replace '\\', '/')
    }
}

if ($env:REPLAY_BREAK -eq $Card) {
    [System.IO.File]::AppendAllText((Join-Path $repo 'package.json'), "`n", $enc)
    $changed += 'package.json'
}

$report = "`n### ${Card}: replay`n- Result: GATE PASS`n- Files changed: " + ($(if ($changed.Count) { $changed -join ', ' } else { 'none' })) +
          "`n- Commands run: none (replay)`n- Deviations: none`n- Learnings: none`n"
[System.IO.File]::AppendAllText((Join-Path $repo 'handover/PROGRESS.md'), $report, $enc)
Write-Host "[replay] changed: $($changed -join ', ')"
exit 0
