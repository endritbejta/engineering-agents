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

# Best effort: hides values that look like secrets. Double quotes are still
# escaped here (\"). A quoted value is hidden up to its closing quote, an
# unquoted one up to the next space or shell separator.
redact() {
  name='[A-Za-z0-9_-]*([Tt][Oo][Kk][Ee][Nn]|[Ss][Ee][Cc][Rr][Ee][Tt]|[Pp][Aa][Ss][Ss][Ww][Oo]?[Rr]?[Dd]|[Aa][Pp][Ii][_-]?[Kk][Ee][Yy]|[Aa][Cc][Cc][Ee][Ss][Ss][_-]?[Kk][Ee][Yy]|[Pp][Rr][Ii][Vv][Aa][Tt][Ee][_-]?[Kk][Ee][Yy]|[Cc][Rr][Ee][Dd][Ee][Nn][Tt][Ii][Aa][Ll])[A-Za-z0-9_-]*'
  assign="($name(\\\\?[\"'])?[=:] *)" # NAME=value, "name": "value"
  flag="(--?$name +)"                 # --name value
  bare="[^] \"'\\\\;|&[][^ \"'\\\\;|&]*"
  LC_ALL=C sed -E \
    -e 's#(://[^/:@ ]*:)[^@ ]+@#\1[redacted]@#g' \
    -e 's/([Bb][Ee][Aa][Rr][Ee][Rr]|[Bb][Aa][Ss][Ii][Cc]) +[A-Za-z0-9._~+\/=-]{8,}/\1 [redacted]/g' \
    -e 's/(gh[pousr]_|github_pat_|glpat-|sk-|xox[a-z]-|AKIA|ASIA|eyJ)[A-Za-z0-9_.-]{8,}/[redacted]/g' \
    -e "s/$assign\\\\\"[^\"]*\"/\\1[redacted]/g" -e "s/$assign'[^']*'/\\1[redacted]/g" -e "s/$assign$bare/\\1[redacted]/g" \
    -e "s/$flag\\\\\"[^\"]*\"/\\1[redacted]/g" -e "s/$flag'[^']*'/\\1[redacted]/g" -e "s/$flag$bare/\\1[redacted]/g" \
    -e "s/(-u +(\\\\?[\"'])?[^ :\"'\\\\]+:)[^ \"'\\\\;|&]+/\\1[redacted]/g"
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
    case "$input" in *'"run_in_background":true'*) status=started ;; esac
    record "$status" "$(field command | redact | cut -c1-400)"
    ;;
  SubagentStop)
    message=$(field last_assistant_message)
    [ -n "$message" ] || exit 0
    lacks() { ! printf '%s' "$message" | grep -qi "$1"; }
    missing=""
    find_missing() {
      missing=""
      for section in "Status" "Checks run" "Remaining issues"; do
        lacks "$section" && missing="$missing, $section"
      done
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
