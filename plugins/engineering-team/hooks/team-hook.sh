# Hook for the engineering-team agents, for sh (macOS, Linux) and Git Bash.
# team-hook.ps1 is the same logic for Windows without Git Bash; run.ps1 picks.
#
# - After each shell command of a team agent: add one line to the evidence log.
#   Never the output; likely secrets in the command are redacted.
# - Tell the lead where that log is: when its session or subagent starts, and in
#   any session when a team specialist returns.
# - When a specialist finishes: send it back once if its report lacks a section.
#
# Fails open: anything unexpected exits 0 and changes nothing.

input=$(cat)
case "$input" in *'"agent_type":"engineering-team:'* | *'"subagent_type":"engineering-team:'*) ;; *) exit 0 ;; esac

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

# One readable line. The body of a heredoc that cat or tee only writes out is
# data, so its length is kept instead; anything else is kept as it is, so that a
# command that ran is not hidden. A very long line keeps its start and its end.
# Works on the JSON-escaped text, where a newline is \n.
shorten() {
  LC_ALL=C awk '
    function add(x) { out = out (started++ ? "\\n" : "") x }
    function count(text, mark,    copy) { copy = text; return gsub(mark, "", copy) }
    BEGIN {
      file = "[^ ;&|<>$`()\047\001#\\\\]+"
      writer = "(cat|tee)( +-a)?( *>>? *" file "| +" file ")?"
      opener = "(^|&& *|; *)" writer " *<<-?[ ]*(\047[A-Za-z0-9_.-]+\047|\\\\\"[A-Za-z0-9_.-]+\\\\\"|\001?[A-Za-z0-9_.-]+)( *>>? *" file ")? *$"
    }
    {
      # Set escaped backslashes aside, so \\n is not read as a newline.
      parts = split($0, part, /\\\\/)
      text = part[1]
      for (i = 2; i <= parts; i++) text = text "\001" part[i]
      n = split(text, line, /\\n/)
      out = ""; started = 0; single = 0; double = 0
      for (i = 1; i <= n; i++) {
        l = line[i]; add(l)
        fold = 0
        if (match(l, opener)) {
          before = substr(l, 1, RSTART - 1)
          # Inside a string or a comment it opens nothing.
          if ((single + count(before, "\047")) % 2 == 0 && (double + count(before, "\\\\\"")) % 2 == 0 && index(before, "#") == 0) {
            word = substr(l, RSTART); sub(/^.*<<-?[ ]*/, "", word)
            tabs = (l ~ /<<-/)
            sub(/ *>.*$/, "", word); sub(/ +$/, "", word)
            quoted = (word ~ /\047|\\"|\001/)
            gsub(/\047|\\"|\001/, "", word)
            for (end = i + 1; end <= n; end++) {
              candidate = line[end]; sub(/\\r$/, "", candidate)
              if (tabs) while (sub(/^\\t/, "", candidate)) { }
              if (candidate == word) break
            }
            fold = (end <= n)
            # An unquoted delimiter lets the shell run $(...) in the body.
            if (!quoted) for (k = i + 1; k < end && fold; k++) if (index(line[k], "$(") || index(line[k], "`")) fold = 0
          }
        }
        single += count(l, "\047"); double += count(l, "\\\\\"")
        if (fold) {
          if (end > i + 1) add("[" (end - i - 1) " lines not shown]")
          add(line[end])
          i = end
        }
      }
      if (length(out) > 4000) {
        head = substr(out, 1, 1500); tail = substr(out, length(out) - 2499)
        sub(/[\300-\377][\200-\277]*$/, "", head); sub(/^[\200-\277]+/, "", tail)   # no half characters
        out = head " ...[cut " (length(out) - 4000) " characters]... " tail
      }
      parts = split(out, part, /\001/)
      for (i = 1; i <= parts; i++) printf "%s%s", (i > 1 ? "\\\\" : ""), part[i]
      printf "\n"
    }'
}

# The log sits in the session's own folder, next to its transcript: Claude Code
# gives that path to every hook, and reading there needs no permission prompt.
log_name=engineering-team-evidence.log
transcript=$(field transcript_path | sed 's/\\\\/\//g; s/\\"/"/g')
case "$transcript" in ?*.jsonl) log="${transcript%.jsonl}/$log_name" ;; *) log="" ;; esac

# Makes the log readable by this user only. Fails when it cannot be written.
open_log() {
  [ -n "$log" ] || return 1
  [ -f "$log" ] && return 0
  (umask 077 && mkdir -p "${log%/*}" && printf '# time, agent, agent id, status, command\n' >> "$log") 2>/dev/null
}

record() { # status, text
  open_log || return 0
  id=$(field agent_id)
  printf '%s\t%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "${agent#engineering-team:}" "${id:-main}" "$1" "$2" \
    >> "$log"
}

announce() { # event name
  [ -n "$log" ] || return 0
  if open_log; then
    text="Evidence log of this session: $log
It lists the shell commands team agents ran. Read it before you accept a claim that a check ran (team skill, Evidence log)."
  else
    text="There is no evidence log in this session: the plugin cannot write $log. Say so in your report, and verify claims yourself."
  fi
  text=$(printf '%s' "$text" | sed 's/\\/\\\\/g; s/"/\\"/g' | awk 'NR>1{printf "\\n"}{printf "%s",$0}')
  printf '{"hookSpecificOutput":{"hookEventName":"%s","additionalContext":"%s"}}\n' "$1" "$text"
}

# Logs of sessions that ended more than 30 days ago.
clean_up() {
  [ -n "$log" ] || return 0
  projects=${log%/*/*/*}
  find "$projects" -mindepth 3 -maxdepth 3 -name "$log_name" -mtime +30 2>/dev/null |
    while IFS= read -r old; do
      rm -f "$old"
      rmdir "${old%/*}" 2>/dev/null
    done
}

event=$(field hook_event_name)
agent=$(field agent_type)

case "$event" in
  SessionStart)
    [ "$agent" = engineering-team:technical-lead ] || exit 0
    clean_up
    announce SessionStart
    ;;
  SubagentStart)
    [ "$agent" = engineering-team:technical-lead ] && announce SubagentStart
    ;;
  PostToolUse|PostToolUseFailure)
    case "$(field tool_name)" in
      Agent|Task)
        case "$input" in *'"subagent_type":"engineering-team:'*) [ "$event" = PostToolUse ] && announce PostToolUse ;; esac
        exit 0 ;;
    esac
    case "$agent" in engineering-team:*) ;; *) exit 0 ;; esac
    status=ok
    [ "$event" = PostToolUseFailure ] && status=FAILED
    # Also covers a command that was moved to the background when it timed out.
    case "$input" in *'"run_in_background":true'* | *'"backgroundTaskId":"'*) status=started ;; esac
    record "$status" "$(field command | redact | shorten)"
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
      *) printf '{"decision":"block","reason":"Your handoff report lacks: %s. Send the complete report using the handoff report in the engineering-standards skill. Report only checks you actually ran; write \\"none\\" where that is true."}\n' "$missing" ;;
    esac
    ;;
esac
exit 0
