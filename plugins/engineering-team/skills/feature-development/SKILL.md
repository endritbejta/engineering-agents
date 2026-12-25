---
name: feature-development
description: Procedure for building a new feature or substantial change - understand, plan, implement, verify, review, report - scaled to the task's complexity tier. Use when asked to build, add or change functionality beyond a trivial edit.
argument-hint: "<feature description>"
---

# Feature development

Feature request: $ARGUMENTS

Follow the engineering-standards skill; roles, tiers and delegation rules
are in the team skill. Steps marked with a tier apply from that tier upwards.

## 1. Understand

- Restate the goal and acceptance criteria. If a criterion is missing and
  cannot be reasonably inferred, ask once, concisely.
- Inspect the affected code, reusable implementations, tests, and how the
  feature crosses frontend, backend, data and infrastructure. For broad or
  multi-area exploration, brief `explorer` agents in parallel.
- Evaluate the requested approach (principles.md) and classify the tier.

## 2. Plan

- **Small:** a one-line approach is enough.
- **Medium:** a short inline plan: tasks, owners, files, risks.
- **Large:** a run file (recovery.md) with tasks partitioned by file
  ownership, and an ADR for significant decisions. Keep it up to date.

In every case list the behavior that must not change (testing skill).
Proceed without waiting unless the plan contains an action that needs
approval or a major decision the user has not agreed to.

## 3. Implement

- Save a checkpoint first where recovery.md calls for one.
- Do Small work yourself or with one `software-engineer`.
- **Medium/Large:** brief `software-engineer` agents per the team skill; parallel
  engineers get disjoint files or worktree isolation. Each brief says who
  writes the acceptance tests (the engineer by default, see the team skill).

## 4. Verify

Run the tests for the changed area and its dependents, plus linters, type
checks and build. Run the scope check (recovery.md) after delegated work, or
read your own diff.
**Large:** brief a `qa-engineer` for acceptance and regression tests and
independent verification.

## 5. Review

**Small:** self-review the diff. **Medium/Large:** one independent
`code-reviewer` review (security focus where security-baseline.md calls for
it). Fix blocking findings, re-verify, and re-review only the fixes.

## 6. Report

Check the definition of done, then report with the completion
report in the team skill, scaled to the tier.
