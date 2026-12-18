<#
.SYNOPSIS
    Starts a Claude Code session led by the Technical Lead, optionally with a model profile.

.DESCRIPTION
    Loads profiles/<name>.env (or a path) into the environment of this
    process only, then runs `claude --agent engineering-team:technical-lead`
    with any remaining arguments passed through unchanged.

.EXAMPLE
    ./scripts/team.ps1
.EXAMPLE
    ./scripts/team.ps1 -ModelProfile economy
.EXAMPLE
    ./scripts/team.ps1 -ModelProfile max-quality --effort xhigh
#>
# A plain script (no [CmdletBinding]/[Parameter]) so that claude flags such as
# --effort reach $args instead of being rejected as unknown parameters.
# Named ModelProfile because $PROFILE is a PowerShell automatic variable.
param([string]$ModelProfile)
$ClaudeArgs = @($args)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Agent = 'engineering-team:technical-lead'
$ProfilesDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'profiles'
$Allowed = '^(ANTHROPIC_DEFAULT_(OPUS|SONNET|HAIKU|FABLE)_MODEL|CLAUDE_CODE_SUBAGENT_MODEL|CLAUDE_CODE_SUBAGENT_MODEL_FORCE|CLAUDE_CODE_SUBAGENT_EFFORT|CLAUDE_CODE_EFFORT_LEVEL)$'

function Fail([string]$Message) { Write-Host "ERROR: $Message" -ForegroundColor Red; exit 1 }

if (-not (Get-Command claude -ErrorAction SilentlyContinue)) { Fail "The 'claude' CLI was not found on PATH." }

if ($ModelProfile) {
    $file = $ModelProfile
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { $file = Join-Path $ProfilesDir "$ModelProfile.env" }
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { Fail "Profile not found: $ModelProfile (looked for $file)" }
    foreach ($raw in Get-Content -LiteralPath $file) {
        $line = $raw.TrimEnd("`r")
        if ($line -eq '' -or $line.StartsWith('#')) { continue }
        $i = $line.IndexOf('=')
        if ($i -lt 1) { Fail "Invalid line in ${file}: $line" }
        $key = $line.Substring(0, $i).Trim()
        $value = $line.Substring($i + 1)
        if ($key -notmatch $Allowed) { Fail "Key not allowed in a profile: $key" }
        [Environment]::SetEnvironmentVariable($key, $value, 'Process')
        [Console]::Error.WriteLine("  $key=$value")
    }
    [Console]::Error.WriteLine("==> Profile: $ModelProfile")
}

& claude --agent $Agent @ClaudeArgs
exit $LASTEXITCODE
