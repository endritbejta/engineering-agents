echo `# <#` > /dev/null
# Starts the team hook in whichever shell Claude Code uses. This file is valid
# in both: sh stops at "exit 0" below, and PowerShell skips this part as a
# comment. The .ps1 name is required by PowerShell and ignored by sh.
# Keep LF line endings (see .gitattributes), or sh fails.
. "$CLAUDE_PLUGIN_ROOT/hooks/team-hook.sh"
exit 0
#> > $null
. "$env:CLAUDE_PLUGIN_ROOT/hooks/team-hook.ps1"
