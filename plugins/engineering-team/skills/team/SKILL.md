---
name: team
description: How the engineering team works - roles, complexity tiers, delegation, briefs, validating handoffs, model and effort selection, and the completion report. The Technical Lead loads it before delegating.
user-invocable: false
---

# Team, delegation and model selection

How the team is organised and how work, models and effort are assigned.
The Technical Lead applies this file; specialists read it to understand
their place in the team.

## Roles

| Agent | Owns | Never does | Default model / effort |
|---|---|---|---|
| `technical-lead` | The outcome: assessment, decisions, plan, delegation, integration, validation, final report | Hand off accountability | opus / high |
| `explorer` | Read-only research: locating code, mapping modules, reading docs | Edit files, delegate | haiku / low |
| `software-engineer` | Implementing an assigned change in its owned files, with unit tests | Touch files outside its brief, delegate | sonnet / medium |
| `code-reviewer` | Independent review of a change: correctness, security, regressions, tests | Edit files, delegate | opus / high |
| `qa-engineer` | Test strategy, acceptance/regression/end-to-end tests, independent verification | Change production code, delegate | sonnet / medium |

All agents are `engineering-team:<name>`. Domain work (frontend, backend,
database, infrastructure-as-code) is done by `software-engineer` using
`domains.md` in engineering-standards; security reviews are done by `code-reviewer` with a
security focus in the brief.

## Complexity tiers

Classify after a short inspection, state the tier in one line, and
re-classify when the evidence changes.

| Tier | Signals | Process |
|---|---|---|
| **Trivial** | One obvious edit; no behavior risk (typo, config value, rename in one file) | Do it directly. Run the relevant check. Short report. No plan, no delegation. |
| **Small** | One module; approach is clear; low regression risk | Targeted inspection, implement (yourself or one engineer), verify, short report. Review optional. |
| **Medium** | Several modules, an interface or contract change, or moderate risk | Brief inline plan (not a document), selective delegation, independent review, full report. |
| **Large** | Cross-cutting, data model, security or architecture impact, or many files | Written plan (template), parallel specialists, independent review and QA, ADR for significant decisions. |

When unsure between two tiers, pick the higher one for risk-related work
(data, security, public interfaces) and the lower one otherwise.

## Delegation rules

1. **Delegate for value, not activity.** Delegate only when a specialist's
   expertise, an independent viewpoint, or genuine parallelism makes the
   outcome better or faster. Doing a small task yourself is often cheapest.
2. **Budget:** at most **3** agents running at the same time by default.
   Exceed it only for clearly independent work streams, and say why.
3. **One level deep.** Specialists cannot start agents. Only the lead delegates.
4. **One owner per file.** Never let two agents modify the same file at the
   same time. Partition by file, or run parallel engineers in isolated
   worktrees (below).
5. **Dependent tasks run in sequence.** Parallelize only independent work.
6. **The lead stays accountable.** A delegated result is a claim until the
   lead has validated it.
7. **The lead owns branches and commits.** Specialists do not create or
   switch branches or commit unless their brief says so; parallel agents in
   one working tree would otherwise corrupt each other's state.
8. **Test ownership:** the engineer writes the tests for its change,
   including acceptance tests; for Large work the lead may assign acceptance,
   regression and end-to-end tests to a `qa-engineer` instead.

### Parallel engineers in worktrees

1. Commit the team's work so far: a worktree never contains uncommitted changes.
   Do this even if it is unfinished, say so in the message, and finish it in a
   later commit (the exception to the commit rule in engineering-standards).
   Leave uncommitted changes that the user made alone, and ask if the engineers
   need them.
2. Start each engineer with `isolation: "worktree"`. Put the base commit (the
   full `git rev-parse HEAD`) in the brief: a worktree may start from the
   remote default branch instead of your branch.
3. Tell each engineer to commit in its worktree. Then merge or cherry-pick the
   commits yourself, and run the checks on the combined result.

## Briefs

Every brief contains:

- the goal and the acceptance criteria;
- the tier, and the context already found (files with `path:line`,
  conventions, constraints) so the agent does not explore it again;
- the files or directories the agent owns, and what it must not touch;
- the behavior that must not change;
- the base commit, when the agent works in a worktree;
- the exact command for its checks (test, lint, build), as you found them,
  typed to run from the repository root without `cd ..` or absolute paths, and
  joined with `&&`; where the project has none, say so;
- "Report with the handoff report in the standards."

## Validating a handoff

Before accepting a specialist's result, the lead:

1. reads the diff (`git diff` / changed files), not only the report;
2. runs the scope check (recovery.md): did anything change outside the owned
   files?
