# ADR-0001: Distribute the team as a Claude Code plugin marketplace

- Status: accepted
- Date: 2026-12-18

## Context
The team must be reused across many repositories and machines (Windows now,
macOS later), updated safely, versioned, and never overwrite unrelated
Claude Code configuration.

## Decision
The repository is a plugin marketplace (`.claude-plugin/marketplace.json`)
containing one plugin, `engineering-team`, under `plugins/`. Installation and
updates go through the official `claude plugin` CLI; the scripts in
`scripts/` only wrap it.

## Options considered
1. **Plugin marketplace** - versioned installs, clean update and uninstall,
   user/project/local scopes, auto-update support, CLI edits only its own
   settings keys. Cost: names are namespaced (`engineering-team:...`).
2. **Copy files into `~/.claude/`** - simple, but no versions, manual merges,
   drift between machines, uninstall by hand.
3. **Submodules or symlinks per project** - per-repo setup, Windows symlink friction.

## Consequences
Every release bumps `version` in `plugin.json`. New agents and skills are
added inside the plugin and reach machines on the next update. A CLAUDE.md
cannot be shipped (plugins do not load one), so shared instructions are skills.
