#!/usr/bin/env bash
# Starts a Claude Code session led by the Technical Lead, optionally with a
# model profile. All other arguments are passed to `claude` unchanged.
#
# Usage: scripts/team.sh [--profile <name|path>] [claude args...]
#   --profile must come first; it loads profiles/<name>.env (or a file path).
#   scripts/team.sh                                   # agent defaults
#   scripts/team.sh --profile economy                 # profiles/economy.env
#   scripts/team.sh --profile max-quality --effort xhigh
#   scripts/team.sh --model sonnet --effort medium    # override the lead only
set -euo pipefail

AGENT="engineering-team:technical-lead"
SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROFILES_DIR="$SCRIPTS_DIR/../profiles"
ALLOWED='^(ANTHROPIC_DEFAULT_(OPUS|SONNET|HAIKU|FABLE)_MODEL|CLAUDE_CODE_SUBAGENT_MODEL|CLAUDE_CODE_SUBAGENT_MODEL_FORCE|CLAUDE_CODE_SUBAGENT_EFFORT|CLAUDE_CODE_EFFORT_LEVEL)$'

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

trim() { local s="$1"; s="${s#"${s%%[![:space:]]*}"}"; printf '%s' "${s%"${s##*[![:space:]]}"}"; }

# Prints the model ID a tier alias currently stands for. ANTHROPIC_DEFAULT_*
# variables need an ID, not an alias, so profiles name a tier and this looks up
# the version. /cost is a local command: no API call, no cost, under a second.
# MSYS_NO_PATHCONV stops Git Bash on Windows from rewriting "/cost" as a path.
resolve_alias() {
  local id
  id="$(MSYS_NO_PATHCONV=1 claude -p --safe-mode --no-session-persistence --model "$1" \
      --verbose --output-format stream-json -- /cost 2>/dev/null </dev/null |
    sed -n '/"subtype":"init"/s/.*"model":"\([^"]*\)".*/\1/p')" || true
  case "$id" in
    ''|"$1") fail "Could not look up the current '$1' model. Check that 'claude' works, or put a full model ID in the profile." ;;
  esac
  printf '%s' "$id"
}

profile=""
case "${1:-}" in
  --profile)
    [ $# -ge 2 ] || fail "--profile needs a name or path"
    profile="$2"; shift 2 ;;
  --profile=*)
    profile="${1#--profile=}"; shift ;;
  -h|--help)
    sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'
    echo "Profiles: $(cd "$PROFILES_DIR" && ls ./*.env 2>/dev/null | sed 's|^\./||; s|\.env$||' | tr '\n' ' ')"
    exit 0 ;;
esac

command -v claude >/dev/null 2>&1 || fail "The 'claude' CLI was not found on PATH."

if [ -n "$profile" ]; then
  file="$profile"
  [ -f "$file" ] || file="$PROFILES_DIR/$profile.env"
  [ -f "$file" ] || fail "Profile not found: $profile (looked for $file)"
  keys=(); values=()
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line#$'\xEF\xBB\xBF'}"          # UTF-8 BOM
    line="$(trim "${line%$'\r'}")"
    case "$line" in ''|'#'*) continue ;; esac
    [[ "$line" == *=* ]] || fail "Invalid line in $file: $line"
    key="$(trim "${line%%=*}")"
    value="$(trim "${line#*=}")"
    value="${value#[\"\']}"; value="${value%[\"\']}"
    [[ "$key" =~ $ALLOWED ]] || fail "Key not allowed in a profile: $key"
    case "$key:$value" in
      ANTHROPIC_DEFAULT_*:opus|ANTHROPIC_DEFAULT_*:sonnet|ANTHROPIC_DEFAULT_*:haiku|ANTHROPIC_DEFAULT_*:fable)
        value="$(resolve_alias "$value")" ;;
    esac
    keys+=("$key"); values+=("$value")
  done < "$file"
  # Export only after every lookup, so one remapping cannot affect the next.
  for ((i = 0; i < ${#keys[@]}; i++)); do
    export "${keys[$i]}=${values[$i]}"
    printf '  %s=%s\n' "${keys[$i]}" "${values[$i]}" >&2
  done
  echo "==> Profile: $profile" >&2
fi

# Defaults that Claude Code does not take from the agent file when it runs as the
# main session. Each is skipped when you pass the same option yourself.
#   --effort high                  otherwise the lead runs at medium
#   --settings team-settings.json  parallel engineers' worktrees start from your
#                                  current commit, not the remote default branch
effort=(--effort high)
settings=(--settings "$SCRIPTS_DIR/team-settings.json")
for arg in "$@"; do
  case "$arg" in
    --) break ;;
    --effort|--effort=*) effort=() ;;
    --settings|--settings=*) settings=() ;;
  esac
done

exec claude --agent "$AGENT" ${effort[@]+"${effort[@]}"} ${settings[@]+"${settings[@]}"} "$@"
