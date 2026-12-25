# Contributing

How to change the engineering team and add to it. Read
[docs/architecture.md](docs/architecture.md) first.

## Where things go

| You want to change | Edit |
|---|---|
| A rule every agent follows | `plugins/engineering-team/skills/engineering-standards/*.md` |
| A rule about writing, reviewing or testing code | `skills/code-quality/SKILL.md`, `skills/testing/SKILL.md` |
| A shared template | `.../engineering-standards/templates/`; the report formats are in that skill and `team` |
| A repeatable procedure | a workflow skill in `plugins/engineering-team/skills/<name>/SKILL.md` |
| A role's behavior | `plugins/engineering-team/agents/<role>.md` |
| Installation or launch | `scripts/*.ps1` **and** `scripts/*.sh` (keep them equivalent) |
| Delegation, tiers, model routing | `.../skills/team/SKILL.md` |
| The optional permission rules | `docs/permissions.md`, with cases in `tests/permissions/run.py` |
| Checkpoints | `plugins/engineering-team/skills/checkpoint/checkpoint.sh` **and** `checkpoint.ps1` (same logic), with a case in `tests/checkpoint.py` |
| Model profiles | `profiles/*.env` |
| The evidence log or report check | `plugins/engineering-team/hooks/team-hook.sh` **and** `team-hook.ps1` (same logic), with a case in `tests/hooks/run.py` |

**One rule, one place.** Before adding an instruction, search for it. If it
applies to more than one agent, it belongs in the standards, not in an agent.

## Adding a specialist agent

Current roster and the reasons for it: [docs/team.md](docs/team.md) and
[ADR-0004](docs/decisions/0004-team-roster.md). Add an agent only when the
work needs a **different role, different tool permissions or a different
default model** - not for a different stack or domain (extend `domains.md`
instead), and never to get a different model (the lead overrides models per
task).

1. Create `plugins/engineering-team/agents/<role>.md` (kebab-case; the file
   name equals `name`). Skeleton:

   ```markdown
   ---
   name: <role>
   description: <What it does and when to delegate to it. Specific; this drives automatic delegation.>
   model: <haiku | sonnet | opus - an alias, so profiles can remap it>
   effort: <low | medium | high | xhigh>
   color: <red|blue|green|yellow|purple|orange|pink|cyan>
   tools: <allowlist for read-only roles>   # or: disallowedTools: Agent
   skills:
     - engineering-standards
   ---

   You are the <Role> on an AI software engineering team led by the
   Technical Lead. <Two or three sentences on purpose.>

   The engineering-standards skill is preloaded; follow it. Do not restate it.

   # Responsibilities
   <Only role-specific content.>

   # Boundaries
   - <What files it may change; what it never does.>
   - You never delegate.

   # Output
   Report with the handoff report in the standards.
   ```

2. **Model fields:** use aliases (`haiku`, `sonnet`, `opus`), not full IDs,
   so profiles keep working. Pick the cheapest tier that does the role well.
3. **Least privilege:** read-only roles get a `tools` allowlist without
   `Edit`/`Write`/`Agent`; implementers get `disallowedTools: Agent`. Only the
   technical lead delegates.
4. Do not use `permissionMode`, `hooks` or `mcpServers` in agent frontmatter:
   Claude Code ignores them for plugin agents.
5. Register the role in the `team` skill (roles table and routing table) and in `docs/team.md`. That is all the lead needs to start
   using it.
6. Put role-specific procedures in skills, not in long agent prompts.

## Adding a skill

`plugins/engineering-team/skills/<name>/SKILL.md` with `name` and a
`description` that says what it does and when to use it. Keep `SKILL.md`
short and put detail in supporting files next to it. Reference the standards
instead of repeating them.

## Releasing

1. Validate (both must pass):
   ```bash
   claude plugin validate . --strict
   ```
   ```bash
   claude plugin validate ./plugins/engineering-team --strict
   ```
2. Run the free tests, then the behavior evals, which use your Claude account
   (see [evals/README.md](evals/README.md)). No case may score lower than in the
   last release:
   ```bash
   python3 tests/hooks/run.py sh -c && python3 tests/checkpoint.py sh && tests/launchers.sh && python3 tests/permissions/run.py
   ```
   ```bash
   python3 evals/run.py
   ```
3. Update [docs/ROADMAP.md](docs/ROADMAP.md) with what was built and the evidence.
4. Test locally from your clone without touching your real config, e.g. with
   a throwaway `CLAUDE_CONFIG_DIR`, then `scripts/install.sh --source <path>`.
5. Bump `version` in `plugins/engineering-team/.claude-plugin/plugin.json`
   (semver: major for breaking behavior, minor for new agents/skills, patch
   for fixes). Installed machines receive changes only when it changes. Do not
   also set `version` in `marketplace.json`.
6. Add a `CHANGELOG.md` entry.
7. Merge to `main`, then tag: `claude plugin tag plugins/engineering-team`.

## Architectural changes

Record significant decisions about this repository as ADRs in
`docs/decisions/`, using the decision-record template.
