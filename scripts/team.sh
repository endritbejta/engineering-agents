#!/usr/bin/env bash
# Starts a Claude Code session led by the Technical Lead, optionally with a
# model profile. All other arguments are passed to `claude` unchanged.
#
# Usage: scripts/team.sh [--profile <name|path>] [claude args...]
#   --profile must come first; it loads profiles/<name>.env (or a file path).
#   scripts/team.sh                                   # agent defaults
#   scripts/team.sh --profile economy                 # profiles/economy.env
#   scripts/team.sh --profile max-quality --effort xhigh
#   scripts/team.sh --model sonnet --effort high      # override the lead only
set -euo pipefail

AGENT="engineering-team:technical-lead"
PROFILES_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../profiles" && pwd)"
ALLOWED='^(ANTHROPIC_DEFAULT_(OPUS|SONNET|HAIKU|FABLE)_MODEL|CLAUDE_CODE_SUBAGENT_MODEL|CLAUDE_CODE_SUBAGENT_MODEL_FORCE|CLAUDE_CODE_SUBAGENT_EFFORT|CLAUDE_CODE_EFFORT_LEVEL)$'

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

trim() { local s="$1"; s="${s#"${s%%[![:space:]]*}"}"; printf '%s' "${s%"${s##*[![:space:]]}"}"; }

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
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line#$'\xEF\xBB\xBF'}"          # UTF-8 BOM
    line="$(trim "${line%$'\r'}")"
    case "$line" in ''|'#'*) continue ;; esac
    [[ "$line" == *=* ]] || fail "Invalid line in $file: $line"
    key="$(trim "${line%%=*}")"
    value="$(trim "${line#*=}")"
    value="${value#[\"\']}"; value="${value%[\"\']}"
    [[ "$key" =~ $ALLOWED ]] || fail "Key not allowed in a profile: $key"
    export "$key=$value"
    printf '  %s=%s\n' "$key" "$value" >&2
  done < "$file"
  echo "==> Profile: $profile" >&2
fi

exec claude --agent "$AGENT" "$@"
