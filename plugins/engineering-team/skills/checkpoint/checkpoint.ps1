# Windows version of checkpoint.sh, for Windows without Git Bash. The usage and
# the safety rules are described there. Keep the logic the same;
# tests/checkpoint.py runs both. Works in Windows PowerShell 5.1 and PowerShell 7.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Continue' # 5.1 turns git's stderr into errors otherwise
$utf8 = New-Object System.Text.UTF8Encoding($false)
[Console]::OutputEncoding = $utf8
foreach ($name in 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_PREFIX', 'GIT_OBJECT_DIRECTORY', 'GIT_LITERAL_PATHSPECS') {
    Remove-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue # setting $null leaves it empty in PowerShell 7
}

$refs = 'refs/engineering-team/checkpoints'
$index = $null
$safety = $null # set while a restore is changing files

function Clear-Index { if ($index) { Remove-Item -LiteralPath $index, "$index.lock", "$index.in" -Force -ErrorAction SilentlyContinue } }

function Stop-With([string]$Message, [int]$Code = 1) {
    Clear-Index
    if ($safety) { $Message = "stopped part way: $Message. The files from before are saved as $safety; go back with: restore $safety" }
    if ($Message) { [Console]::Error.WriteLine("checkpoint: $Message") }
    exit $Code
}

# Runs git and returns its output lines. Stops when git fails, unless -Quiet.
function Invoke-Git([string[]]$Arguments, [switch]$Quiet, [switch]$OwnIndex) {
    if ($OwnIndex) { $env:GIT_INDEX_FILE = $index }
    try {
        $all = @(& git @Arguments 2>&1)
        $code = $LASTEXITCODE
    }
    finally { Remove-Item Env:GIT_INDEX_FILE -ErrorAction SilentlyContinue }
    if ($code -ne 0) {
        if ($Quiet) { return '' }
        Stop-With "git $($Arguments[0]) failed: $(($all | ForEach-Object { "$_" }) -join ' ')"
    }
    return @($all | Where-Object { $_ -isnot [System.Management.Automation.ErrorRecord] })
}

# Feeds text to git through a file: PowerShell's own pipe changes line endings
# and encodings.
function Send-Git([string]$Text, [string]$Command) {
    [System.IO.File]::WriteAllText("$index.in", $Text, $utf8)
    $env:GIT_INDEX_FILE = $index
    $env:CHECKPOINT_INPUT = "$index.in"
    try {
        $out = @(& cmd.exe /d /c "git $Command < ""%CHECKPOINT_INPUT%"" 2>&1")
        $code = $LASTEXITCODE
    }
    finally { Remove-Item Env:GIT_INDEX_FILE, Env:CHECKPOINT_INPUT -ErrorAction SilentlyContinue }
    if ($code -ne 0) { Stop-With "git $Command failed: $($out -join ' ')" }
}

# Prints the tree of the working files as they are now, and leaves it in the
# separate index. See snapshot in checkpoint.sh.
function Get-Snapshot([string]$From) { # a tree to start from instead of the real index
    Clear-Index
    $entries = @(Invoke-Git '-c', 'core.quotePath=true', 'ls-files', '--stage' | Where-Object { $_ -notlike '160000 *' })
    if ($From) { Invoke-Git 'read-tree', $From -OwnIndex | Out-Null }
    elseif ($entries.Count) { Send-Git (($entries -join "`n") + "`n") 'update-index --index-info' }
    Invoke-Git '-c', 'advice.addEmbeddedRepo=false', '-c', 'core.safecrlf=false', 'add', '-A', '.' -OwnIndex | Out-Null
    $repos = @(Invoke-Git '-c', 'core.quotePath=true', 'ls-files', '--stage' -OwnIndex | Where-Object { $_ -like '160000 *' } |
            ForEach-Object { $_ -replace '^160000 ([0-9a-f]*) [0-3]\t', "0 `$1`t" })
    if ($repos.Count) { Send-Git (($repos -join "`n") + "`n") 'update-index --index-info' }
    return Invoke-Git @('write-tree') -OwnIndex
}

function Save-Checkpoint([string]$Label) {
    $tree = Get-Snapshot
    $head = Invoke-Git 'rev-parse', '-q', '--verify', 'HEAD^{commit}' -Quiet
    foreach ($who in 'AUTHOR', 'COMMITTER') {
        [Environment]::SetEnvironmentVariable("GIT_${who}_NAME", 'checkpoint', 'Process')
        [Environment]::SetEnvironmentVariable("GIT_${who}_EMAIL", 'checkpoint@localhost', 'Process')
    }
    $parent = @(if ($head) { '-p', $head })
    $commit = Invoke-Git (@('commit-tree', '--no-gpg-sign', $tree) + $parent + @('-m', $Label, '-m', "folder: $top"))
    $id = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + '-' + (Invoke-Git 'rev-parse', '--short=7', $commit)
    Invoke-Git 'update-ref', "$refs/$id", $commit | Out-Null
    if ((Invoke-Git 'rev-parse', '-q', '--verify', "$refs/$id^{tree}" -Quiet) -ne $tree) { Stop-With 'could not save' }
    return $id
}

