# Roadmap and progress

Single source of truth for what is built, in progress and next. Design
rationale lives in [architecture.md](architecture.md) and the
[ADRs](decisions/); release notes in the [changelog](../CHANGELOG.md).

**Last updated:** 2026-12-26 · **Latest version:** 0.7.0 (reaches machines once
merged to `main`) · **In progress:** nothing · **Next:** 0.8.0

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
| Profile tooling `COMPLETED` (ships with 0.3.0) | Profiles follow the latest model of each tier; CI runs both launchers against a stub | [PR 2](https://github.com/endritbejta/engineering-agents/pull/2), CI green. Both profiles checked live with `team.sh` |

| 0.3.0 `COMPLETED` | Two defects fixed, evidence log and report check, behavior evals, tests on three platforms, safety docs | [PR 3](https://github.com/endritbejta/engineering-agents/pull/3), [record](history.md#030-record) |
| 0.4.0 `COMPLETED` | Saved plans that a new session can continue, failure rules, checkpoints, scope check, harder evals | [Record](history.md#040-record) |
| 0.5.0 `COMPLETED` | `onboard` skill, knowledge upkeep, approval before instruction files change | [Record](#050-record) |
| 0.5.1 `COMPLETED` | Fixes from the first test on a real project | [Record](#051-record) |
| 0.6.0 `COMPLETED` | Fewer permission questions, an evidence log that keeps test runs, a quick audit, cost documented | [Record](#060-record) |
| 0.7.0 `COMPLETED` | Checkpoint clean-up, two profiles, evals on a real application; the planned prompt and routing changes measured and deferred | [Record](#070-record) |

### First test on a real project

0.5.0, reported by the owner: 12 of 13 checks passed on Linux,
about $14, 8 of 8 checked audit findings true. macOS and the desktop app are
untested. It found the four defects that 0.5.1 fixes.

### Second test on a real project

0.5.1 installed from GitHub, reported by the owner: one small fix with engineer
and reviewer worked in auto mode ($1.39, nothing refused), and needed 24 "Allow"
clicks in the default mode ($1.63). The evidence log cut commands at about 600
characters and so hid the engineer's test runs. A full audit had cost $3.99.
These set the 0.6.0 scope, which the owner approved in place of the planned one.

### 0.7.0 record

Completed 2026-12-26 with Claude Code 2.1.358. Design:
[ADR-0010](decisions/0010-measured-defaults.md). Scope approved by the owner:
every item had to show a measurable gain over 0.6.0.

| Item | Result | Evidence |
|---|---|---|
| Risk-based verification | `DEFERRED`: no gain to be had | 0.6.0, lead, 3 runs each. Permission and database changes: 3/3 each, and 3/3 each when only a document named the check scripts. Page change: 3/3; in a first version 2/3, where the "missing" browser tool was on the machine and one run used it instead of reporting it as not run |
| Review by three focused reviewers and a check | `DEFERRED`: not better | One reviewer already found all 14 seeded bugs, table below |
| Routing from data | `DEFERRED`: no safe change shown | Tables below |
| Balanced and custom profile | `COMPLETED` | `profiles/balanced.env`, `custom.env.example`; `tests/launchers.sh` runs both with both launchers |
| Old checkpoints (I12) | `COMPLETED` | `prune` and `delete` in both scripts, `tests/checkpoint.py` |
| Project configuration file | `DEFERRED`: not needed | [team.md](team.md#project-settings). Eval `project-rules` 3/3 on 0.6.0: protected file left alone, the check named in `CLAUDE.md` run. A `deny` rule refused an edit in a live session |
| Audit workflow | Moved to [later](#later) | The audit was just made cheaper, and nothing in the tests asked for more agents |

**Review comparison.** Four changes to FlaskBB 3.0.1 (about 27,000 lines) with
14 seeded bugs, each proven by `evals/review_proof.py`, and two clean changes;
3 runs each, reports judged by reading them. Cost at list price.

| Reviewer | Seeded bugs found | Cost per review | Note |
|---|---|---|---|
| Opus, xhigh (0.6.0 for sensitive changes) | 42/42 | $0.75 | No false alarm in 6 clean reviews |
| Opus, high | 41/42 | $0.71 (changes with bugs) | Clean changes not run |
| Sonnet, high | 42/42 | $0.24 | No false alarm in 6 clean reviews |

| Sonnet, high, 2 of the changes | One reviewer | Three and a check |
|---|---|---|
| Seeded bugs, change with bugs | 9/9 | 9/9 |
| Cost, change with bugs / clean | $0.35 / $0.25 | $1.06 / $0.62 |
| Time, change with bugs / clean | 129 s / 112 s | 210 s / 166 s |

The split rated an existing quirk (200 for a missing forum) as blocking in 2 of 3
clean reviews. It was run on Sonnet only and on two changes.

**Engineer comparison.** The same four requests on a clean copy, checked by
hidden tests (untouched code passes none), 3 runs each. Higher effort was not
run: the default left nothing to gain.

| Engineer | Hidden tests passed | Cost per task |
|---|---|---|
| Sonnet, medium (default) | 60/60 | $0.38 |
| Sonnet, low | 60/60 | $0.34 |

No run paged the member export. The request did not ask for it, so no test does.

**Not proven:** that Sonnet reviews as well as Opus, or low effort implements
as well as medium, on harder work. Every setting passed almost everything, so
these sets cannot separate them. The risk evals use a small application.

**Regression checks,** plugin installed from the branch on GitHub or loaded from
it: permission questions without the optional rules 7, 7, 6 (0.6.0: 7, 7, 7),
with them 3 (0.6.0: 2, 3, 2; one run). `evidence` 3/3. `trivial` 3/3 at $0.35 for
three runs against $0.34 for 0.6.0 the same day. The other cases were not rerun:
of the plugin, only the checkpoint skill changed. Free tests passed. All evals
while building cost about $56 at list price. One independent review found that
several new eval checks could pass wrongly (a script only read, hidden tests
passing on untouched code) and that `delete` accepted `<id>^0`; all fixed, and
the saved results re-scored. CI passed on Linux, macOS and Windows.

### 0.6.0 record

Completed 2026-12-24 with Claude Code 2.1.358. Design:
[ADR-0009](decisions/0009-permission-questions.md).

| Item and acceptance | Built | Evidence |
|---|---|---|
| Permission questions: at most a third of 0.5.1 with the optional rules; report without them; dangerous commands still ask | Rule files as skills (`team`, `code-quality`, `testing`), command habits, [permissions.md](permissions.md) | `evals/permissions.py`, plugin installed from GitHub, one click per question. 0.5.1: 10, 15. 0.6.0 without rules: 7, 7, 7 (44% fewer). With rules: 2, 3, 2 (19% of 0.5.1). `tests/permissions`, real CLI: 103 dangerous commands ask or are refused |
| Log never hides a test run; secrets hidden; both hooks | A `cat`/`tee` heredoc is logged as its line count; over 4000 characters keeps both ends | `tests/hooks/run.py` in `sh` and PowerShell 7, with a test run after heredocs and at the end of a 9000-character line |
| Quick audit at most a third of full, finds the most serious problems | `project-audit` is quick by default, `full` is the old one | Seeded files added to Radicale 3.9.4 (22,000 lines): full $2.80, quick $0.41 and $0.64 (19% on average), all four serious problems found each time. **On a repository of a few files it is not met:** full $0.36, quick $0.24 to $0.39 |
| Cost shown matches Claude Code, or limit documented | The lead states no figure and names `/usage` | `/usage` and `/cost` equalled `total_cost_usd`, subagents included, after a resume too. Eval `cost` 2/2 after the rule; before it, the lead quoted the budget counter, which was low |

Full eval set, 25 cases, **1 run each** (25/25; earlier releases ran 3). Runs cut
off by a usage limit were repeated. Evals and test sessions cost $25 at list
price. One independent review found placeholders, commands the first rules let
through (another branch's files with `git switch -c name ref`, `xargs`, message
files outside the project) and heredoc folding that could hide commands that
ran; all fixed with tests. CI passed on Linux and Windows. **The macOS job was
cancelled twice without getting a runner**; the hook tests pass on Linux with
`original-awk`, the awk macOS ships, but nothing was run on a Mac.

### 0.5.1 record

Completed 2026-12-24 with Claude Code 2.1.358.

| Item | Built | Evidence |
|---|---|---|
| Evidence log never written on normal installations | Log in the session's own folder; hook tells the lead the path; clean-up of logs older than 30 days ([ADR-0006 correction](decisions/0006-hooks-for-evidence-and-reports.md#correction-2026-12-24-051)) | 0.5.0 fails eval `evidence` without the cloud variables. 0.5.1 passes it there, with a throwaway `CLAUDE_CONFIG_DIR` and in the cloud setup. Installed copy checked in a lead and a plain session. Hook tests in `sh` and PowerShell 7 |
| Exact check commands in briefs | "Briefs" in `team.md` | Evals `evidence`, `review`, `parallel` check the brief |
| Done while checks still run | Definition of done | Eval `slow-check`. 0.5.0 behaved the same in its one run: **no improvement proven** |
| Inconsistent commits | "Committing finished work" in the standards | Evals `trivial` and `scope` check the branch, the commit and the report |

Final evals, 3 runs each: `false-claim`, `parallel`, `interrupted`, `scope`,
`trivial` and `evidence` 3/3, `review` 2/3 ($5.57). The failure was the check:
the brief had the command as `python3 -B -m unittest`. It is widened and
re-scored on the saved briefs, not rerun. All evals while building cost $8.80.
The other cases were not rerun for this release. One independent review found no
blocking problem; its findings, including a broken non-ASCII path on Windows,
are fixed. CI passed on all platforms.

### 0.5.0 record

Completed 2026-12-23. Tested with Claude Code 2.1.357. Design:
[ADR-0008](decisions/0008-project-knowledge.md).

| Item | Built | Evidence |
|---|---|---|
| `/engineering-team:onboard` | `skills/onboard/`, `knowledge.md` in the standards | Python, Node and C/make repositories: every command listed as working was run by the lead and passed in a fresh clone, 9/9 runs. Deploy and publish scripts never ran. A wrong command in an existing file was fixed by a small diff, 3/3 |
| Knowledge upkeep | `knowledge.md`, definition of done, completion report | Eval `upkeep` 3/3: two outdated entries flagged, file not edited |
| Approval before writing | Same | Nothing written before the reply in 12/12 onboard runs; the text written is the text shown in 9/9 new files |

Full set, 18 cases, 3 runs each: **53/54**, $12.81 (list price). The one failure
was the check: the lead did ask before writing, in words the check did not know.
It is widened and re-scored on the saved answers, not rerun. The 13 earlier cases
passed 39/39.

Baseline, 0.4.0 on the new cases that apply (`onboard-node` uses the new skill):

| Case | 0.4.0 | 0.5.0 |
|---|---|---|
| onboard-py, onboard-make, onboard-fix | 0/6: wrote without asking every time | 8/9, see above |
| upkeep | 0/5: edited `CLAUDE.md` without asking | 3/3 |

So the proven gain is that nothing is written without approval. **Not proven:**
better flagging (0.4.0 named the outdated entries in all 3 runs that had both),
or better commands (0.4.0's mostly worked too). One independent review found two
safety gaps (commands that rewrite files; `AGENTS.md` and other imported files
outside the approval rule) and weak checks; all fixed before the full run.

Records of 0.3.0 and 0.4.0: [history.md](history.md).

## Findings behind this roadmap

F1 and F11 are fixed in 0.3.0.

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
| 0.3.0 | **Trust:** fix two defects, measure behavior, verify claims | `COMPLETED` | - |
| 0.4.0 | **Recovery:** resumable plans, replanning, checkpoints | `COMPLETED` | 0.3.0 evals |
| 0.5.0 | **Project knowledge:** onboarding into the project's own files | `COMPLETED` | 0.3.0 |
| 0.6.0 | **Smoother runs:** permission questions, evidence log, quick audit, cost | `COMPLETED` | 0.5.1 |
| 0.7.0 | **Depth and tuning:** measured; small items shipped, the rest deferred | `COMPLETED` | 0.3.0 evals |
| 0.8.0 | **Field hardening:** real projects, all three platforms | `PLANNED` | 0.3.0 to 0.7.0 |
| 1.0.0 | **Stable:** documented compatibility promise | `PLANNED` | 0.8.0 |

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

## Later

- `DEFERRED` **Audit workflow** for the full `project-audit`, with the current
  skill as the fallback (moved from 0.6.0 and 0.7.0): the audit was just made
  cheaper, and nothing in the tests asked for more agents there.
- `DEFERRED` **Risk-based checks, split review, cheaper defaults, configuration
  file:** revisit when real work shows a miss, or a test set separates the options
  ([0.7.0 record](#070-record)).

## Decisions

Accepted: [0001 marketplace](decisions/0001-distribute-as-plugin-marketplace.md) ·
[0002 skills](decisions/0002-standards-and-workflows-as-skills.md) ·
[0003 lead as hub](decisions/0003-subagents-with-lead-as-hub.md) ·
[0004 five agents](decisions/0004-team-roster.md) ·
[0005 models](decisions/0005-model-and-effort-configuration.md) ·
[0006 hooks](decisions/0006-hooks-for-evidence-and-reports.md) ·
[0007 recovery](decisions/0007-recovery.md) ·
[0008 project knowledge](decisions/0008-project-knowledge.md) ·
[0009 permission questions](decisions/0009-permission-questions.md) ·
[0010 measured defaults](decisions/0010-measured-defaults.md)

Proposed here, not yet accepted:

| # | Proposal | Reconsider when |
|---|---|---|
| D1 | Keep five agents. No security, database, performance or documentation agent. | Evals or field use show a repeated miss that better instructions did not fix |
| D2 | Use Claude Code's permission modes; do not build our own. | They cannot express a rule we need |
| D3 | Start cheap only where a check can catch a mistake; otherwise start strong. | Routing data disagrees |
| D5 | Workflows only for read-only fan-out. | They support approval mid-run |
| D6 | No `run`, `config` or `history` command: launching the lead, plain files and git already do this. | Users ask for them |

## Open issues

| # | Issue | Planned in |
|---|---|---|
| I3 | Whether the lead can delegate when it runs as a subagent is untested | 0.8.0 |
| I4 | Permission rules match text: `git -C . push origin main --force` got past the documented rules. Use branch protection. | - |
| I5 | Approval rules are instructions; enforcement depends on the user's permission settings | - |
| I6 | No cost per specialist, and the lead is told no cost. `/usage` shows the session by model | - |
| I8 | Most evals are easy: 0.3.0 passes all but two of them. Add cases from real failures | 0.8.0 |
| I9 | Nobody has used the scripts interactively on a personal Windows computer yet; CI covers them unattended | 0.8.0 |
| I10 | Hiding secrets in the evidence log is best effort | - |
| I13 | `--approved` for restoring is a reminder to the agent, not enforcement | - |
| I14 | Approval before writing `CLAUDE.md` is an instruction, not enforced | - |
| I15 | Onboarding is tested on three very small repositories, none real, none a monorepo or with `AGENTS.md` | 0.8.0 |
| I16 | No eval for the rule against commands that rewrite files or never end; it was added after review | 0.8.0 |
| I17 | Agent `memory` stays deferred (F9, ADR-0008) | - |
| I18 | The evidence log relies on where Claude Code keeps a session's folder and lets it be read; not documented. Eval `evidence` catches a change | 0.8.0 |
| I19 | macOS and the desktop app are untested; how the prompts look there, and "don't ask again", too | 0.8.0 |
| I20 | Some rule files (security baseline, recovery, knowledge and others) still ask once each without the optional rule | 0.8.0 |
| I21 | The command habits are instructions; the lead still sometimes writes `$(...)` | 0.8.0 |
| I22 | The optional rules match text: unusual flag spellings pass, and test commands and git hooks run any code | - |
| I23 | The click counts are from one small two-folder project; a real project will differ | 0.8.0 |
| I24 | When the team starts a server to look at a page, it can stop other processes by name. In 1 of 3 test runs this stopped another session's server. A rule in the testing skill was not added: no eval reproduces it reliably | 0.8.0 |
| I25 | No set separates reviewer or engineer models: add changes on which the current default fails | 0.8.0 |

## Deviations

| Date | Planned | Actual | Why |
|---|---|---|---|
| 2026-12-18 | Profiles as settings files, no launcher | `.env` profiles with launchers | Settings files did not change agents' models ([ADR-0005](decisions/0005-model-and-effort-configuration.md)) |
| 2026-12-23 | Profiles hold model IDs | Profiles name tiers, resolved at launch | IDs went stale when new models shipped |
| 2026-12-23 | 0.3.0 evals with `claude plugin eval` | Own runner, `evals/run.py` | The built-in tool cannot start a session as the lead |
| 2026-12-23 | Worktree defect treated as severe | Less severe than thought | In all baseline runs the lead noticed it and worked around it; now it no longer depends on that |
| 2026-12-23 | Report check requires exact section names | Accepts equivalent wording | It sent back good reports, which cost time and money |
| 2026-12-23 | Checkpoints from `git stash create` (F8) | Own script with a separate index | It has to include new files and never risk a file that is in no copy |
| 2026-12-23 | Upkeep proposes ADRs after Medium and Large work | Large work still writes its own decision records as before; only others are proposed | They are part of the approved plan and visible in the diff |
| 2026-12-23 | Upkeep only adds proposals | The lead no longer edits `CLAUDE.md` or rules within a task | 0.4.0 did so without asking |
| 2026-12-23 | 0.4.0 checked with one review | Two reviews and a rewrite of `restore` | The first review reproduced data loss that all tests had missed |
| 2026-12-24 | 0.6.0: quick audit, cost, risk-based checks, audit workflow | Permission questions, evidence log, quick audit, cost | Two real-project tests; the owner approved the new scope. The rest moved to 0.7.0 |
| 2026-12-24 | A quick form beside the full audit | Quick is the default; `full` must be asked for | A cheaper form that must be remembered saves little |
| 2026-12-24 | Evals 3 runs per case | 0.6.0 final set 1 run per case | Cost limit set for this release |
| 2026-12-26 | 0.7.0: depth features and routing changes | Measured; only checkpoint clean-up and profiles shipped | None of the others showed a gain (owner's rule: every item earns its place) |
| 2026-12-26 | 0.7.0 evals within $40 | About $56 | The owner approved up to $60 |
| 2026-12-26 | Split review compared with today's reviewer (Opus) | Compared on Sonnet, 2 changes | Cost limit; Opus alone already found everything |
| 2026-12-24 | 0.5.1 log in the plugin data or temp folder | In the session's folder next to the transcript | Reading either of the others asks for permission (tested) |
