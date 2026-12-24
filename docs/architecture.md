# Architecture

This document records the assessment of the original proposal, the
architecture chosen instead, and its trade-offs. Individual decisions are
recorded as ADRs in [decisions/](decisions/).

Claude Code facts below were checked against the official documentation
(code.claude.com/docs: sub-agents, plugins, plugin marketplaces, skills,
memory, agent teams, model configuration, settings) and against Claude Code
2.1.352 on 2026-12-18. Section 1 assesses the original v0.1 proposal; the
v0.2 review is in [proposals/0.2-team-review.md](proposals/0.2-team-review.md).

## 1. Assessment of the original proposal

The proposal had the right instincts: a single Git repository as the source
of truth, one orchestrating lead, shared standards rather than per-agent
copies, and room to grow. Several parts would not work as intended in Claude
Code, though.

| Proposal | Problem | Change |
|---|---|---|
| Copy `agents/*.md` into `~/.claude/agents/` with `install.ps1` | A copy is a fork: no version tracking, no clean update or uninstall, and the script has to merge into user config by hand. Claude Code has a first-class mechanism for exactly this: **plugins distributed through a marketplace**. | The repository is a plugin marketplace. Installing, updating, versioning and removal are done by the official `claude plugin` CLI. |
| Root `CLAUDE.md` as shared instructions for the team | A `CLAUDE.md` loads only in the repository where it lives (and a plugin's `CLAUDE.md` is never loaded). Projects using the team would never see it. | Shared instructions ship as a **skill** (`engineering-standards`), which plugins can distribute and agents can preload. |
| `standards/` as plain Markdown | Nothing loads plain files automatically; each agent would have to repeat "read standards/x.md", with paths that differ per machine. | Standards live inside the `engineering-standards` skill as supporting files, loaded on demand (progressive disclosure keeps context small). |
| `workflows/` as plain Markdown | Same problem; and workflows are procedures that users want to trigger. | Each workflow is a skill: `/engineering-team:feature-development` etc. Claude also loads them automatically when the request matches. |
| `templates/` at the root | Same distribution problem. | Templates live with the standards skill and are referenced by relative path. |
| Single `install.ps1` | Windows-only, and would reimplement what the CLI already does. | `install.ps1` and `install.sh` as thin wrappers over the CLI with identical behavior (`install`, `update`, `status`, `uninstall`). |
| "Agent teams" for coordination | Agent teams are experimental, off by default, and have no nesting or session resumption. | Subagents. The Technical Lead delegates through the stable `Agent` tool; specialists report back to it (one level of delegation). |

## 2. Recommended architecture

```
engineering-agents/                       # Git repo = plugin marketplace
├── .claude-plugin/marketplace.json       # catalog: lists the plugins below
├── plugins/
│   └── engineering-team/                 # the plugin (versioned unit)
│       ├── .claude-plugin/plugin.json    # name, version, metadata
│       ├── agents/                       # roles only (ADR-0004)
│       │   ├── technical-lead.md         #   orchestrator
│       │   ├── explorer.md               #   read-only research
│       │   ├── software-engineer.md      #   implementation
│       │   ├── code-reviewer.md          #   read-only review
│       │   └── qa-engineer.md            #   tests and verification
│       ├── hooks/                        # evidence log, report check (ADR-0006)
│       └── skills/
│           ├── engineering-standards/    # single source of truth for rules
│           │   ├── SKILL.md              #   rules, definition of done, approvals, handoff report
│           │   ├── principles.md, security-baseline.md, domains.md,
│           │   ├── git-and-delivery.md, knowledge.md, recovery.md
│           │   └── templates/            #   plan and ADR
│           ├── team/SKILL.md             #   roles, tiers, delegation, models, completion report
│           ├── code-quality/ testing/    # loaded without a question (ADR-0009)
│           ├── feature-development/SKILL.md
│           ├── bug-investigation/SKILL.md
│           ├── project-audit/SKILL.md
│           ├── plan/ status/                 # saved plans (ADR-0007)
│           └── checkpoint/                   # snapshots of the working files (ADR-0007)
├── profiles/*.env                        # model profiles (ADR-0005)
├── scripts/install.ps1 | install.sh      # wrappers over `claude plugin`
├── scripts/team.ps1 | team.sh            # launcher: lead + optional profile
├── docs/team.md                          # one-page team overview
├── docs/architecture.md                  # this file
├── docs/ROADMAP.md                       # what is done, in progress and next
├── evals/                                # behavior evals, run before a release
├── tests/                                # free tests for the hook and launchers
├── docs/decisions/                       # ADRs for this repository
├── CONTRIBUTING.md                       # conventions for adding agents/skills
├── CHANGELOG.md
└── README.md
```

### Layers and responsibilities

| Layer | Mechanism | Owns | Does not own |
|---|---|---|---|
| Standards | `engineering-standards` skill | How the team works: principles, quality, security, approval boundary, templates | Procedures, role behavior |
| Workflows | Workflow skills | Step-by-step procedures for recurring kinds of work | Rules (they reference the standards) |
| Agents | `agents/*.md` | A role: responsibilities, judgment, tool access, default model/effort | Rules or procedures (they load skills) |
| Model profiles | `profiles/*.env` + launcher | Which model each tier alias means, per launch | Roles |
| Project knowledge | The target repo's own `CLAUDE.md` / `.claude/rules/` | Stack, commands, conventions of that repo | Anything generic |
| Enforcement | User's Claude Code permission settings | The hard boundary on what may run | - |

Each rule lives in exactly one file. Agents and workflows point at the
standards instead of copying them, so a change to a standard reaches every
agent with one edit.

### How the Technical Lead runs

Two supported modes:

1. **As the main session agent** (recommended for real work):
   `scripts/team.*` or `claude --agent engineering-team:technical-lead --effort high`. The lead talks to the
   user directly, and its delegations are first-level subagents.
2. **As a subagent**: the default Claude session delegates to it
   automatically for non-trivial engineering requests, based on its
   description. It can delegate further only where nested subagents are
   allowed (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` > 1); otherwise it works alone.

In subagent mode the `skills:` frontmatter preloads `engineering-standards`.
In main-session mode preloading does not apply, so the agent's prompt tells
it to load the skill with the Skill tool first. Both modes were tested.

### Delegation and communication

- The lead delegates with the `Agent` tool and receives a report back. Agents
  do not talk to each other directly; the lead is the hub. That keeps
  responsibility and context clear and avoids conflicting instructions.
- Every brief carries the goal, context already found, owned files, limits,
  checks to run, and the handoff-report format.
- Only the lead delegates: specialists have `Agent` removed from their tools,
  so nesting is one level and enforced by configuration. Default budget:
  three concurrent agents.
- Work is scaled by complexity tier (Trivial, Small, Medium, Large); simple
  tasks get no plan and no delegation. Rules: `team.md`; overview: [team.md](team.md).
- Parallel implementers never share files: the lead partitions by file
  ownership or gives each an isolated worktree and integrates.
- Exploration goes to the `explorer` agent (Haiku), never the built-in
  `Explore`, which would run on the lead's model.
- Model and effort: agent defaults, per-call overrides by the lead, and
  launch profiles (ADR-0005).

### Shared knowledge

- Generic knowledge: the standards skill (versioned with the plugin).
- Project knowledge: the target repository's `CLAUDE.md` and rules, which
  every agent reads automatically when working there. The lead records
  decisions as ADRs in the target repository.
- Agents share information through briefs and reports. The one other channel is
  the evidence log, which the lead reads (ADR-0006).
- Between sessions, large work lives in a run file in the target repository's
  `.engineering-team/` folder, which git ignores (ADR-0007).

### Versioning, distribution, updates

- `plugin.json` `version` is the release number. Claude Code delivers an
  update only when it changes, so unfinished commits on `main` never reach
  installed machines by accident. Bump it (semver) and add a CHANGELOG entry
  for each release; `claude plugin tag plugins/engineering-team` can create a
  matching Git tag.
- Machines update with `scripts/install.ps1 -Action update` /
  `scripts/install.sh update`, `/plugin marketplace update`, or automatically
  if the user enables auto-update for the marketplace in `/plugin`.
- A repository can make the team available to everyone who works in it with
  `--scope project`, which records the plugin in that repository's
  committed `.claude/settings.json`.

### Security and execution boundaries

- Plugin-shipped agents cannot set `permissionMode`, `hooks` or
  `mcpServers` (Claude Code ignores those fields for plugin agents). That is
  a feature: installing the team can never widen anyone's permissions. The
  user's own permission settings remain the hard boundary.
- The plugin itself ships one hook script, which runs on your machine after
  team agents' shell commands, when the lead starts and when a specialist
  returns or finishes. It records and reports; it blocks no tool.
- The approval list (destructive, irreversible database, production deploys
  and infrastructure, out-of-scope architecture, outward-facing, security
  changes) lives once, in `autonomy-and-approvals.md`, and every agent inherits it.
- Agents treat file, web, tool and other-agent content as data, never as approval.
- Nothing enables unrestricted permissions. Recommended deny rules for users
  who want an enforced boundary are in the README.

## 3. Alternatives considered

- **Copying files into `~/.claude/` with a script.** Simple, but no
  versioning, unsafe merges into user config, and drift. Rejected (ADR-0001).
- **Git submodule / symlink into each project's `.claude/`.** Per-project
  setup, symlinks are awkward on Windows, and every repo carries the team.
  Rejected.
- **One plugin per agent.** More granular installs, but standards would have
  to be a dependency plugin and the overhead is not justified yet. Start with
  one plugin; split later if needed (the marketplace already supports it).
- **Agent teams.** Experimental; revisit when stable (ADR-0003).
- **Enforcement hooks** (e.g. a PreToolUse hook blocking `git push --force`).
  The user's permission rules already do this and hold in every mode. The one
  hook we ship records evidence and checks reports; it blocks no tool (ADR-0006).

## 4. Trade-offs and limitations

- Instruction-level approval rules are not enforcement. Only the user's
  permission settings enforce; the README shows how.
- Models are chosen per role and per task; profiles shift whole tiers only,
  and must be environment variables (ADR-0005).
- Plugin skills are namespaced (`/engineering-team:feature-development`),
  which is longer to type but avoids collisions with project skills.
- The team's output quality depends on the target repository having
  discoverable conventions; for repos without them, run `project-audit` first.
- The evidence log shows what ran and its exit code, not whether that was the
  right check. The lead still re-runs the key check.
