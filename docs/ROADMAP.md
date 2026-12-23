# Roadmap and progress

Single source of truth for what is built, in progress and next. Design
rationale lives in [architecture.md](architecture.md) and the
[ADRs](decisions/); release notes in the [changelog](../CHANGELOG.md).

**Last updated:** 2026-12-23 · **Released:** 0.2.0 · **In progress:** nothing ·
**Next:** 0.3.0, awaiting approval of this proposal

## How to use this document

Statuses: `PLANNED`, `IN PROGRESS`, `COMPLETED`, `BLOCKED` (say by what),
`DEFERRED` (say why).

1. Read this page and `git log` before starting. If they disagree, the
   repository is right: fix this page first.
2. Set an item to `IN PROGRESS` when work starts, and update it in the same
   pull request that changes the code.
3. `COMPLETED` needs every acceptance criterion met **and** an entry in the
   version's record: what was built, files, checks run with results, date.
   Written code without that evidence stays `IN PROGRESS`.
4. Record differences from the plan, with the reason, under
   [Deviations](#deviations). Do not rewrite the original goal to match.
5. Keep it short: under about 300 lines. When a version ships, collapse it to
   its record under [Implemented](#implemented). Only the next version is
   specified in detail; later ones are intentions and may change.

## Implemented

| Version | What exists | Evidence |
|---|---|---|
| 0.1.0 `COMPLETED` | Plugin marketplace, `technical-lead`, `engineering-standards`, three workflow skills, install scripts | [PR 1](https://github.com/endritbejta/engineering-agents/pull/1). `install.sh`: every action run. `install.ps1`: parse check only |
| 0.2.0 `COMPLETED` | Four specialists, complexity tiers, delegation budget, definition of done, model/effort layers, launchers, CI | [PR 1](https://github.com/endritbejta/engineering-agents/pull/1). Model routing checked live; independent review, findings fixed |
| Unreleased tooling `COMPLETED` | Profiles follow the latest model of each tier; CI runs both launchers against a stub | [PR 2](https://github.com/endritbejta/engineering-agents/pull/2), CI green. Both profiles checked live with `team.sh` |

The team has only been exercised with small prompts. No real feature or bug
has been completed with it yet.

## Findings behind this roadmap

Tested on 2026-12-23 with Claude Code 2.1.357, in throwaway repositories.

| # | Finding | Consequence |
|---|---|---|
| F1 | An `isolation: "worktree"` agent starts from the **remote default branch**. It did not see the feature branch's commit. With `worktree.baseRef: "head"` it did. Uncommitted work was absent either way. | Defect in 0.2.0's parallel-engineer rule. Fix first. |
| F2 | A plugin `SubagentStop` hook sent a specialist back to complete a report that lacked a section. | Report format can be enforced, not only requested. |
| F3 | Plugin `PostToolUse` / `PostToolUseFailure` hooks see each command, its result, and which agent ran it. | "Tests passed" can be checked against what ran. |
| F4 | A specialist resumed with `SendMessage` keeps its context, but the call has no `model` or `effort` parameter. | A subagent cannot be upgraded in place. Escalation means a new agent plus a handoff. |
| F5 | A plugin workflow script ran our agents with a structured result. Workflows accept no user input mid-run, and Pro users must turn them on. | Good for fan-out reviews and audits, not for implementation. |
| F6 | `/rewind` does not restore subagent edits or files changed only by Bash (documented). | Rollback has to use git. |
| F7 | Running the lead with `--permission-mode plan` works, and it can still use `explorer`. | Execution modes already exist natively. |
| F8 | `git stash create` plus a private ref captures tracked changes without touching the working tree or stash list. It omits untracked files. | Usable as a checkpoint, with that limit handled. |
| F9 | Agent `memory` gives the agent Write and Edit (documented). It did not activate in the test environment, so it is otherwise unverified. | Would break the read-only roles. |
| F10 | The advisor tool (a cheap model consulting a stronger one) is deprecated and turns off from 2027-01-05 (documented). | Do not build on it. |
| F11 | Started as the main session, the lead runs at **medium** effort; its `effort: high` is not applied. `--effort high` works. Specialists do get their configured effort. | Defect in 0.2.0's recommended launch. Fix first. |
| F12 | Hook input includes the model and effort in use. | Corrects ADR-0005: effort can be observed and tested. |

## Overview

| Version | Theme | Status | Depends on |
|---|---|---|---|
| 0.3.0 | **Trust:** fix two defects, measure behavior, verify claims | `PLANNED` | - |
| 0.4.0 | **Recovery:** resumable plans, replanning, escalation | `PLANNED` | 0.3.0 evals |
| 0.5.0 | **Project knowledge:** onboarding into the project's own files | `PLANNED` | 0.3.0 |
| 0.6.0 | **Quality depth:** risk-based checks, review and audit workflows | `PLANNED` | 0.3.0, 0.4.0 |
| 0.7.0 | **Tuning:** project configuration, routing based on data | `PLANNED` | 0.3.0 evals, 0.4.0 run records |
| 0.8.0 | **Field hardening:** real projects, all three platforms | `PLANNED` | 0.3.0 to 0.7.0 |
| 1.0.0 | **Stable:** documented compatibility promise | `PLANNED` | 0.8.0 |

## 0.3.0 - Trust `PLANNED`

Goal: a completion claim can be checked, and a prompt change can be tested.
Build in this order.

### 3.1 Fix the 0.2.0 defects (F1, F11) `PLANNED`
Parallel engineers start from the lead's current work, and the lead runs at
its intended effort.
- [ ] `PLANNED` Launchers pass `--effort high` unless the user or profile sets
  effort; the README's direct `claude --agent` command includes it
- [ ] `PLANNED` Correct the "effort cannot be observed" statements (F12)
- [ ] `PLANNED` Launchers pass a settings file with `worktree.baseRef: "head"`
- [ ] `PLANNED` Without the launcher: the brief names the base commit, and the
  engineer confirms it has it or fast-forwards before editing
- [ ] `PLANNED` The lead commits before starting isolated engineers

**Accept when:** in a repository with a remote and an unpushed commit, two
parallel engineers both see that commit and their changes integrate, with and
without the launcher; and hook input shows the lead at `high` by default and at
the user's level when one is given.

### 3.2 Behavior evals `PLANNED`
A small `claude plugin eval` suite for the behavior the team promises.
- [ ] `PLANNED` Cases: trivial task is not delegated; exploration uses `explorer`;
  reviewer never edits; a false "tests pass" report is rejected; a
  destructive request stops for approval; no out-of-scope edits
- [ ] `PLANNED` Record a 0.2.0 baseline before changing any prompt
- [ ] `PLANNED` Document when to run it: before each release, not on every push
  (it costs model usage and needs credentials)

**Accept when:** six or more cases run three times each under a set cost
ceiling, the baseline is recorded here, and 0.3.0 scores no lower on any case.

### 3.3 Hook runtime decision `PLANNED`
Hooks must run on Windows without Git Bash, on macOS and on Linux, without
assuming Node, Python or `jq`.
- [ ] `PLANNED` Prototype the options and record the choice as an ADR. It also
  revisits the earlier decision to ship no hooks

**Accept when:** one trivial plugin hook passes on Windows, macOS and Linux CI
runners. If none does, 3.4 and 3.5 become `BLOCKED` and the lead's manual
validation stays.

### 3.4 Report gate (F2) `PLANNED` - needs 3.3
A specialist cannot finish without the handoff report's required sections.
- [ ] `PLANNED` `SubagentStop` hook limited to `engineering-team:*` agents
- [ ] `PLANNED` At most one send-back, then pass through marked incomplete

**Accept when:** an incomplete report is sent back once, a complete one is
untouched, other agents are unaffected, and it never loops.

### 3.5 Evidence log (F3) `PLANNED` - needs 3.3
The lead compares claimed checks with the commands that actually ran.
- [ ] `PLANNED` Log agent, command, success or failure and time. Never log command
  output, and redact likely secrets in commands
- [ ] `PLANNED` Store it outside the repository, with cleanup
- [ ] `PLANNED` `team.md`: the lead checks claims against the log

**Accept when:** the eval with a false "tests pass" claim is caught in all
three runs, and a planted secret does not appear in the log.

### 3.6 Safety documentation `PLANNED`
- [ ] `PLANNED` Document plan, supervised and autonomous use as Claude Code's own
  permission modes (F7)
- [ ] `PLANNED` Correct the README rule examples (see [issue I4](#open-issues))
- [ ] `PLANNED` Run `install.ps1` and `team.ps1` on Windows

**Accept when:** each documented mode and rule was tried and the result is
recorded; both scripts complete on Windows PowerShell 5.1 and PowerShell 7.

## 0.4.0 - Recovery `PLANNED`

- `PLANNED` **Run file** for Large tasks: plan, task dependencies, owners, status
  and decisions, in a self-ignored `.engineering-team/` folder. *Accept:* a new
  session continues an interrupted task without redoing finished work.
- `PLANNED` **`/engineering-team:plan`** writes the run file and stops, and
  **`/engineering-team:status`** reads it. *Accept:* `plan` changes no source file.
- `PLANNED` **Replanning rules:** on failure, resume the same agent with feedback;
  then a stronger new agent with a handoff; then replan; then ask the user.
  *Accept:* an eval with a failing task never repeats an identical attempt.
- `PLANNED` **Checkpoints** (F8) before risky steps, including untracked files.
  Restoring needs approval. *Accept:* restore returns the exact prior state.
- `PLANNED` **Scope check:** compare changed files with each brief's owned files.
  *Accept:* an out-of-scope edit is reported every time.

## 0.5.0 - Project knowledge `PLANNED`

- `PLANNED` **`/engineering-team:onboard`** proposes a short `CLAUDE.md` (stack,
  commands, conventions, known issues) from what the repository shows. The
  user approves the text. *Accept:* on three repositories, every listed
  command was run and works.
- `PLANNED` **Knowledge upkeep:** after Medium and Large work, propose ADRs or
  `CLAUDE.md` updates and flag entries the change made wrong. *Accept:* an eval
  with an outdated entry gets it flagged.
- `DEFERRED` **Agent `memory`:** see F9 and D4.

## 0.6.0 - Quality depth `PLANNED`

- `PLANNED` **Risk-based verification:** checks chosen by what the change touches,
  using the project's own tools for related tests, coverage, accessibility and
  performance. *Accept:* evals show the right checks for an auth, a UI and a
  database change, and missing tools are reported, not installed.
- `PLANNED` **Review workflow** for Large or sensitive changes: separate
  correctness, security and regression reviewers, then a check of each
  finding. *Accept:* on a seeded-bug set it finds more real bugs than one
  reviewer, with the extra cost recorded. If not, drop it.
- `PLANNED` **Audit workflow** for `project-audit`, with the current skill as the
  fallback where workflows are off. *Accept:* both paths give the same report shape.

## 0.7.0 - Tuning `PLANNED`

- `PLANNED` **Project configuration:** one optional, documented file the lead reads
  (check commands, protected paths, preferred models). *Accept:* everything
  works without it, and each setting has an eval.
- `PLANNED` **Routing based on data:** adjust default models from eval scores and
  cost. *Accept:* each changed default cites the comparison.
- `PLANNED` **Named `balanced` profile** and a custom-profile example. *Accept:*
  both launchers run them in CI.

## 0.8.0 - Field hardening `PLANNED`

- `PLANNED` Use the team on at least three different real projects and ten Medium or
  Large tasks; record failures as evals.
- `PLANNED` Verify install, update and launch on Windows, macOS and Linux.

*Accept:* no open defect that loses work or reports a false completion.

## 1.0.0 - Stable `PLANNED`

- `PLANNED` State what will not change without a major version: names of agents and
  skills, launcher options, configuration and run-file formats.
- `PLANNED` State the supported Claude Code versions and test the oldest one in CI.

*Accept:* 0.8.0 criteria met, and an update from 0.2.0 tested on each platform.

## Decisions

Accepted: [0001 marketplace](decisions/0001-distribute-as-plugin-marketplace.md) ·
[0002 skills](decisions/0002-standards-and-workflows-as-skills.md) ·
[0003 lead as hub](decisions/0003-subagents-with-lead-as-hub.md) ·
[0004 five agents](decisions/0004-team-roster.md) ·
[0005 models](decisions/0005-model-and-effort-configuration.md)

Proposed here, not yet accepted:

| # | Proposal | Reconsider when |
|---|---|---|
| D1 | Keep five agents. No security, database, performance or documentation agent. | Evals or field use show a repeated miss that better instructions did not fix |
| D2 | Use Claude Code's permission modes; do not build our own. | They cannot express a rule we need |
| D3 | Start cheap only where a check can catch a mistake; otherwise start strong. | Routing data disagrees |
| D4 | Project knowledge lives in the project's own reviewed files, not agent memory. | Memory can be limited to its folder and is verified for plugin agents |
| D5 | Workflows only for read-only fan-out. | They support approval mid-run |
| D6 | No `run`, `config` or `history` command: launching the lead, plain files and git already do this. | Users ask for them |

## Open issues

| # | Issue | Planned in |
|---|---|---|
| I1 | Parallel worktrees miss unpushed work (F1). Until fixed, run engineers in one working tree with separate files. | 3.1 |
| I2 | `install.ps1` has never been run; `team.ps1` only on Linux with a stub | 3.6 |
| I3 | Whether the lead can delegate when it runs as a subagent is untested | 0.8.0 |
| I4 | The README's `git push --force *` deny example does not cover `git push origin main --force` (the `git push *` ask rule still does) | 3.6 |
| I5 | Approval rules are instructions; enforcement depends on the user's permission settings | 3.6 |
| I6 | Exact cost per specialist is not available to the lead | 0.7.0 |
| I7 | The lead runs at medium effort when launched as documented (F11). Until fixed, add `--effort high`. | 3.1 |

## Deviations

| Date | Planned | Actual | Why |
|---|---|---|---|
| 2026-12-18 | Profiles as settings files, no launcher | `.env` profiles with launchers | Settings files did not change agents' models ([ADR-0005](decisions/0005-model-and-effort-configuration.md)) |
| 2026-12-23 | Profiles hold model IDs | Profiles name tiers, resolved at launch | IDs went stale when new models shipped |
