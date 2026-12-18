<#
.SYNOPSIS
    Starts a Claude Code session led by the Technical Lead, optionally with a model profile.

.DESCRIPTION
    Usage: team.ps1 [-ModelProfile <name|path>] [claude args...]

    -ModelProfile must come first. It loads profiles/<name>.env (or a file
    path) into the environment of this process only. Every other argument is
    passed to `claude --agent engineering-team:technical-lead` unchanged.

    Windows PowerShell 5.1 can mangle double quotes inside arguments passed to
    native programs; use PowerShell 7+ if your prompt contains quotes.

.EXAMPLE
    ./scripts/team.ps1
.EXAMPLE
    ./scripts/team.ps1 -ModelProfile economy
.EXAMPLE
    ./scripts/team.ps1 -ModelProfile max-quality --effort xhigh
.EXAMPLE
    ./scripts/team.ps1 --model sonnet --effort high
#>
# No param() block on purpose: arguments are parsed by hand so that claude
# flags such as --model are passed through instead of binding to a parameter.

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Agent = 'engineering-team:technical-lead'
$ProfilesDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'profiles'
$Allowed = '^(ANTHROPIC_DEFAULT_(OPUS|SONNET|HAIKU|FABLE)_MODEL|CLAUDE_CODE_SUBAGENT_MODEL|CLAUDE_CODE_SUBAGENT_MODEL_FORCE|CLAUDE_CODE_SUBAGENT_EFFORT|CLAUDE_CODE_EFFORT_LEVEL)$'

function Fail([string]$Message) { [Console]::Error.WriteLine("ERROR: $Message"); exit 1 }

$rest = @($args)
$modelProfile = $null
if ($rest.Count -gt 0) {
    $first = [string]$rest[0]
    if ($first -in @('-h', '--help', '-?')) {
        Write-Host 'Usage: team.ps1 [-ModelProfile <name|path>] [claude args...]'
        $names = @(Get-ChildItem -LiteralPath $ProfilesDir -Filter '*.env' | ForEach-Object { $_.BaseName })
        Write-Host "Profiles: $($names -join ' ')"
        exit 0
    }
    if ($first -match '^-(ModelProfile|Profile)(:(.+))?$') {
        if ($Matches[3]) {
            $modelProfile = $Matches[3]
            $rest = @($rest | Select-Object -Skip 1)
        }
        else {
            if ($rest.Count -lt 2) { Fail '-ModelProfile needs a name or path' }
            $modelProfile = [string]$rest[1]
            $rest = @($rest | Select-Object -Skip 2)
        }
    }
}

if (-not (Get-Command claude -ErrorAction SilentlyContinue)) { Fail "The 'claude' CLI was not found on PATH." }

if ($modelProfile) {
    $file = $modelProfile
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { $file = Join-Path $ProfilesDir "$modelProfile.env" }
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { Fail "Profile not found: $modelProfile (looked for $file)" }
    foreach ($raw in Get-Content -LiteralPath $file) {
        $line = $raw.TrimStart([char]0xFEFF).Trim()
        if ($line -eq '' -or $line.StartsWith('#')) { continue }
        $i = $line.IndexOf('=')
        if ($i -lt 1) { Fail "Invalid line in ${file}: $line" }
        $key = $line.Substring(0, $i).Trim()
        $value = $line.Substring($i + 1).Trim().Trim('"', "'")
        if ($key -notmatch $Allowed) { Fail "Key not allowed in a profile: $key" }
        [Environment]::SetEnvironmentVariable($key, $value, 'Process')
        [Console]::Error.WriteLine("  $key=$value")
    }
    [Console]::Error.WriteLine("==> Profile: $modelProfile")
}

& claude --agent $Agent @rest
exit $LASTEXITCODE
