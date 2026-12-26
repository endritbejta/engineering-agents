#!/usr/bin/env bash
# Runs both launchers against a stand-in for `claude`. No model, no cost.
# team.ps1 is skipped when pwsh is not installed, except in CI.
set -euo pipefail
cd "$(dirname "$0")/.."
stub="$(mktemp -d)"; trap 'rm -rf "$stub"' EXIT
cat > "$stub/claude" <<'STUB'
#!/usr/bin/env bash
# Alias lookup: answer like `claude -p --model <alias> ... /cost`.
if [[ " $* " == *" /cost "* ]]; then
  while [ "$1" != "--model" ]; do shift; done
  echo "{\"type\":\"system\",\"subtype\":\"init\",\"model\":\"claude-$2-latest\"}"
  exit 0
fi
args="$*"
echo "args=${args//$TEAM_SETTINGS/TEAM} opus=${ANTHROPIC_DEFAULT_OPUS_MODEL:-} sonnet=${ANTHROPIC_DEFAULT_SONNET_MODEL:-} haiku=${ANTHROPIC_DEFAULT_HAIKU_MODEL:-}${CLAUDE_CODE_SUBAGENT_EFFORT:+ effort=$CLAUDE_CODE_SUBAGENT_EFFORT}"
STUB
chmod +x "$stub/claude"
export PATH="$stub:$PATH" TEAM_SETTINGS="$PWD/scripts/team-settings.json"
lead="--agent engineering-team:technical-lead"
high="--effort high"; tree="--settings TEAM"; none="opus= sonnet= haiku="

check() { # name, wanted, profile or "", other arguments
  local name="$1" want="$2" profile="$3" got; shift 3
  got="$(scripts/team.sh ${profile:+--profile "$profile"} "$@" 2>/dev/null)"
  [ "$got" = "$want" ] || { printf 'FAIL sh %s\n want: %s\n got:  %s\n' "$name" "$want" "$got"; exit 1; }
  echo "ok sh $name"
  if command -v pwsh >/dev/null || [ -n "${CI:-}" ]; then
    got="$(pwsh -NoProfile -File scripts/team.ps1 ${profile:+-ModelProfile "$profile"} "$@" 2>/dev/null)"
    [ "$got" = "$want" ] || { printf 'FAIL ps %s\n want: %s\n got:  %s\n' "$name" "$want" "$got"; exit 1; }
    echo "ok ps $name"
  fi
}
check "defaults"         "args=$lead $high $tree $none" ""
check "max-quality"      "args=$lead $high $tree opus= sonnet=claude-opus-latest haiku=claude-sonnet-latest" max-quality
check "economy"          "args=$lead $high $tree opus=claude-sonnet-latest sonnet= haiku=" economy
check "balanced"         "args=$lead $high $tree opus=claude-opus-latest sonnet=claude-sonnet-latest haiku=claude-haiku-latest" balanced
check "custom by path"   "args=$lead $high $tree opus= sonnet= haiku=claude-sonnet-latest effort=low" profiles/custom.env.example
check "own effort"       "args=$lead $tree --model sonnet --effort low $none" "" --model sonnet --effort low
check "own settings"     "args=$lead $high --settings mine.json $none" "" --settings mine.json
check "option in prompt" "args=$lead $high $tree -p -- explain --effort $none" "" -p -- explain --effort
