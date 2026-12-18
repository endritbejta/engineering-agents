# ADR-0004: Five-agent roster, split by role and permissions

- Status: accepted
- Date: 2026-12-18

## Context
Candidate roles: technical lead, frontend, backend, code reviewer, QA,
security, database, DevOps, explorer, architect. Each agent adds prompt
maintenance and a chance of overlapping ownership.

## Decision
An agent exists only when it needs a different role, different tool
permissions or a different default model. The roster is `technical-lead`,
`explorer`, `software-engineer`, `code-reviewer`, `qa-engineer`.
Specialists cannot delegate (`Agent` disallowed or not in their tools), so
delegation is one level deep and enforced by configuration.

## Options considered
1. **Five agents by role and permission** - distinct ownership; domain
   knowledge shared through `domains.md`; parallel engineers cover full-stack work.
2. **Ten agents by domain** - prompts that differ only by a checklist,
   overlapping ownership (who owns an API change touching DB and UI?), and
   more to maintain.
3. **Lead plus built-in agents only** - no read-only reviewer, and the
   built-in Explore runs on the caller's (expensive) model.

## Consequences
Security reviews are a brief to `code-reviewer`; database and infrastructure
work is done by `software-engineer` under the approval rules. Add a
dedicated agent when a project needs sustained specialised work with its
own procedures, not before.
