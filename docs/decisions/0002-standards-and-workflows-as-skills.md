# ADR-0002: Standards, workflows and templates are skills

- Status: accepted
- Date: 2026-12-18

## Context
All agents must share one set of engineering standards without copying them,
and workflows and templates must be available in every project the team works in.

## Decision
- `engineering-standards` is a skill holding all shared rules as supporting
  files plus the templates. It is the single source of truth.
- Each workflow (feature development, bug investigation, project audit) is
  its own skill, invocable by the user and loadable by Claude.
- Agents preload `engineering-standards` via the `skills:` frontmatter field
  (subagent mode) and load it with the Skill tool when run as the main agent.
- Agent prompts describe a role and judgment, never restate rules.

## Options considered
1. **Skills** - distributable by plugins, loaded on demand, preloadable into agents.
2. **Plain Markdown folders** - not loaded by anything; paths differ per machine.
3. **Rules copied into each agent prompt** - duplication and drift.

## Consequences
Changing a standard is one edit. Standards cost context only when loaded.
Preloading behaves differently in main-agent mode, which the agent prompt handles.
