# ADR-0005: Layered model and effort configuration

- Status: accepted
- Date: 2026-12-18

## Context
Roles need different models and effort; the lead should escalate per task;
the whole team should be switchable per launch without editing agents or
duplicating them per model.

Verified facts (docs and tests on Claude Code 2.1.352):
- Agent frontmatter supports `model` (alias, full ID or `inherit`) and `effort`.
- The Agent tool accepts per-call `model` (alias only) and `effort`, which
  override the frontmatter.
- There is no settings key for one agent's model or effort.
- `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU}_MODEL` set as **process environment
  variables** remap aliases for the main agent and subagents. Set through
  `env` in `--settings` or `settings.json`, they had no effect on agent
  aliases in our tests.

## Decision
1. Defaults: each agent sets `model` (an alias) and `effort` in frontmatter.
2. Per task: the lead overrides with the Agent tool's `model`/`effort`,
   following the routing and escalation rules in `team.md`.
3. Profiles: `.env` files of allowed keys, loaded by `scripts/team.sh` /
   `scripts/team.ps1`, which then start the lead. The main session can also
   be overridden with `--model` / `--effort`.

## Options considered
1. **Layered (chosen)** - uses only supported mechanisms; one place per concern.
2. **Settings-file profiles via `--settings`** - proposed first; rejected
   after testing showed `env` there does not remap agent aliases.
3. **Generating `--agents` JSON per profile** - duplicates every prompt at
   launch and the file form works only in print mode.
4. **Agent variants per model** (`reviewer-opus`) - duplication.

## Consequences
Profiles change whole tiers, not single agents. Effort is
not shown in normal output (see the 0.3.0 update below for how to check it).

## Update 2026-12-23: profiles name tiers, not versions
Profiles first held full model IDs and went stale when Opus 5.6 shipped.
`ANTHROPIC_DEFAULT_*_MODEL` rejects an alias as its value (tested on 2.1.357:
`model_not_found`), so the launcher resolves the tier name to the current ID
at start. It reads the model from the init message of
`claude -p --model <tier> ... /cost`, a local command that makes no API call.
If a future Claude Code changes that output, the launcher stops with an error;
a full model ID in the profile still works.

## Update 2026-12-23 (0.3.0): the lead's effort
Hook input shows the model and effort in use. It showed that specialists get
their configured effort, but a main session ignores the lead's `effort: high` and
runs at medium. The launchers therefore pass `--effort high` unless you set one.
