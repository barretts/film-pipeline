<#
.SYNOPSIS
  Safe repo cleanup for TakeFive (dry-run by default; pass -Apply to execute).
  - Archives 7 legacy .cmd launchers into TakeFive/archive/launchers/
  - Removes ~296 MB of duplicate/obsolete MP4s in films/spare-key/{h3-dialogue,native-h3}
#>
param(
    [switch]$Apply
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$TakeFive = Join-Path $RepoRoot "TakeFive"
$ArchiveLaunchers = Join-Path $TakeFive "archive\launchers"

$LegacyLaunchers = @(
    "Directed-Film.cmd",
    "Generate-H3.cmd",
    "Generate-Realistic.cmd",
    "Generate-Snow.cmd",
    "Make-OpenRouter-Shot.cmd",
    "Make-Steering-Video.cmd",
    "Render.cmd"
)

$DuplicateDirs = @(
    "films\spare-key\h3-dialogue",
    "films\spare-key
ative-h3"
)

Write-Host "TakeFive Repo Cleanup (Mode: $(if ($Apply) {'APPLY'} else {'DRY-RUN'}))" -ForegroundColor Cyan

foreach ($cmd in $LegacyLaunchers) {
    $src = Join-Path $TakeFive $cmd
    if (Test-Path $src) {
        if ($Apply) {
            New-Item -ItemType Directory -Force -Path $ArchiveLaunchers | Out-Null
            Move-Item -Path $src -Destination (Join-Path $ArchiveLaunchers $cmd) -Force
            Write-Host "  [MOVED] $cmd -> archive\launchers\$cmd" -ForegroundColor Green
        } else {
            Write-Host "  [DRY-RUN] Would move $cmd -> archive\launchers\$cmd" -ForegroundColor Yellow
        }
    }
}

foreach ($rel in $DuplicateDirs) {
    $dir = Join-Path $TakeFive $rel
    if (Test-Path $dir) {
        $mb = [math]::Round(((Get-ChildItem $dir -Recurse -File | Measure-Object -Property Length -Sum).Sum / 1MB), 1)
        if ($Apply) {
            Remove-Item -Path $dir -Recurse -Force
            Write-Host "  [DELETED] $rel ($mb MB freed)" -ForegroundColor Green
        } else {
            Write-Host "  [DRY-RUN] Would delete $rel ($mb MB)" -ForegroundColor Yellow
        }
    }
}
