---
name: project-audit
description: Read-only audit of a repository, producing a prioritized findings report. Quick by default (serious security and correctness problems); "full" adds architecture, code quality, tests, dependencies, operations and technical debt. Use when asked to audit a codebase or assess project health.
argument-hint: "[quick|full] [focus area, optional]"
---

# Project audit workflow

Request: $ARGUMENTS

## Which form

| Form | When | Looks for | Rough cost at list price |
|---|---|---|---|
| **Quick** | Default | Serious problems only | $0.25 to $0.65 |
| **Full** | The request says `full`, or asks for a thorough or complete audit | Everything below | $0.40 (a few files) to $3 or $4 (a large project) |

Any other words in the request are the focus area. Start your report by naming
the form that ran, and after a quick one, how to run the full one:
`/engineering-team:project-audit full`.

Both forms are **read-only**. Do not modify files, install dependencies or run
commands with side effects. Running existing tests and linters is allowed if they
are side-effect free.

## Quick form

One reviewer does the work, on a cheaper model. Do not load other skills, explore
the code yourself or start other agents.

1. Start one `engineering-team:code-reviewer` with `model: "sonnet"` and
   `effort: "medium"`, with this brief, plus the focus area if there is one:

   > Quick read-only audit of this repository, security focus. Find only critical
   > and high problems: committed secrets; injection; missing or wrong
   > authentication and authorization; unsafe file, path or network handling;
   > ways to lose or corrupt data; money or permission logic that is wrong; CI
   > that does not run the tests. List the files first, then read the entry
   > points and what handles input, identity, money and stored data; search the
   > rest instead of reading it. Run the project's test command once if it has
   > no side effects. Never print a secret's value. Report at most 10 findings,
   > each with `path:line`, what can happen and the fix, in under 60 lines, then
   > what you did not read. Report with the handoff report in the standards.

2. Confirm the critical findings with one Read of each cited place (`offset` and
   `limit`), all in the same turn. Read, search and run nothing else: re-doing
   the review is what makes an audit expensive.
3. Report: the findings ranked, each with `path:line`, impact and fix; then **Not
   checked**: architecture, code quality, test coverage, dependency versions and
   licences, performance, accessibility, documentation, operations beyond CI, and
   the files the reviewer did not read. A clean quick audit does not mean the
   project is healthy.

## Full form

Sections 1 to 3.

## 1. Map the project

- Purpose, stack, languages, frameworks and versions (from manifests and lockfiles).
- Architecture: main modules, boundaries, data flow, data stores, external
  services, deployment model (from code, CI config and infrastructure files).
- Conventions: structure, naming, error handling, testing style, documentation.

Explore independent areas in parallel with `explorer` agents (at most three
at a time, per the team skill), giving each a distinct area so nothing is explored twice.

## 2. Assess

| Area | Look for |
|------|----------|
| Architecture | Coupling, unclear boundaries, duplicated responsibilities, inconsistent patterns |
| Code quality | Complexity hotspots, dead code, duplication, inconsistent error handling |
| Tests | What exists, what runs in CI, untested critical paths, flaky or skipped tests |
| Security | The security-baseline checklist; committed secrets; vulnerable dependencies |
| Domains | The domains.md checklists that apply: API consistency, data integrity, accessibility, infrastructure |
| Dependencies | Outdated or abandoned packages, unused dependencies, licence concerns |
| Operations | Build reproducibility, CI health, logging, monitoring, configuration handling |
| Documentation | Setup instructions, architecture notes, decision records |

## 3. Report

Produce a report with:

1. A short summary of the project and its overall health.
2. Findings ranked by severity (critical, high, medium, low). Each finding
   has evidence (`path:line` or command output), impact, and a recommended action.
3. Strengths worth preserving.
4. A recommended, ordered improvement plan: quick wins first, then larger items.

Distinguish verified findings from suspicions that need confirmation.
