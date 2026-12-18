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

Model IDs are for the Anthropic API. On Bedrock, Vertex or Foundry use that
provider's model IDs. Update the IDs when new model generations ship.
