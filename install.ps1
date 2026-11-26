# install.ps1 - install the deepseek-handover skill as a personal Claude Code skill.
# Copies plugins/deepseek-handover/skills/deepseek-handover to %USERPROFILE%\.claude\skills\deepseek-handover.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1 [-Force]
# -Force replaces an existing copy; the old copy is renamed to a timestamped backup, never deleted.
param([switch]$Force)
$ErrorActionPreference = 'Stop'

$src = Join-Path $PSScriptRoot 'plugins\deepseek-handover\skills\deepseek-handover'
$skillsDir = Join-Path $HOME '.claude\skills'
$dest = Join-Path $skillsDir 'deepseek-handover'

if (-not (Test-Path -LiteralPath (Join-Path $src 'SKILL.md'))) { throw "Skill source not found: $src" }
if (-not (Test-Path -LiteralPath $skillsDir)) { New-Item -ItemType Directory -Path $skillsDir -Force | Out-Null }

if (Test-Path -LiteralPath $dest) {
    if (-not $Force) {
        Write-Host "Already installed at $dest. Rerun with -Force to update (the old copy is kept as a backup)."
        exit 1
    }
    $backup = "$dest.backup-" + (Get-Date).ToString('yyyyMMdd-HHmmss')
    Rename-Item -LiteralPath $dest -NewName (Split-Path -Leaf $backup)
    Write-Host "Previous copy kept at $backup"
}

Copy-Item -LiteralPath $src -Destination $dest -Recurse
Write-Host "Installed deepseek-handover to $dest"
Write-Host "In Claude Code, ask for a handover or type /deepseek-handover."