function Compare-Tree([string]$From, [string]$To, [string[]]$Options) {
    return Invoke-Git (@('-c', 'core.quotePath=false', 'diff', '--no-ext-diff', '--no-color', '--no-renames', '--ignore-submodules=all') + $Options + @($From, $To, '--'))
}

function Get-ChangedPath([string]$From, [string]$To, [string]$Kind) {
    $names = (Compare-Tree $From $To '--name-only', '-z', "--diff-filter=$Kind") -join "`n"
    return @($names.Split([char]0) | Where-Object { $_ })
}

# 'none', 'folder', or 'other' for a file or any kind of link.
function Get-Kind([string]$Path) {
    try { $attributes = [System.IO.File]::GetAttributes((Join-Path $top $Path)) }
    catch [System.IO.FileNotFoundException], [System.IO.DirectoryNotFoundException] { return 'none' }
    catch { return 'other' }
    if (($attributes -band [System.IO.FileAttributes]::Directory) -and -not ($attributes -band [System.IO.FileAttributes]::ReparsePoint)) { return 'folder' }
    return 'other'
}

# What a restore would overwrite without having a copy. See in_the_way in
# checkpoint.sh.
function Get-Blocker([string]$Target, [string]$Now) {
    $found = @()
    foreach ($path in Get-ChangedPath $Target $Now 'D') {
        $parts = $path.Split('/')
        $part = ''
        $open = $true # nothing found above the path that settles it
        for ($i = 0; $open -and $i -lt $parts.Count - 1; $i++) {
            $part = if ($part) { "$part/$($parts[$i])" } else { $parts[$i] }
            $kind = Get-Kind $part
            if ($kind -eq 'other') {
                if (-not (Invoke-Git '--literal-pathspecs', 'ls-files', '--error-unmatch', '--', $part -Quiet -OwnIndex)) { $found += $part }
            }
            elseif ($kind -eq 'folder' -and (Get-Kind "$part/.git") -ne 'none') { $found += "$part (a repository of its own)" }
            elseif ($kind -eq 'folder') { continue }
            $open = $false
        }
        if (-not $open) { continue }
        $kind = Get-Kind $path
        if ($kind -eq 'other') { $found += $path }
        elseif ($kind -eq 'folder') { $found += @(Invoke-Git '--literal-pathspecs', '-c', 'core.quotePath=false', 'ls-files', '--others', '--', $path -OwnIndex) }
    }
    return @($found | Where-Object { $_ } | Sort-Object -Unique)
}

function Remove-Path([string]$Path) {
    $full = Join-Path $top $Path
    $attributes = [System.IO.File]::GetAttributes($full)
    if ($attributes -band [System.IO.FileAttributes]::Directory) { [System.IO.Directory]::Delete($full) } # a link to a folder
    else {
        [System.IO.File]::SetAttributes($full, [System.IO.FileAttributes]::Normal)
        [System.IO.File]::Delete($full)
    }
}

$top = Invoke-Git 'rev-parse', '--show-toplevel' -Quiet
if (-not $top) { Stop-With 'not a git repository' }
Set-Location -LiteralPath $top
if ((Invoke-Git 'config', '--bool', 'core.sparseCheckout' -Quiet) -eq 'true') { Stop-With 'sparse checkouts are not supported' }
$index = "$(Invoke-Git 'rev-parse', '--absolute-git-dir')/engineering-team-index.$PID"