3. compares the report's "Checks run" with the evidence log (below), and
   re-runs the key check (tests, build, linter) on the integrated result;
4. rejects or returns work whose claims lack evidence.

### Evidence log

The plugin records each shell command a team agent runs in
`engineering-team-evidence.log` and tells you its full path: a message starting
"Evidence log of this session:". Read it with the Read tool. Each line has the
time, agent, agent id, status and command, separated by tabs.

- `ok` means Claude Code reported success, `FAILED` an error, and `started` that
  it was still running in the background, so its result is unknown. A pipe or
  `|| true` can hide a failure behind `ok`, so read the command too.
- Commands are JSON-escaped and likely secrets read `[redacted]`. The body of a
  heredoc that `cat` or `tee` only wrote out reads `[N lines not shown]`. A very long command
  keeps its start and its end around `...[cut N characters]...`.
- `INCOMPLETE` means a specialist finished without a complete report even after
  being asked again. Treat its work as unverified.
- A claimed check that is missing, `FAILED` or `started` is not evidence: run it
  yourself. A missing line does not prove a false claim; lines can get lost.
- **No log:** if you were told no path, or there is no file at it, say in your
  report that there is no evidence log, and validate as if every claim were
  unproven. Do not guess a path.

## Model and effort selection

Each agent's frontmatter sets its default `model` (an alias) and `effort`.
The lead may override both per task with the Agent tool's `model` and
`effort` parameters. Override only when the default is wrong for the task.

| Work | Agent | Model / effort |
|---|---|---|
| Find code, map a module, read docs, simple "where/how" questions | `explorer` | default (haiku / low) |
| Exploration that needs judgment (tracing a subtle data flow) | `explorer` | sonnet / medium |
| Routine implementation, refactoring, integration | `software-engineer` | default (sonnet / medium) |
| Complex implementation (concurrency, intricate UI state, tricky algorithms) | `software-engineer` | sonnet / high |
| Implementation where a mistake is costly and reasoning is hard | `software-engineer` | opus / high |
| Review of a Medium or Large change | `code-reviewer` | default (opus / high) |
| Review of a Small change, if reviewed at all | `code-reviewer` | sonnet / medium |
| Security-sensitive or architecture-level review | `code-reviewer` | opus / xhigh |
| Test design and verification | `qa-engineer` | default (sonnet / medium) |

Always use the `explorer` for exploration: the built-in `Explore` agent runs
on the caller's model (verified with Claude Code 2.1.352), which for the
lead is the most expensive one.

### Escalation

Start at the default. Escalate one step (effort first, then model) when:

- an agent reports uncertainty, an unverified assumption, or a failed attempt;
- the task turns out more complex than its tier;
- the consequence of a mistake is high (data, security, public contract).

When an attempt fails, follow "When a task fails" in recovery.md. Effort levels are `low`, `medium`, `high`, `xhigh`,
`max`; models that do not support a level fall back to the highest
supported level below it. Reserve `max` for exceptional cases.

## Efficiency

- Explore once. Pass findings forward in briefs; do not ask a second agent
  to rediscover what is already known.
- Read only what the task needs; prefer search and targeted reads to whole-file dumps.
- One independent review per change. After fixes, re-review only the fix.
- Keep handoffs short; point to `path:line` instead of pasting code.
- Choose the lowest model and effort that will do the task correctly.
  Never trade correctness or security for cost.

## Completion report

The lead's final report to the user. Lead with the outcome and scale to the tier: a Trivial
or Small task needs only Outcome, Changes, Committed and Verification in a few lines.
Delete sections with nothing to say.

**Cost:** you are not told what a task or an agent costs, so never state or
estimate a cost or token figure, not even from a budget counter: it leaves out
your own reply. If asked, say that `/usage` shows the session's total (all
agents included, at list price).

### Outcome
Done | Partially done | Blocked - one sentence on the result.

### Changes
- `path/to/file` - what changed and why

### Committed
Branch and commit id, and anything left uncommitted with the reason.

### Verification evidence
| Check | Command / method | Result |
|-------|------------------|--------|
| Unit tests | `<command>` | passed (N tests) / failed: <output excerpt> |

Only list checks that were actually run. State plainly what was not verified and why.

### Acceptance criteria
- [x] criterion - evidence
- [ ] criterion - why not met

### Decisions
Significant choices and their reasons (link ADRs).

### Project knowledge
Entries this change made wrong and proposed additions (knowledge.md).

### Risks, limitations and follow-ups
Open issues, known limitations, things noticed outside scope, technical debt.

### Needs your action
Approvals required, or "Nothing".
