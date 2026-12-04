<#
.SYNOPSIS
    Installs gemini-web-research-bridge (web_research.py, .env template, and AGY/Claude Code skills).
.PARAMETER Target
    Which agent skill(s) to install: all (default), antigravity, or claude.
.EXAMPLE
    .\scripts\install.ps1 -Target all
#>
[CmdletBinding()]
param(
    [ValidateSet("all", "antigravity", "claude")]
    [string]$Target = "all"
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$BridgeDir = if ($env:AGY_RESEARCH_DIR) { $env:AGY_RESEARCH_DIR } else { Join-Path $env:USERPROFILE ".agy_research" }
$ReportsDir = Join-Path $BridgeDir "reports"

Write-Host "[1/3] Installing web_research.py into $BridgeDir ..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $BridgeDir, $ReportsDir | Out-Null
Copy-Item (Join-Path $RepoRoot "scripts\web_research.py") (Join-Path $BridgeDir "web_research.py") -Force

$EnvPath = Join-Path $BridgeDir ".env"
if (-not (Test-Path $EnvPath)) {
    Copy-Item (Join-Path $RepoRoot ".env.example") $EnvPath
    Write-Host "  -> Created $EnvPath from .env.example (edit it with your Gmail App Password)." -ForegroundColor Yellow
} else {
    Write-Host "  -> Existing $EnvPath preserved (not overwritten)." -ForegroundColor Green
}

Write-Host "[2/3] Installing agent skill(s) (Target: $Target) ..." -ForegroundColor Cyan
if ($Target -in @("all", "antigravity")) {
    $AgySkillDir = Join-Path $env:USERPROFILE ".gemini\config\skills\deep-research-web"
    New-Item -ItemType Directory -Force -Path $AgySkillDir | Out-Null
    Copy-Item (Join-Path $RepoRoot "skills\antigravity\deep-research-web\SKILL.md") (Join-Path $AgySkillDir "SKILL.md") -Force
    Write-Host "  -> Installed Antigravity skill: $AgySkillDir\SKILL.md" -ForegroundColor Green
}

if ($Target -in @("all", "claude")) {
    $ClaudeSkillDir = Join-Path $env:USERPROFILE ".claude\skills\deep-research-web"
    New-Item -ItemType Directory -Force -Path $ClaudeSkillDir | Out-Null
    Copy-Item (Join-Path $RepoRoot "skills\claude-code\deep-research-web\SKILL.md") (Join-Path $ClaudeSkillDir "SKILL.md") -Force
    Write-Host "  -> Installed Claude Code skill: $ClaudeSkillDir\SKILL.md" -ForegroundColor Green
}

Write-Host "[3/3] Running offline self-test ..." -ForegroundColor Cyan
& python -I (Join-Path $RepoRoot "tests\test_web_research.py")
if ($LASTEXITCODE -ne 0) {
    throw "Self-test failed with exit code $LASTEXITCODE"
}

Write-Host ""
Write-Host "Installation complete! Next steps:" -ForegroundColor Green
Write-Host "  1. Edit $EnvPath with your Gmail address & 16-char Google App Password."
Write-Host "  2. Paste prompts\gemini_scheduled_action_prompt.md into https://gemini.google.com/scheduled"
Write-Host "  3. Run: python `"$BridgeDir\web_research.py`" status"
