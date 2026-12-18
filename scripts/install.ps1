<#
.SYNOPSIS
    Installs, updates, checks or removes the engineering-team Claude Code plugin.

.DESCRIPTION
    Thin, idempotent wrapper around the official `claude plugin` CLI. It never
    edits settings.json by hand, so unrelated Claude Code configuration is left
    untouched: the CLI adds only the marketplace entry and the plugin entry.

.PARAMETER Action
    install (default) - add the marketplace if missing, install or update the plugin.
    update            - refresh the marketplace and update the plugin.
    status            - report what is installed, without changing anything.
    uninstall         - remove the plugin and the marketplace.

.PARAMETER Source
    Marketplace source: GitHub owner/repo (default), a git URL, or a local path
    to a clone of this repository. Append #<ref> to pin a branch or tag.

.PARAMETER Scope
    Plugin scope: user (all projects, default), project (written to the current
    repository's .claude/settings.json, shared with the team), or local.

.EXAMPLE
    ./scripts/install.ps1
.EXAMPLE
    ./scripts/install.ps1 -Action update
.EXAMPLE
    ./scripts/install.ps1 -Source C:\src\engineering-agents
#>
[CmdletBinding()]
param(
    [ValidateSet('install', 'update', 'status', 'uninstall')]
    [string]$Action = 'install',
    [string]$Source = 'endritbejta/engineering-agents',
    [ValidateSet('user', 'project', 'local')]
    [string]$Scope = 'user'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Marketplace = 'engineering-agents'
$Plugin = 'engineering-team'
$PluginId = "$Plugin@$Marketplace"

function Write-Step([string]$Message) { Write-Host "==> $Message" -ForegroundColor Cyan }
function Fail([string]$Message) { Write-Host "ERROR: $Message" -ForegroundColor Red; exit 1 }

# Runs the claude CLI and returns its stdout as one string; exits on failure.
# A simple function (not [CmdletBinding]) so arguments such as --json pass
# through untouched via $args. ErrorActionPreference is relaxed locally because
# Windows PowerShell 5.1 turns redirected native stderr into terminating errors.
function Invoke-Claude {
    $ErrorActionPreference = 'Continue'
    $all = @(& claude @args 2>&1)
    $code = $LASTEXITCODE
    $stdout = $all | Where-Object { $_ -isnot [System.Management.Automation.ErrorRecord] }
    if ($code -ne 0) {
        Fail "claude $($args -join ' ') failed (exit $code):`n$(($all | ForEach-Object { "$_" }) -join "`n")"
    }
    return (($stdout | ForEach-Object { "$_" }) -join "`n")
}

function Test-MarketplaceAdded {
    $list = Invoke-Claude plugin marketplace list --json | ConvertFrom-Json
    return [bool]($list | Where-Object { $_.name -eq $Marketplace })
}

function Get-InstalledPlugin {
    $list = Invoke-Claude plugin list --json | ConvertFrom-Json
    return $list | Where-Object { $_.id -eq $PluginId } | Select-Object -First 1
}

function Show-Status {
    $p = Get-InstalledPlugin
    if (-not $p) { Write-Host "$PluginId is not installed."; return $false }
    Write-Host "$PluginId $($p.version) installed (scope: $($p.scope), enabled: $($p.enabled))"
    return [bool]$p.enabled
}

if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
    Fail "The 'claude' CLI was not found on PATH. Install Claude Code first: https://code.claude.com/docs/en/setup"
}
Write-Step "Using $(Invoke-Claude --version)"

switch ($Action) {
    'status' {
        if (-not (Show-Status)) { exit 1 }
    }
    'uninstall' {
        if (Get-InstalledPlugin) {
            Write-Step "Uninstalling $PluginId"
            Invoke-Claude plugin uninstall $PluginId | Out-Null
        }
        if (Test-MarketplaceAdded) {
            Write-Step "Removing marketplace $Marketplace"
            Invoke-Claude plugin marketplace remove $Marketplace | Out-Null
        }
        Write-Host 'Removed. Other Claude Code configuration was not changed.'
    }
    default {
        if (Test-MarketplaceAdded) {
            Write-Step "Refreshing marketplace $Marketplace"
            Invoke-Claude plugin marketplace update $Marketplace | Out-Null
        }
        elseif ($Action -eq 'update') {
            Fail "Marketplace $Marketplace is not added. Run with -Action install first."
        }
        else {
            Write-Step "Adding marketplace from $Source"
            Invoke-Claude plugin marketplace add $Source | Out-Null
        }

        if (Get-InstalledPlugin) {
            Write-Step "Updating $PluginId"
            Invoke-Claude plugin update $PluginId | Out-Null
        }
        elseif ($Action -eq 'update') {
            Fail "$PluginId is not installed. Run with -Action install first."
        }
        else {
            Write-Step "Installing $PluginId (scope: $Scope)"
            Invoke-Claude plugin install $PluginId --scope $Scope | Out-Null
        }

        Write-Step 'Validating installation'
        if (-not (Show-Status)) { Fail "$PluginId is not installed and enabled after $Action." }
        Write-Host ''
        Write-Host 'Done. Restart Claude Code (or run /reload-plugins) to load the changes.'
        Write-Host "Start a session led by the Technical Lead with: claude --agent $($Plugin):technical-lead (or scripts\team.ps1 -ModelProfile <name>)"
    }
}
