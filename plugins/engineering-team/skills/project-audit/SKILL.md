---
name: project-audit
description: Read-only audit of a repository - architecture, code quality, tests, security, dependencies, operations and technical debt - producing a prioritized findings report. Use when onboarding to a new codebase or asked to assess project health.
argument-hint: "[focus area, optional]"
---

# Project audit workflow

Focus (optional): $ARGUMENTS

This workflow is **read-only**. Do not modify files, install dependencies or
run commands with side effects. Running existing tests and linters is allowed
if they are side-effect free.

## 1. Map the project

- Purpose, stack, languages, frameworks and versions (from manifests and lockfiles).
- Architecture: main modules, boundaries, data flow, data stores, external
  services, deployment model (from code, CI config and infrastructure files).
- Conventions: structure, naming, error handling, testing style, documentation.

Explore independent areas in parallel with `explorer` agents (at most three
at a time, per team.md), giving each a distinct area so nothing is explored twice.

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
