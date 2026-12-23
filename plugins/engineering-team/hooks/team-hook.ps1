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

    # Best effort: hides values that look like secrets.
    function Hide-Secret([string]$Text) {
        $name = '[A-Za-z0-9_-]*(?:token|secret|passwo?r?d|api[_-]?key|access[_-]?key|private[_-]?key|credential)[A-Za-z0-9_-]*'
        $value = '(?:"[^"]*"|''[^'']*''|[^\s"''\\;|&\[\]][^\s"''\\;|&]*)'
        $Text = $Text -replace '(://[^/:@ ]*:)[^@ ]+@', '$1[redacted]@'
        $Text = $Text -replace '(bearer|basic) +[A-Za-z0-9._~+/=-]{8,}', '$1 [redacted]'
        $Text = $Text -creplace '(gh[pousr]_|github_pat_|glpat-|sk-|xox[a-z]-|AKIA|ASIA|eyJ)[A-Za-z0-9_.-]{8,}', '[redacted]'
        $Text = $Text -replace "($name[`"']?[=:] *)$value", '$1[redacted]'
        $Text = $Text -replace "(--?$name +)$value", '$1[redacted]'
        return $Text -replace '(-u +["'']?[^ :"''\\]+:)[^ "''\\;|&]+', '$1[redacted]'
    }

    function Add-Record([string]$Status, [string]$Text) {
        $dir = Get-Field $data 'scratchpad_dir'
        if (-not $dir -or -not (Test-Path -LiteralPath $dir -PathType Container)) { return }
        $id = Get-Field $data 'agent_id'
        if (-not $id) { $id = 'main' }
        $line = @([DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ'), ($agent -replace '^engineering-team:', ''), $id, $Status, $Text) -join "`t"
        [System.IO.File]::AppendAllText((Join-Path $dir 'engineering-team-evidence.log'), "$line`n")
    }

    function Get-Missing([string]$Text) {
        return (@('Status', 'Checks run', 'Remaining issues') | Where-Object { $Text.IndexOf($_, [StringComparison]::OrdinalIgnoreCase) -lt 0 }) -join ', '
    }

    $agent = [string](Get-Field $data 'agent_type')
    switch ([string](Get-Field $data 'hook_event_name')) {
        { $_ -in 'PostToolUse', 'PostToolUseFailure' } {
            $status = if ($_ -eq 'PostToolUseFailure') { 'FAILED' } else { 'ok' }
            $toolInput = Get-Field $data 'tool_input'
            if ((Get-Field $toolInput 'run_in_background') -eq $true) { $status = 'started' }
            $command = Hide-Secret (([string](Get-Field $toolInput 'command')) -replace "`r?`n", '\n' -replace "`t", '\t')
            if ($command.Length -gt 400) { $command = $command.Substring(0, 400) }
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
