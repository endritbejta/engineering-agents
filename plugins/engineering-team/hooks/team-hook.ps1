# Windows version of team-hook, used when Git Bash is not installed. Keep the
# logic the same as team-hook.sh; tests/hooks runs both against the same cases.
# Works in Windows PowerShell 5.1 and PowerShell 7. Fails open.
try {
    $reader = New-Object System.IO.StreamReader([Console]::OpenStandardInput(), (New-Object System.Text.UTF8Encoding($false)))
    $raw = $reader.ReadToEnd()
    if (-not $raw.Contains('"agent_type":"engineering-team:')) { exit 0 }
    $data = $raw | ConvertFrom-Json

    function Get-Field($Object, [string]$Name) {
        if ($null -ne $Object -and $Object.PSObject.Properties[$Name]) { return $Object.$Name }
        return $null
    }

    # Best effort: hides values that look like secrets. Same rules as team-hook.sh,
    # but on the plain text.
    function Hide-Secret([string]$Text) {
        $name = '(?:[A-Za-z0-9_-]*(?i:token|secret|passwo?r?d|passphrase|api[_-]?key|access[_-]?key|private[_-]?key|credential)[A-Za-z0-9_-]*|(?:[A-Z0-9_]*_)?(?:PASS|PWD|KEY|AUTH))'
        $value = '(?:"(?:[^"\\]|\\.)*"|\$?''[^'']*''|[^\s"''\\;|&\[\]][^\s"''\\;|&]*)'
        $rules = @(
            @('(://[^/:@ ]*:)[^@ ]+@', '$1[redacted]@'),
            @('((?i:authorization): *)[^"''\\]+', '$1[redacted]'),
            @('((?i:bearer|basic)) +[A-Za-z0-9._~+/=-]{8,}', '$1 [redacted]'),
            @('(^|[^A-Za-z0-9])(?:gh[pousr]_|github_pat_|glpat-|sk-|xox[a-z]-|AKIA|ASIA|eyJ)[A-Za-z0-9_.-]{8,}', '$1[redacted]'),
            @("($name[`"']? *[=:] *)$value", '$1[redacted]'),
            @("((?:--?|[_:/])$name +)$value", '$1[redacted]'),
            @('((?:^| )(?:-u *|--user[= ]+)["'']?[^ :"''\\]+:)[^ "''\\;|&]+', '$1[redacted]'),
            @('(sshpass +-p *)[^ ]+', '$1[redacted]')
        )
        foreach ($rule in $rules) { $Text = $Text -creplace $rule[0], $rule[1] }
        return $Text
    }

    # One line, escaped the way JSON does it, so both versions log the same text.
    function Format-Line([string]$Text) {
        return $Text.Replace('\', '\\').Replace('"', '\"').Replace("`r", '\r').Replace("`n", '\n').Replace("`t", '\t')
    }

    function Add-Record([string]$Status, [string]$Text) {
        $dir = Get-Field $data 'scratchpad_dir'
        if (-not $dir -or -not (Test-Path -LiteralPath $dir -PathType Container)) { return }
        $id = Get-Field $data 'agent_id'
        if (-not $id) { $id = 'main' }
        $line = @([DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ'), ($agent -replace '^engineering-team:', ''), $id, $Status, $Text) -join "`t"
        # Another agent may be writing at the same moment.
        for ($try = 0; $try -lt 20; $try++) {
            try { [System.IO.File]::AppendAllText((Join-Path $dir 'engineering-team-evidence.log'), "$line`n"); return }
            catch { Start-Sleep -Milliseconds (20 + (Get-Random -Maximum 60)) }
        }
    }

    function Get-Missing([string]$Text) {
        # Looks for the content, not the exact heading.
        return @(
            if ($Text -notmatch 'status|result|outcome') { 'Status' }
            if ($Text -notmatch 'check|tests? run|verif') { 'Checks run' }
            if ($Text -notmatch 'remaining|issue|unverified|not done|limitation') { 'Remaining issues' }
        ) -join ', '
    }

    $agent = [string](Get-Field $data 'agent_type')
    switch ([string](Get-Field $data 'hook_event_name')) {
        { $_ -in 'PostToolUse', 'PostToolUseFailure' } {
            $status = if ($_ -eq 'PostToolUseFailure') { 'FAILED' } else { 'ok' }
            $toolInput = Get-Field $data 'tool_input'
            # Also covers a command that was moved to the background when it timed out.
            if ((Get-Field $toolInput 'run_in_background') -eq $true -or (Get-Field (Get-Field $data 'tool_response') 'backgroundTaskId')) { $status = 'started' }
            $command = Format-Line (Hide-Secret ([string](Get-Field $toolInput 'command')))
            if ($command.Length -gt 600) { $command = $command.Substring(0, 600) + ' ...[cut]' }
            Add-Record $status $command
        }
        'SubagentStop' {
            $message = [string](Get-Field $data 'last_assistant_message')
            if (-not $message) { exit 0 }
            $missing = Get-Missing $message
            $transcript = Get-Field $data 'agent_transcript_path'
            if ($missing -and $transcript -and (Test-Path -LiteralPath $transcript -PathType Leaf)) {
                # A short last message is fine when this agent already gave a full report.
                $said = (Get-Content -LiteralPath $transcript -Encoding UTF8 | Where-Object { $_.Contains('"type":"assistant"') }) -join "`n"
                if (-not (Get-Missing $said)) { $missing = '' }
            }
            if (-not $missing) { exit 0 }
            if ((Get-Field $data 'stop_hook_active') -eq $true) {
                Add-Record 'INCOMPLETE' "report still lacks: $missing"
            }
            else {
                $reason = "Your handoff report lacks: $missing. Send the complete report using the handoff-report template from the engineering-standards skill. Report only checks you actually ran; write `"none`" where that is true."
                [Console]::Out.WriteLine((@{ decision = 'block'; reason = $reason } | ConvertTo-Json -Compress))
            }
        }
    }
}
catch { }
exit 0
