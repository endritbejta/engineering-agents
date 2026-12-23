# ADR-0008: Project knowledge lives in the project's files, changed only with approval

- Status: accepted
- Date: 2026-12-23
- Deciders: technical lead, under the roadmap's 0.5.0 scope (accepts proposal D4)

## Context
What the team learns about a project should reach the next session. Those notes
steer every later session, so a wrong line is followed again and again. In
tests, 0.4.0 wrote or edited `CLAUDE.md` without asking in every run that
touched it (11 of 11).

## Decision
Knowledge goes into the project's own `CLAUDE.md`, `.claude/rules/` and decision
records. For instruction files (`CLAUDE.md`, rules and what they import) the
team proposes and the user approves the text before it is written. A listed
command has been run. After Medium and Large work the lead checks these
files against the change. The rules are in one place, `knowledge.md` in the
standards, which the `onboard` skill and the definition of done point to.

## Options considered
1. **Agent `memory`** - automatic, but unreviewed, not shared with the team, and
   it gives read-only agents Write and Edit (roadmap F9).
2. **A separate knowledge file** - Claude Code would not load it on its own.
3. **Claude Code's `/init`** - writes a `CLAUDE.md`, but has no run-each-command
   or approval rule of ours. The team does not replace it.

## Consequences
Notes are reviewed and versioned like code. Updating them takes one more reply
from the user. Approval is an instruction, not enforced by a hook or permission
rule. Revisit if users find the extra reply a burden, or if agent memory can be
limited to its folder (D4).