$command = if ($args.Count) { [string]$args[0] } else { '' }
$rest = @($args | Select-Object -Skip 1)
switch ($command) {
    'save' {
        $label = if ($rest.Count) { $rest -join ' ' } else { 'checkpoint' }
        Save-Checkpoint $label
    }
    'list' { Invoke-Git 'for-each-ref', '--sort=-refname', '--format=%(refname:lstrip=3)  %(contents:subject)', $refs }
    'prune' {
        if (-not $rest.Count -or "$($rest[0])" -notmatch '^[0-9]{1,5}$') { Stop-With 'prune needs a number of days, up to 99999' }
        $cutoff = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds() - [long]$rest[0] * 86400
        $old = @(foreach ($line in Invoke-Git 'for-each-ref', '--sort=refname', '--format=%(committerdate:unix) %(refname:lstrip=3)  %(contents:subject)', $refs) {
                $when, $shown = "$line" -split ' ', 2
                if ($shown -and [long]$when -le $cutoff) { $shown }
            })
        if (-not $old.Count) { "No checkpoints older than $($rest[0]) days." }
        else {
            $old
            "Nothing was deleted. To delete exactly these: delete $(($old | ForEach-Object { ($_ -split ' ')[0] }) -join ' ')"
        }
    }
    'delete' {
        if (-not $rest.Count) { Stop-With 'delete needs one or more checkpoint ids' }
        foreach ($id in $rest) { # all of them have to exist before any is deleted
            # the exact name only: rev-parse would also accept <id>^0 and the like
            if (-not (Invoke-Git 'show-ref', '--verify', "$refs/$id" -Quiet)) { Stop-With "nothing was deleted: no checkpoint called '$id'" }
        }
        foreach ($id in $rest) {
            Invoke-Git 'update-ref', '-d', "$refs/$id" | Out-Null
            "Deleted $id"
        }
    }
    'changed' {
        if (-not $rest.Count) { Stop-With 'changed needs a checkpoint or commit' }
        $base = Invoke-Git 'rev-parse', '-q', '--verify', "$refs/$($rest[0])^{commit}" -Quiet
        if (-not $base) { $base = Invoke-Git 'rev-parse', '-q', '--verify', "$($rest[0])^{commit}" -Quiet }
        if (-not $base) { Stop-With "no checkpoint or commit called '$($rest[0])'" }
        $exclude = @(foreach ($given in @($rest | Select-Object -Skip 1)) {
                $path = "$given".Replace('\', '/') -replace '/$', '' -replace '^\./', ''
                if ($path -in '', '.' -or $path.StartsWith('/')) { Stop-With "'$given' would leave out everything; give paths relative to the repository root" }
                ":(exclude,top,literal)$path"
            })
        $now = Get-Snapshot
        Invoke-Git (@('-c', 'core.quotePath=false', 'diff', '--no-ext-diff', '--no-color', '--name-status', '--no-renames', '--ignore-submodules=all', $base, $now, '--', '.') + $exclude)
    }
    'restore' {
        if (-not $rest.Count) { Stop-With 'restore needs a checkpoint id' }
        $id = [string]$rest[0]
        $target = Invoke-Git 'rev-parse', '-q', '--verify', "$refs/$id^{tree}" -Quiet
        if (-not $target) { Stop-With "no checkpoint called '$id'" }
        $now = Get-Snapshot
        $blocked = @(Get-Blocker $target $now)
        if ($blocked.Count) {
            Stop-With "refused, nothing was changed. These are in the way and in no backup, because git ignores them or they belong to another repository:`n$($blocked -join "`n")`nAsk the user to move them first."
        }
        if ($rest.Count -lt 2 -or $rest[1] -ne '--approved') {
            "Restoring $id would undo these changes (A = file would be deleted, D = file would come back):"
            Compare-Tree $target $now @('--name-status')
            $savedIn = @(Invoke-Git 'log', '-1', '--format=%b', "$refs/$id" | Where-Object { $_ -like 'folder: *' }) -replace '^folder: ', ''
            if ("$savedIn" -ne "$top") { "Note: this checkpoint was made in another folder: $savedIn" }
            'Nothing was changed. After the user approves, run it again with --approved.'
            Stop-With '' 3
        }
        $copy = Save-Checkpoint "before restoring $id"
        if ((Invoke-Git 'rev-parse', '-q', '--verify', "$refs/$copy^{tree}" -Quiet) -ne $now) { Stop-With 'nothing was changed: files are being edited right now' }
        $safety = $copy
        foreach ($path in Get-ChangedPath $target $now 'A') {
            try { Remove-Path $path } catch { Stop-With "could not delete $path" }
        }
        Clear-Index
        Invoke-Git 'read-tree', $target -OwnIndex | Out-Null
        $write = @(Get-ChangedPath $target $now 'DMT')
        if ($write.Count) { Send-Git (($write -join "`0") + "`0") 'checkout-index --force -z --stdin' }
        if ((Get-Snapshot $target) -ne $target) { Stop-With 'the files do not match the checkpoint' }
        $safety = $null
        "Restored $id and checked it. The files from before are saved as $copy; go back with: restore $copy"
        $was = Invoke-Git 'rev-parse', '-q', '--verify', "$refs/$id^" -Quiet
        $head = Invoke-Git 'rev-parse', '-q', '--verify', 'HEAD^{commit}' -Quiet
        if ("$was" -ne "$head") { "Note: commits made since then are still on the branch (it was at $was, now $head)." }
    }
    default { Stop-With 'use: save [label] | list | changed <id> [path...] | restore <id> [--approved] | prune <days> | delete <id>...' }
}
Stop-With '' 0
