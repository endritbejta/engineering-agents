# Contributing

How to change the engineering team and add to it. Read
[docs/architecture.md](docs/architecture.md) first.

## Where things go

| You want to change | Edit |
|---|---|
| A rule every agent follows | `plugins/engineering-team/skills/engineering-standards/*.md` |
| A shared template | `.../engineering-standards/templates/` |
| A repeatable procedure | a workflow skill in `plugins/engineering-team/skills/<name>/SKILL.md` |
| A role's behavior | `plugins/engineering-team/agents/<role>.md` |
| Installation | `scripts/install.ps1` **and** `scripts/install.sh` (keep them equivalent) |

**One rule, one place.** Before adding an instruction, search for it. If it
applies to more than one agent, it belongs in the standards, not in an agent.

## Adding a specialist agent

Planned roles: software-architect, frontend-developer, backend-developer,
database-engineer, qa-engineer, code-reviewer, security-engineer,
devops-engineer, performance-engineer, ui-ux-designer. Add them one at a
time, when there is real work for them.

1. Create `plugins/engineering-team/agents/<role>.md` (kebab-case, the file
   name equals `name`). Use this skeleton:

   ```markdown
   ---
   name: <role>
   description: <What it does and when the Technical Lead or Claude should delegate to it. Be specific; this drives automatic delegation.>
   tools: <least privilege, e.g. Read, Grep, Glob, Bash for a reviewer>
   model: <sonnet for most specialists; opus only where judgment dominates>
   color: <red|blue|green|yellow|purple|orange|pink|cyan>
   skills:
     - engineering-standards
   ---

   You are the <Role> on an AI software engineering team led by the
   Technical Lead. <Two or three sentences on the role's purpose.>

   The engineering-standards skill is preloaded; follow it. Do not restate it.

   # Responsibilities
   <What this role owns. Only role-specific content.>

   # Boundaries
   - Work only on the files and scope in your brief; report anything else.
   - <What this role never does, e.g. a reviewer never edits files.>

   # Output
   Report with the completion-report template, with evidence for every claim.
   ```

2. Keep responsibilities distinct. If two agents would own the same
   decision, narrow one of them. State in **Boundaries** what the role hands
   back to the Technical Lead.
3. Least privilege: read-only roles (reviewer, auditor, architect) get no
   `Edit`/`Write`; only implementers do. Omit `Agent` from `tools` unless the
   role genuinely needs to delegate.
4. Do not use `permissionMode`, `hooks` or `mcpServers` in agent frontmatter:
   Claude Code ignores them for plugin agents.
5. Add role-specific procedures as skills, not as long agent prompts.
6. If the Technical Lead should prefer the new agent for some work, no
   change to the lead is needed: it discovers available `engineering-team:*`
   agents. Update the lead only if the delegation rules themselves change.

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
2. Test locally from your clone without touching your real config, e.g. with
   a throwaway `CLAUDE_CONFIG_DIR`, then `scripts/install.sh --source <path>`.
3. Bump `version` in `plugins/engineering-team/.claude-plugin/plugin.json`
   (semver: major for breaking behavior, minor for new agents/skills, patch
   for fixes). Installed machines receive changes only when it changes. Do not
   also set `version` in `marketplace.json`.
4. Add a `CHANGELOG.md` entry.
5. Merge to `main`, then tag: `claude plugin tag plugins/engineering-team`.

## Architectural changes

Record significant decisions about this repository as ADRs in
`docs/decisions/`, using the decision-record template.
