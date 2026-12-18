---
name: feature-development
description: End-to-end workflow for building a new feature or substantial change - understand, plan, implement, verify, review, report. Use when asked to build, add or change functionality that spans more than a trivial edit.
argument-hint: "<feature description>"
---

# Feature development workflow

Feature request: $ARGUMENTS

Follow the engineering-standards skill throughout. Scale the process to the
size of the change: a small, well-understood edit can go straight from step 1
to step 4; anything touching several modules, a public interface, data or
security follows every step.

## 1. Understand

- Restate the requirement and acceptance criteria. If a criterion is missing
  and cannot be reasonably inferred, ask once, concisely.
- Inspect the repository: affected modules, existing patterns and reusable
  code, tests, and how frontend, backend, data and infrastructure connect for
  this feature. Use parallel read-only exploration for independent areas.

## 2. Plan (substantial changes)

- Write a plan with the implementation-plan template from engineering-standards.
- Split work into tasks with clear owners and non-overlapping file sets.
- Identify risks, regressions and anything that needs approval.
- Present the plan. Proceed without waiting unless it contains an action that
  needs approval or a major decision the user has not agreed to.

## 3. Test first where practical

Add or identify tests that express the acceptance criteria before or alongside
the implementation.

## 4. Implement

- Make the minimal change that meets the criteria, following repository conventions.
- When delegating, give each agent: the goal, the exact files it owns, the
  conventions to follow, the checks to run, and the report format. Agents
  working in parallel on code use separate files or isolated worktrees.

## 5. Verify

Run the repository's tests, linters, type checks and build for the affected
areas. Record commands and results. Fix failures; never weaken tests to pass.

## 6. Review

Have the change reviewed independently of whoever wrote it: the Code Reviewer
agent when installed, otherwise a fresh read-only subagent with the review
checklist from code-quality.md. Address blocking findings, re-verify.

## 7. Report

Report with the completion-report template, with evidence for every claim.
