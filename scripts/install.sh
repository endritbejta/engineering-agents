#!/usr/bin/env bash
# Installs, updates, checks or removes the engineering-team Claude Code plugin.
# macOS/Linux counterpart of install.ps1; same actions and behavior.
#
# Usage: scripts/install.sh [install|update|status|uninstall] [--source <src>] [--scope user|project|local]
#
# A thin, idempotent wrapper around the official `claude plugin` CLI. It never
# edits settings.json by hand, so unrelated Claude Code configuration is untouched.
set -euo pipefail

MARKETPLACE="engineering-agents"
PLUGIN="engineering-team"
PLUGIN_ID="$PLUGIN@$MARKETPLACE"

action="install"
source="endritbejta/engineering-agents"
scope="user"

usage() { sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; }
step() { printf '==> %s\n' "$*"; }
fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

while [ $# -gt 0 ]; do
  case "$1" in
    install|update|status|uninstall) action="$1" ;;
    --source) [ $# -ge 2 ] || fail "--source needs a value"; source="$2"; shift ;;
    --scope)
      [ $# -ge 2 ] || fail "--scope needs a value"
      case "$2" in user|project|local) scope="$2" ;; *) fail "invalid scope: $2" ;; esac
      shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage; fail "unknown argument: $1" ;;
  esac
  shift
done

run_claude() {
  local out
  if ! out="$(claude "$@" 2>&1)"; then
    fail "claude $* failed:
$out"
  fi
  printf '%s' "$out"
}

marketplace_added() {
  run_claude plugin marketplace list --json | grep -Eq "\"name\": *\"$MARKETPLACE\""
}

# Prints this plugin's JSON object from `claude plugin list --json`, compacted
# to one line (entries are flat objects), or nothing if it is not installed.
plugin_entry() {
  run_claude plugin list --json | tr -d '\n\r\t ' |
    grep -o "{[^{}]*\"id\":\"$PLUGIN_ID\"[^{}]*}" || true
}

plugin_installed() { [ -n "$(plugin_entry)" ]; }

json_field() { printf '%s' "$1" | sed -n "s/.*\"$2\":\"\{0,1\}\([^\",]*\)\"\{0,1\}.*/\1/p"; }

show_status() {
  local entry version scope_ enabled
  entry="$(plugin_entry)"
  if [ -z "$entry" ]; then echo "$PLUGIN_ID is not installed."; return 1; fi
  version="$(json_field "$entry" version)"
  scope_="$(json_field "$entry" scope)"
  enabled="$(json_field "$entry" enabled)"
  echo "$PLUGIN_ID $version installed (scope: $scope_, enabled: $enabled)"
  [ "$enabled" = "true" ]
}

command -v claude >/dev/null 2>&1 ||
  fail "The 'claude' CLI was not found on PATH. Install Claude Code first: https://code.claude.com/docs/en/setup"
step "Using $(run_claude --version)"

case "$action" in
  status)
    show_status
    ;;
  uninstall)
    if plugin_installed; then step "Uninstalling $PLUGIN_ID"; run_claude plugin uninstall "$PLUGIN_ID" >/dev/null; fi
    if marketplace_added; then step "Removing marketplace $MARKETPLACE"; run_claude plugin marketplace remove "$MARKETPLACE" >/dev/null; fi
    echo "Removed. Other Claude Code configuration was not changed."
    ;;
  install|update)
    if marketplace_added; then
      step "Refreshing marketplace $MARKETPLACE"
      run_claude plugin marketplace update "$MARKETPLACE" >/dev/null
    elif [ "$action" = update ]; then
      fail "Marketplace $MARKETPLACE is not added. Run 'install' first."
    else
      step "Adding marketplace from $source"
      run_claude plugin marketplace add "$source" >/dev/null
    fi

    if plugin_installed; then
      step "Updating $PLUGIN_ID"
      run_claude plugin update "$PLUGIN_ID" >/dev/null
    elif [ "$action" = update ]; then
      fail "$PLUGIN_ID is not installed. Run 'install' first."
    else
      step "Installing $PLUGIN_ID (scope: $scope)"
      run_claude plugin install "$PLUGIN_ID" --scope "$scope" >/dev/null
    fi

    step "Validating installation"
    show_status || fail "$PLUGIN_ID is not installed and enabled after $action."
    echo
    echo "Done. Restart Claude Code (or run /reload-plugins) to load the changes."
    echo "Start a session led by the Technical Lead with: claude --agent $PLUGIN:technical-lead (or scripts/team.sh --profile <name>)"
    ;;
esac
