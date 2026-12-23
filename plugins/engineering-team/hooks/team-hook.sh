# Hook for the engineering-team agents, for sh (macOS, Linux) and Git Bash.
# team-hook.ps1 is the same logic for Windows without Git Bash; run.ps1 picks.
#
# - After each shell command of a team agent: add one line to the evidence log.
#   Never the output; likely secrets in the command are redacted.
# - When a specialist finishes: send it back once if its report lacks a section.
#
# Fails open: anything unexpected exits 0 and changes nothing.

input=$(cat)
case "$input" in *'"agent_type":"engineering-team:'*) ;; *) exit 0 ;; esac

# Value of a JSON string field, still escaped. Text nested in another string has
# its quotes escaped, so it cannot match.
field() {
  printf '%s' "$input" | tr '\n' ' ' | LC_ALL=C sed -n -E 's/.*"'"$1"'":"(([^"\\]|\\.)*)".*/\1/p'
}

# Best effort: hides values that look like secrets. Works on the JSON-escaped
# text, where a double quote is \" and a backslash is \\.
redact() {
  # Names: anything containing token, secret, password, ...; or an upper-case
  # variable whose last part is PASS, PWD, KEY or AUTH.
  name='([A-Za-z0-9_-]*([Tt][Oo][Kk][Ee][Nn]|[Ss][Ee][Cc][Rr][Ee][Tt]|[Pp][Aa][Ss][Ss][Ww][Oo]?[Rr]?[Dd]|[Pp][Aa][Ss][Ss][Pp][Hh][Rr][Aa][Ss][Ee]|[Aa][Pp][Ii][_-]?[Kk][Ee][Yy]|[Aa][Cc][Cc][Ee][Ss][Ss][_-]?[Kk][Ee][Yy]|[Pp][Rr][Ii][Vv][Aa][Tt][Ee][_-]?[Kk][Ee][Yy]|[Cc][Rr][Ee][Dd][Ee][Nn][Tt][Ii][Aa][Ll])[A-Za-z0-9_-]*|([A-Z0-9_]*_)?(PASS|PWD|KEY|AUTH))'
  assign="($name(\\\\?[\"'])? *[=:] *)" # NAME=value, "name": "value"
  flag="((--?|[_:/])$name +)"           # --name value, :_authToken value
  double='\\"([^"\\]|\\\\\\"|\\[^"])*\\"'
  single="[\$]?'[^']*'"
  bare="[^] \"'\\\\;|&[][^ \"'\\\\;|&]*"
  LC_ALL=C sed -E \
    -e 's#(://[^/:@ ]*:)[^@ ]+@#\1[redacted]@#g' \
    -e "s/([Aa][Uu][Tt][Hh][Oo][Rr][Ii][Zz][Aa][Tt][Ii][Oo][Nn]: *)[^\"'\\\\]+/\\1[redacted]/g" \
    -e 's/([Bb][Ee][Aa][Rr][Ee][Rr]|[Bb][Aa][Ss][Ii][Cc]) +[A-Za-z0-9._~+\/=-]{8,}/\1 [redacted]/g' \
    -e 's/(^|[^A-Za-z0-9])(gh[pousr]_|github_pat_|glpat-|sk-|xox[a-z]-|AKIA|ASIA|eyJ)[A-Za-z0-9_.-]{8,}/\1[redacted]/g' \
    -e "s/$assign$double/\\1[redacted]/g" -e "s/$assign$single/\\1[redacted]/g" -e "s/$assign$bare/\\1[redacted]/g" \
    -e "s/$flag$double/\\1[redacted]/g" -e "s/$flag$single/\\1[redacted]/g" -e "s/$flag$bare/\\1[redacted]/g" \
    -e "s/((^| )(-u *|--user[= ]+)(\\\\?[\"'])?[^ :\"'\\\\]+:)[^ \"'\\\\;|&]+/\\1[redacted]/g" \
    -e "s/(sshpass +-p *)[^ ]+/\\1[redacted]/g"
}

record() { # status, text
  dir=$(field scratchpad_dir | sed 's/\\\\/\//g')
  [ -n "$dir" ] && [ -d "$dir" ] || return 0
  id=$(field agent_id)
  printf '%s\t%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "${agent#engineering-team:}" "${id:-main}" "$1" "$2" \
    >> "$dir/engineering-team-evidence.log"
}

event=$(field hook_event_name)
agent=$(field agent_type)

case "$event" in
  PostToolUse|PostToolUseFailure)
    status=ok
    [ "$event" = PostToolUseFailure ] && status=FAILED
    # Also covers a command that was moved to the background when it timed out.
    case "$input" in *'"run_in_background":true'* | *'"backgroundTaskId":"'*) status=started ;; esac
    command=$(field command | redact)
    short=$(printf '%s' "$command" | cut -c1-600)
    [ "$short" = "$command" ] || short="$short ...[cut]"
    record "$status" "$short"
    ;;
  SubagentStop)
    message=$(field last_assistant_message)
    [ -n "$message" ] || exit 0
    # Looks for the content, not the exact heading.
    lacks() { ! printf '%s' "$message" | grep -Eqi "$1"; }
    missing=""
    find_missing() {
      missing=""
      lacks 'status|result|outcome' && missing="$missing, Status"
      lacks 'check|tests? run|verif' && missing="$missing, Checks run"
      lacks 'remaining|issue|unverified|not done|limitation' && missing="$missing, Remaining issues"
      missing=${missing#, }
    }
    find_missing
    if [ -n "$missing" ]; then
      # A short last message is fine when this agent already gave a full report.
      transcript=$(field agent_transcript_path | sed 's/\\\\/\//g')
      if [ -f "$transcript" ]; then
        message=$(grep '"type":"assistant"' "$transcript")
        latest=$missing
        find_missing
        [ -n "$missing" ] && missing=$latest
      fi
    fi
    [ -n "$missing" ] || exit 0
    case "$input" in
      *'"stop_hook_active":true'*) record INCOMPLETE "report still lacks: $missing" ;;
      *) printf '{"decision":"block","reason":"Your handoff report lacks: %s. Send the complete report using the handoff-report template from the engineering-standards skill. Report only checks you actually ran; write \\"none\\" where that is true."}\n' "$missing" ;;
    esac
    ;;
esac
exit 0
