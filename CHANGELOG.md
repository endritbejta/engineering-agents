# Changelog

All notable changes to the `engineering-team` plugin. Versions follow
[semantic versioning](https://semver.org/) and match `version` in
`plugins/engineering-team/.claude-plugin/plugin.json`.

## 0.7.0 - 2026-12-26

A measured release: the planned changes to how the team verifies, reviews and
picks models showed no gain in the tests, so they are not in it (ADR-0010).

- `/engineering-team:checkpoint` can clean up: `prune <days>` shows old
  checkpoints, `delete <id>...` removes exactly those. Nothing is deleted
  unless you ask.
- New profile `balanced` (the models the agents name) and an example of your
  own, `profiles/custom.env.example`.
- Documented where project settings go, instead of adding a configuration file
  ([docs/team.md](docs/team.md#project-settings)).
- New evals: reviews and implementations on a real forum application with
  seeded bugs, and checks chosen for permission, page and database changes.

## 0.6.0 - 2026-12-24

Fewer interruptions and lower audit cost, from two tests on a real project.

- Fewer permission questions: the rule files a normal task needs are now skills
  (`team`, `code-quality`, `testing`), which load without asking, and agents keep
  their commands plain.
- New [docs/permissions.md](docs/permissions.md): optional allow rules you copy
  yourself, what they do not protect against, and auto mode. The plugin still
  changes no settings.
- Fixed: the evidence log cut commands at 600 characters, which hid test runs.
  It now logs a file written from a heredoc as its line count, and shortens only
  commands over 4000 characters, keeping both ends.
- Changed: **`/engineering-team:project-audit` now runs a quick audit** (serious
  problems only). Add `full` for the audit you had before.
- The team no longer states what a task cost; `/usage` shows it.

## 0.5.1 - 2026-12-24

Fixes what the first test on a real project found.

- Fixed: **the evidence log was never written on normal installations**, only in
  cloud containers. It is now in the session's folder next to the transcript, the
  lead is told the path and reads it without a permission prompt, and it says so
  when there is no log (ADR-0006, correction of 2026-12-24).
- Briefs give specialists the exact test, lint and build commands.
- A task is not done while its checks are still running.
- Changed: finished, verified work is committed on a working branch, even a tiny
  fix, unless you or the project say otherwise. Reports say what is committed.
- Evals run in the normal-computer setup (`--cloud` for the other one). New cases
  `evidence` and `slow-check`.

## 0.5.0 - 2026-12-23

Project knowledge: what the team learns about a project goes into its own files.

- New `/engineering-team:onboard`: proposes a short `CLAUDE.md`, or a small
  update to yours. Commands are run before they are listed.
- Changed: `CLAUDE.md`, rules and the files they import are no longer written
  without your approval of the text. Before, the lead edited them as part of a task.
- After Medium and Large work the lead checks these files and the decision
  records, and reports entries the change made wrong (ADR-0008).
- `project-audit` no longer offers itself for onboarding.
- New behavior evals for onboarding and knowledge upkeep.

## 0.4.0 - 2026-12-23

Recovery: interrupted work can be continued, and failed attempts undone.

- Large tasks are tracked in a run file in `.engineering-team/` (ignored by git).
  A new session continues from it after checking it against the code.
- New `/engineering-team:plan`: saves a plan and builds nothing.
- New `/engineering-team:status`: where saved plans stand, checked against the code.
- New `/engineering-team:checkpoint`: saves, compares and restores the working
  files, including uncommitted and new ones. Restoring needs approval.
- Rules for failed tasks: same agent with the failure, stronger agent, new plan,
  ask. Never the same brief twice.
- Scope check: lists every file changed outside an engineer's assignment.
- Six harder behavior evals, one of which kills a session in the middle.

## 0.3.0 - 2026-12-23

Trust: two defects fixed, claims can be checked, and behavior is tested.

- Fixed: the lead ran at medium effort when started as the main session. The
  launchers and the documented command now use high.
- Fixed: engineers in isolated worktrees could start without your unpushed
  commits. The launchers set the right base, and briefs name the base commit.
- New hook: records the commands team agents run and whether they succeeded,
  and sends a specialist back once if its report is incomplete (ADR-0006).
  (Correction, 2026-12-24: the log was written only in cloud containers until 0.5.1.)
- New behavior evals (`evals/`) and free tests for the hook and launchers.
- CI now covers Linux, macOS and Windows, with and without Git Bash, and runs
  both PowerShell scripts on Windows.
- README: permission modes, and corrected rules. The earlier example did not
  stop `git push origin main --force`.
- Profiles name tiers (`opus`, `sonnet`) instead of model versions; the
  launcher looks up the current model at start.

## 0.2.0 - 2026-12-18

Team review: roster, model/effort configuration, delegation rules, standards.

- New agents: `explorer` (haiku/low, read-only), `software-engineer`
  (sonnet/medium), `code-reviewer` (opus/high, read-only), `qa-engineer`
  (sonnet/medium). Specialists cannot delegate.
- `technical-lead`: effort high; complexity tiers; delegation budget;
  regression prevention; evaluation of proposed solutions; uses `explorer`
  instead of the built-in Explore (which ran on Opus).
- Model and effort: agent defaults, per-task overrides by the lead, and
  launch profiles (`profiles/*.env`) via new `scripts/team.sh` / `team.ps1`.
- Standards: definition of done; new `testing.md`, `domains.md` (APIs,
  databases, accessibility, infrastructure, performance), `git-and-delivery.md`,
  `team.md`; dependency and logging rules; new handoff-report template.
- Workflows aligned with complexity tiers and named agents.
- CI workflow (pinned Claude Code) validating manifests, JSON, shell and PowerShell scripts; `.gitattributes` for line endings.
- Docs: `docs/team.md` overview, ADR-0004 (roster), ADR-0005 (model/effort).

## 0.1.0 - 2026-12-18

Initial foundation.

- Marketplace `engineering-agents` with the `engineering-team` plugin.
- `technical-lead` agent: repository inspection, technical leadership, task
  decomposition, orchestration, quality control, approval boundaries.
- `engineering-standards` skill: principles, code quality, security baseline,
  autonomy and approvals, plus implementation-plan, decision-record and
  completion-report templates.
- Workflow skills: `feature-development`, `bug-investigation`, `project-audit`.
- `scripts/install.ps1` and `scripts/install.sh`: install, update, status, uninstall.
