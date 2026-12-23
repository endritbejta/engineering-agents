# Windows version of checkpoint.sh, for Windows without Git Bash. See the usage
# there. Keep the logic the same; tests/checkpoint.py runs both.
# Works in Windows PowerShell 5.1 and PowerShell 7.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Continue' # 5.1 turns git's stderr into errors otherwise
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

$refs = 'refs/engineering-team/checkpoints'
$index = $null

function Stop-With([string]$Message, [int]$Code = 1) {
    if ($index) { Remove-Item -LiteralPath $index, "$index.lock" -Force -ErrorAction SilentlyContinue }
    if ($Message) { [Console]::Error.WriteLine("checkpoint: $Message") }
    exit $Code
}

# Runs git, stops on failure unless told otherwise, and returns its output lines.
function Invoke-Git([string[]]$Arguments, [switch]$Quiet) {
    $out = @(& git @Arguments 2>$null)
    if ($LASTEXITCODE -ne 0) {
        if ($Quiet) { return '' }
        Stop-With "git $($Arguments -join ' ') failed"
    }
    return $out
}

function Invoke-WithIndex([string[]]$Arguments) {
    $env:GIT_INDEX_FILE = $index
    try { return Invoke-Git $Arguments } finally { Remove-Item Env:GIT_INDEX_FILE -ErrorAction SilentlyContinue }
}

function Get-Snapshot {
    Remove-Item -LiteralPath $index -Force -ErrorAction SilentlyContinue
    $real = Invoke-Git 'rev-parse', '--git-path', 'index'
    if (Test-Path -LiteralPath $real -PathType Leaf) { Copy-Item -LiteralPath $real -Destination $index }
    Invoke-WithIndex 'add', '-A', '.' | Out-Null
    return Invoke-WithIndex @('write-tree')
}

function Save-Checkpoint([string]$Label) {
    $tree = Get-Snapshot
    $head = Invoke-Git 'rev-parse', '-q', '--verify', 'HEAD^{commit}' -Quiet
    foreach ($who in 'AUTHOR', 'COMMITTER') {
        [Environment]::SetEnvironmentVariable("GIT_${who}_NAME", 'checkpoint', 'Process')
        [Environment]::SetEnvironmentVariable("GIT_${who}_EMAIL", 'checkpoint@localhost', 'Process')
    }
    $parent = @(if ($head) { '-p', $head })
    $commit = Invoke-Git (@('commit-tree', '--no-gpg-sign', $tree) + $parent + @('-m', $Label))
    $id = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + '-' + (Invoke-Git 'rev-parse', '--short=7', $commit)
    Invoke-Git 'update-ref', "$refs/$id", $commit | Out-Null
    return $id
}

function Resolve-Point([string]$Name) {
    foreach ($candidate in "$refs/$Name", $Name) {
        $found = Invoke-Git 'rev-parse', '-q', '--verify', "$candidate^{commit}" -Quiet
        if ($found) { return $found }
    }
    Stop-With "no checkpoint or commit called '$Name'"
}

$top = Invoke-Git 'rev-parse', '--show-toplevel' -Quiet
if (-not $top) { Stop-With 'not a git repository' }
Set-Location -LiteralPath $top
$index = Join-Path (Invoke-Git 'rev-parse', '--absolute-git-dir') "engineering-team-index.$PID"

$command = if ($args.Count) { [string]$args[0] } else { '' }
$rest = @($args | Select-Object -Skip 1)
switch ($command) {
    'save' {
        $label = if ($rest.Count) { $rest -join ' ' } else { 'checkpoint' }
        Save-Checkpoint $label
    }
    'list' { Invoke-Git 'for-each-ref', '--sort=-refname', '--format=%(refname:lstrip=3)  %(contents:subject)', $refs }
    'changed' {
        if (-not $rest.Count) { Stop-With 'changed needs a checkpoint or commit' }
        $base = Resolve-Point $rest[0]
        $exclude = @($rest | Select-Object -Skip 1 | ForEach-Object { ':(exclude,top,literal)' + ("$_".Replace('\', '/').TrimEnd('/')) })
        Invoke-Git (@('-c', 'core.quotePath=false', 'diff', '--name-status', '--no-renames', $base, (Get-Snapshot), '--', '.') + $exclude)
    }
    'restore' {
        if (-not $rest.Count) { Stop-With 'restore needs a checkpoint id' }
        $id = [string]$rest[0]
        $target = Invoke-Git 'rev-parse', '-q', '--verify', "$refs/$id^{commit}" -Quiet
        if (-not $target) { Stop-With "no checkpoint called '$id'" }
        $now = Get-Snapshot
        if ($rest.Count -lt 2 -or $rest[1] -ne '--approved') {
            "Restoring $id would undo these changes (A = file would be deleted):"
            Invoke-Git '-c', 'core.quotePath=false', 'diff', '--name-status', '--no-renames', $target, $now
            'Nothing was changed. After the user approves, run it again with --approved.'
            Stop-With '' 3
        }
        $safety = Save-Checkpoint "before restoring $id"
        $added = (Invoke-Git 'diff', '--name-only', '-z', '--no-renames', '--diff-filter=A', $target, $now) -join "`n"
        foreach ($path in $added.Split([char]0)) {
            if ($path) { [System.IO.File]::Delete((Join-Path $top $path)) }
        }
        Remove-Item -LiteralPath $index -Force -ErrorAction SilentlyContinue
        Invoke-WithIndex 'read-tree', $target | Out-Null
        Invoke-WithIndex 'checkout-index', '--all', '--force' | Out-Null
        if ((Get-Snapshot) -ne (Invoke-Git 'rev-parse', "$target^{tree}")) {
            Stop-With "the files do not match the checkpoint; the earlier state is saved as $safety"
        }
        "Restored $id and checked that every file matches. Undo with: restore $safety"
        $was = Invoke-Git 'rev-parse', '-q', '--verify', "$target^" -Quiet
        $head = Invoke-Git 'rev-parse', '-q', '--verify', 'HEAD^{commit}' -Quiet
        if ("$was" -ne "$head") { "Note: commits made since then are still on the branch (it was at $was, now $head)." }
    }
    default { Stop-With 'use: save [label] | list | changed <id> [path...] | restore <id> [--approved]' }
}
Stop-With '' 0
