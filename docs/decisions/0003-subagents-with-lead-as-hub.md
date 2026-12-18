# ADR-0003: Subagent delegation with the Technical Lead as the hub

- Status: accepted
- Date: 2026-12-18

## Context
Specialists must coordinate without conflicting file changes or duplicated
responsibility. Claude Code offers subagents (stable, nestable) and agent
teams (experimental, disabled by default).

## Decision
Use subagents. The Technical Lead is the single hub: it delegates with
structured briefs, partitions file ownership (or uses worktree isolation for
parallel implementers), reviews results and integrates. Specialists report
to the lead and do not coordinate with each other directly.

## Options considered
1. **Subagents, hub-and-spoke** - stable, clear ownership, predictable context.
2. **Agent teams** - peer messaging and shared task lists, but experimental,
   no nested teams, limited resumption.
3. **Peer-to-peer specialists** - unclear ownership, conflicting edits.

## Consequences
The lead's context is the integration point, so briefs and reports must be
concise. Revisit agent teams once they are stable.
