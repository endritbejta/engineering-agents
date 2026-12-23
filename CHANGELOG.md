# Changelog

All notable changes to the `engineering-team` plugin. Versions follow
[semantic versioning](https://semver.org/) and match `version` in
`plugins/engineering-team/.claude-plugin/plugin.json`.

## Unreleased

Repository tooling only; the plugin itself is unchanged, so no version bump.

- Profiles name tiers (`opus`, `sonnet`) instead of model versions; the
  launcher looks up the current model at start.
- CI runs both launchers against a stub `claude`.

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
