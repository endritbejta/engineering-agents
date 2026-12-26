# ADR-0010: Keep the team as it is where measurements show no gain

- Status: accepted
- Date: 2026-12-26
- Deciders: technical lead, under the roadmap's 0.7.0 scope

## Context
0.7.0 planned risk-based checks, a split review for sensitive changes, routing
from data and a project configuration file. Each had to show a measurable gain
over 0.6.0 before it shipped. The measurements are in the
[0.7.0 record](../ROADMAP.md#070-record).

## Decision
1. **No table of checks by risk.** 0.6.0 already ran the project's own checks
   for permission, page and database changes, and for permission and database
   changes also when only a document named them.
2. **One reviewer.** A single reviewer found every seeded bug, so three focused
   reviewers and a checking pass had no room to find more.
3. **No changed model or effort defaults.** Every cheaper setting also found
   almost everything, so the sets cannot tell a safe saving from an unsafe one.
   The cost of a missed security bug is higher than the saving.
4. **No configuration file.** `CLAUDE.md`, permission rules and profiles already
   hold check commands, protected files and models ([team.md](../team.md#project-settings)).

## Options considered
- **Ship the roadmap items anyway** - more text in every prompt and more agents
  per review, with no result to show for them.
- **Lower the review of sensitive changes to Sonnet** - about two thirds cheaper
  on the seeded set. Revisit with a set on which Opus misses something; until then
  `--profile economy` offers it to those who choose it.

## Consequences
Ordinary work costs and behaves as in 0.6.0. The review and engineer
comparisons are in `evals/` and can be repeated when models change.
