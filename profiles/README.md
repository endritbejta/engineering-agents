# Model profiles

A profile changes which model each tier alias (`opus`, `sonnet`, `haiku`)
means for one launch, so the whole team shifts without editing any agent.
Load one with the launcher:

    scripts/team.sh --profile economy
    scripts/team.ps1 -ModelProfile economy

Format: one `KEY=VALUE` per line; `#` starts a comment. For safety the
launcher accepts only these keys:

| Key | Effect |
|---|---|
| `ANTHROPIC_DEFAULT_OPUS_MODEL` / `_SONNET_MODEL` / `_HAIKU_MODEL` / `_FABLE_MODEL` | Model behind each alias, for every agent that uses it |
| `CLAUDE_CODE_SUBAGENT_MODEL` | Model for subagents that set no model (built-ins) |
| `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` | With the above, every subagent uses that model, ignoring agent defaults and the lead's choices |
| `CLAUDE_CODE_SUBAGENT_EFFORT` | Effort for subagents that set none |
| `CLAUDE_CODE_EFFORT_LEVEL` | Effort for **every** agent, overriding all defaults - use sparingly |

Why environment variables and not a settings file: tested with Claude Code
2.1.352, `env` in `--settings` or `settings.json` does not change the model
behind an agent's alias; only real environment variables do. See ADR-0005.

## Always the latest version

Write a tier name (`opus`, `sonnet`, `haiku`, `fable`) as the model, not a
version:

    ANTHROPIC_DEFAULT_OPUS_MODEL=sonnet

At launch the launcher asks Claude Code which model that tier currently means
and uses it, so profiles need no edits when new models ship. The lookup takes
about a second per tier and makes no API call. What counts as "current" depends
on your Claude Code version and provider, so keep Claude Code up to date.

To pin a version on purpose, write a full model ID instead.

Without a profile nothing needs configuring: the agents name tiers too, and
Claude Code picks the current model for each.
