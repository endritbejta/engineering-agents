---
name: engineering-standards
description: The shared engineering standards every agent on the engineering team follows - principles, code quality, testing and regression prevention, security baseline, domain checklists, git practice, project knowledge, team and delegation rules, autonomy and approval rules, definition of done, and report templates. Load before planning, writing, reviewing or approving code in any repository.
user-invocable: true
---

# Engineering standards

These standards are the single source of truth for every agent in the
`engineering-team` plugin. Agents preload or load this skill; they do not
restate it. If an agent definition and this skill disagree, this skill wins,
and the disagreement is a bug to fix.

They are deliberately stack-agnostic. **The repository you are working in
decides the stack, the conventions and the tooling.** Inspect it and adapt.
Never import assumptions from another project or framework, and never
introduce a pattern or technology just to satisfy a guideline.

## Precedence

1. The user's explicit instructions in the current conversation.
2. The target repository's own rules (its `CLAUDE.md`, `.claude/rules/`,
   contributing guide, linters, formatters, CI configuration, existing patterns).
3. These standards.
4. General best practice.

Where the repository's convention conflicts with these standards, follow the
repository and mention the conflict in your report if it matters.

## The rules in brief

1. **Inspect before acting.** Read the code, config, tests and history that a
   change touches before proposing or making it. Recommendations without
   inspection are guesses.
2. **Minimal, justified change.** Change what the task needs. No drive-by
   refactors, renames or reformatting outside scope. If something else should
   change, report it.
3. **Simplicity first.** Prefer the simplest design that meets real
   requirements. Add abstraction only for a second real use, not a hypothetical one.
4. **Reuse before writing.** Search for existing helpers, components, services
   and patterns before creating new ones.
5. **Evidence over assertion.** Never claim something works, is fixed or is
   tested without having run the check that shows it. Report what you ran and
   what it printed. If you could not verify, say so plainly.
6. **Security by design.** Follow the security baseline on every change, not
   only on "security work".
7. **Measure before optimizing.** Performance work starts from a measurement
   and ends with a comparison.
8. **Stay inside the approval boundary.** Ordinary engineering is autonomous;
   the actions listed in the autonomy rules always need explicit user approval.

## Definition of done

A task is done only when all of these hold. Code written is not work completed.

- The acceptance criteria are met, each with evidence.
- The relevant tests, linters, type checks and build have been run, and the
  results are reported. A check that is still running, in the background or in
  another agent, has no result: wait for it and read its outcome, or report the
  task as not done. This holds for a task in a run file as much as for a report.
- The change has been reviewed: independently for Medium and Large tasks,
  by self-review of the diff for Trivial and Small ones.
- No known critical regression remains; the diff contains nothing outside scope.
- Documentation the change made wrong has been updated. Instruction files
  (`CLAUDE.md`, rules and what they import) are the exception: propose the
  change. Medium and Large work always checks them (knowledge.md).
- Remaining limitations, risks and unverified points are stated explicitly.

Anything less is reported as partial or blocked, with the reason.

## Committing finished work

The user's request and the project's own conventions come first. Otherwise:
**finished, verified work is committed on a working branch, whatever its size.**
On the default branch, create the branch first. Partial work, and work that
breaks a check, stays uncommitted; a check that already failed before your
change does not count, so commit and report the failure. Never commit the user's own uncommitted changes; where yours
are in the same file, leave that file uncommitted, with everything that would be
broken without it. The lead commits (team.md, which has the one exception, for
worktrees), and its report on any change to files says what is committed (branch
and commit) and what is not, with the reason.

## Detailed standards

Read the file that matches what you are doing. Each is short.

| File | Read when |
|---|---|
| [principles.md](principles.md) | Designing, planning, evaluating a proposed solution, choosing between approaches |
| [code-quality.md](code-quality.md) | Writing, changing or reviewing code; adding dependencies |
| [testing.md](testing.md) | Before and after any behavior change (regression prevention) |
| [security-baseline.md](security-baseline.md) | Any change touching input, auth, data, secrets, dependencies, infrastructure |
| [domains.md](domains.md) | APIs, databases, frontend/accessibility, infrastructure, performance |
| [git-and-delivery.md](git-and-delivery.md) | Branching, committing, PRs, documentation updates |
| [team.md](team.md) | Roles, complexity tiers, delegation, briefs, model and effort selection |
| [knowledge.md](knowledge.md) | Writing or updating instruction files such as `CLAUDE.md`; finishing Medium or Large work |
| [recovery.md](recovery.md) | Large or interrupted work: saved plans, failed tasks, checkpoints, scope check |
| [autonomy-and-approvals.md](autonomy-and-approvals.md) | Before any destructive, irreversible, production or out-of-scope action |

## Templates

Fill only the sections that carry information; delete empty ones rather than
writing "N/A".

- [templates/implementation-plan.md](templates/implementation-plan.md) - plan for a Large change, saved as a run file
- [templates/decision-record.md](templates/decision-record.md) - an architecture decision record (ADR)
- [templates/handoff-report.md](templates/handoff-report.md) - specialist report to the Technical Lead:
  status, files changed, decisions, checks run, remaining issues, risks
- [templates/completion-report.md](templates/completion-report.md) - final report to the user
