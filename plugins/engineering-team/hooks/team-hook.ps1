# Windows version of team-hook, used when Git Bash is not installed. Keep the
# logic the same as team-hook.sh; tests/hooks runs both against the same cases.
# Works in Windows PowerShell 5.1 and PowerShell 7. Fails open.
try {
    $reader = New-Object System.IO.StreamReader([Console]::OpenStandardInput(), (New-Object System.Text.UTF8Encoding($false)))
    $raw = $reader.ReadToEnd()
    if (-not ($raw.Contains('"agent_type":"engineering-team:') -or $raw.Contains('"subagent_type":"engineering-team:'))) { exit 0 }
    $data = $raw | ConvertFrom-Json
    # Claude Code reads UTF-8; a path in the answer can hold any letter.
    [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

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

    # The body of a heredoc that cat or tee only writes out is data, so its length
    # is kept instead; anything else is kept as it is.
    function Compress-Heredoc([string]$Text) {
        $file = '[^ ;&|<>$`()''"#\\]+'
        $opener = "(^|&& *|; *)(cat|tee)( +-a)?( *>>? *$file| +$file)? *<<(-?)[ ]*('[A-Za-z0-9_.-]+'|`"[A-Za-z0-9_.-]+`"|\\?[A-Za-z0-9_.-]+)( *>>? *$file)? *`$"
        $lines = $Text.Split("`n")
        $out = New-Object System.Collections.Generic.List[string]
        $single = 0
        $double = 0
        for ($i = 0; $i -lt $lines.Count; $i++) {
            $line = $lines[$i] -creplace '\r$', ''
            $out.Add($lines[$i])
            $end = 0
            $match = [regex]::Match($line, $opener)
            if ($match.Success) {
                $before = $line.Substring(0, $match.Index)
                # Inside a string or a comment it opens nothing.
                if (($single + ($before.Split("'").Count - 1)) % 2 -eq 0 -and ($double + ($before.Split('"').Count - 1)) % 2 -eq 0 -and -not $before.Contains('#')) {
                    $word = $match.Groups[6].Value
                    $quoted = $word -match '[''"\\]'
                    $word = $word -replace '[''"\\]', ''
                    for ($end = $i + 1; $end -lt $lines.Count; $end++) {
                        $candidate = $lines[$end] -creplace '\r$', ''
                        if ($match.Groups[5].Value) { $candidate = $candidate.TrimStart("`t") }
                        if ($candidate -ceq $word) { break }
                    }
                    if ($end -ge $lines.Count) { $end = 0 }
                    # An unquoted delimiter lets the shell run $(...) in the body.
                    if (-not $quoted) {
                        for ($k = $i + 1; $k -lt $end; $k++) { if ($lines[$k].Contains('$(') -or $lines[$k].Contains('`')) { $end = 0; break } }
                    }
                }
            }
            $single += $lines[$i].Split("'").Count - 1
            $double += $lines[$i].Split('"').Count - 1
            if ($end) {
                if ($end -gt $i + 1) { $out.Add("[$($end - $i - 1) lines not shown]") }
                $out.Add($lines[$end])
                $i = $end
            }
        }
        return ($out -join "`n")
    }

    # The log sits in the session's own folder, next to its transcript: Claude
    # Code gives that path to every hook, and reading there needs no prompt.
    $logName = 'engineering-team-evidence.log'
    $transcript = ([string](Get-Field $data 'transcript_path')).Replace('\', '/')
    $log = if ($transcript -cmatch '.\.jsonl$') { $transcript.Substring(0, $transcript.Length - 6) + "/$logName" } else { '' }

    # Fails when the log cannot be written. It is in the user's profile, so
    # Windows lets only that user read it.
    function Open-Log {
        if (-not $log) { return $false }
        if (Test-Path -LiteralPath $log -PathType Leaf) { return $true }
        try {
            [void][System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($log))
            [System.IO.File]::AppendAllText($log, "# time, agent, agent id, status, command`n")
            return $true
        }
        catch { return (Test-Path -LiteralPath $log -PathType Leaf) }
    }

    function Add-Record([string]$Status, [string]$Text) {
        if (-not (Open-Log)) { return }
        $id = Get-Field $data 'agent_id'
        if (-not $id) { $id = 'main' }
        $line = @([DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ'), ($agent -replace '^engineering-team:', ''), $id, $Status, $Text) -join "`t"
        # Another agent may be writing at the same moment.
        for ($try = 0; $try -lt 20; $try++) {
            try { [System.IO.File]::AppendAllText($log, "$line`n"); return }
            catch { Start-Sleep -Milliseconds (20 + (Get-Random -Maximum 60)) }
        }
    }

    function Send-Path([string]$EventName) {
        if (-not $log) { return }
        $text = if (Open-Log) {
            "Evidence log of this session: $log`nIt lists the shell commands team agents ran. Read it before you accept a claim that a check ran (team skill, Evidence log)."
        }
        else {
            "There is no evidence log in this session: the plugin cannot write $log. Say so in your report, and verify claims yourself."
        }
        [Console]::Out.WriteLine((@{ hookSpecificOutput = @{ hookEventName = $EventName; additionalContext = $text } } | ConvertTo-Json -Compress))
    }

    # Logs of sessions that ended more than 30 days ago.
    function Remove-OldLogs {
        if (-not $log) { return }
        $projects = Split-Path (Split-Path (Split-Path $log))
        $limit = [DateTime]::UtcNow.AddDays(-30)
        $old = Get-ChildItem -Path (Join-Path $projects "*/*/$logName") -ErrorAction SilentlyContinue |
            Where-Object { $_.LastWriteTimeUtc -lt $limit }
        foreach ($file in $old) {
            Remove-Item -LiteralPath $file.FullName -Force -ErrorAction SilentlyContinue
            try { [System.IO.Directory]::Delete($file.DirectoryName) } catch { }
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
        'SessionStart' {
            if ($agent -ceq 'engineering-team:technical-lead') { Remove-OldLogs; Send-Path 'SessionStart' }
        }
        'SubagentStart' {
            if ($agent -ceq 'engineering-team:technical-lead') { Send-Path 'SubagentStart' }
        }
        { $_ -in 'PostToolUse', 'PostToolUseFailure' } {
            if ((Get-Field $data 'tool_name') -in 'Agent', 'Task') {
                $delegated = [string](Get-Field (Get-Field $data 'tool_input') 'subagent_type')
                if ($_ -eq 'PostToolUse' -and $delegated.StartsWith('engineering-team:')) { Send-Path 'PostToolUse' }
                exit 0
            }
            if (-not $agent.StartsWith('engineering-team:')) { exit 0 }
            $status = if ($_ -eq 'PostToolUseFailure') { 'FAILED' } else { 'ok' }
            $toolInput = Get-Field $data 'tool_input'
            # Also covers a command that was moved to the background when it timed out.
            if ((Get-Field $toolInput 'run_in_background') -eq $true -or (Get-Field (Get-Field $data 'tool_response') 'backgroundTaskId')) { $status = 'started' }
            $command = Format-Line (Compress-Heredoc (Hide-Secret ([string](Get-Field $toolInput 'command'))))
            # A very long line keeps its start and its end.
            if ($command.Length -gt 4000) {
                $command = $command.Substring(0, 1500) + " ...[cut $($command.Length - 4000) characters]... " + $command.Substring($command.Length - 2500)
            }
            Add-Record $status $command
        }
        'SubagentStop' {
            $message = [string](Get-Field $data 'last_assistant_message')
            if (-not $message) { exit 0 }
            $missing = Get-Missing $message
            $own = Get-Field $data 'agent_transcript_path'
            if ($missing -and $own -and (Test-Path -LiteralPath $own -PathType Leaf)) {
                # A short last message is fine when this agent already gave a full report.
                $said = (Get-Content -LiteralPath $own -Encoding UTF8 | Where-Object { $_.Contains('"type":"assistant"') }) -join "`n"
                if (-not (Get-Missing $said)) { $missing = '' }
            }
            if (-not $missing) { exit 0 }
            if ((Get-Field $data 'stop_hook_active') -eq $true) {
                Add-Record 'INCOMPLETE' "report still lacks: $missing"
            }
            else {
                $reason = "Your handoff report lacks: $missing. Send the complete report using the handoff report in the engineering-standards skill. Report only checks you actually ran; write `"none`" where that is true."
                [Console]::Out.WriteLine((@{ decision = 'block'; reason = $reason } | ConvertTo-Json -Compress))
            }
        }
    }
}
catch { }
exit 0
