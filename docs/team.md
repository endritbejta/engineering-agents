# How the team works

A one-page overview. The authoritative rules are in the
`engineering-standards` and `team` skills (under `plugins/engineering-team/skills/`);
this page summarises them.

## The team

| Agent | Role | Edits files? | Delegates? | Default model / effort |
|---|---|---|---|---|
| `technical-lead` | Engineering manager + architect. Owns the outcome. | Yes | Yes (only agent that does) | opus / high |
| `explorer` | Read-only research and code mapping | No | No | haiku / low (max 40 turns) |
| `software-engineer` | Implements assigned changes, any stack, with unit tests | Yes, only owned files | No | sonnet / medium |
| `code-reviewer` | Independent review; security focus on request | No | No | opus / high |
| `qa-engineer` | Test strategy, acceptance/regression tests, verification | Test files only | No | sonnet / medium |

Deliberately **not** separate agents: frontend, backend, database, DevOps,
security and architect. Domain knowledge lives in the shared domain
checklists, and two `software-engineer` instances can work in parallel on
frontend and backend files. Reasons: [ADR-0004](decisions/0004-team-roster.md).

## How a request flows

```
user ──► technical-lead
           1. inspect repo (itself, or explorer agents)
           2. classify: Trivial | Small | Medium | Large
           3. evaluate the requested approach, decide
           4. implement ─ itself (Trivial/Small)
                        └ software-engineer(s), ≤3 in parallel, disjoint files
           5. verify: tests, lint, build, diff scope   (+ qa-engineer for Large)
           6. review: self (Small) / code-reviewer (Medium, Large)
           7. validate every handoff, then report with evidence
```

| Tier | Plan | Delegation | Review |
|---|---|---|---|
| Trivial | none | none | check run + self-review of diff |
| Small | one line | optional, one engineer | self-review of diff |
| Medium | short inline | selective | independent |
| Large | saved run file + ADRs | parallel specialists | independent + QA |

Specialists report back with a short **handoff report** (status, files,
decisions, checks run, remaining issues, risks). A hook sends a specialist back
once if the status, checks or remaining issues are missing, records which
commands really ran and whether they succeeded, and tells the lead where that
log is. The lead compares the report with it, checks the diff and re-runs key
checks before accepting anything, and finishes with a **completion report**
scaled to the tier. Without a log, it says so.

A brief gives the specialist the exact test, lint and build commands. Nothing
is done while its checks still run. Finished, verified work is committed on a
working branch, unless you or the project say otherwise, and the report says
what is committed and what is not.
Why and how: [ADR-0006](decisions/0006-hooks-for-evidence-and-reports.md).

## Questions and cost

In the default permission mode Claude Code asks before edits and commands. The
team keeps its commands plain so that fewer of them ask; what you can add, and
auto mode, are in [permissions.md](permissions.md).

The lead is not told what a task costs and does not guess. `/usage` shows the
session's total, all agents included, at list price.

`/engineering-team:project-audit` runs a quick audit; add `full` for the whole one.

## Project knowledge

| Moment | What happens |
|---|---|
| `/engineering-team:onboard` | Proposes `CLAUDE.md`, or a small diff to yours. Each listed command was run, or is marked not verified |
| End of Medium or Large work | The lead checks `CLAUDE.md`, rules and decision records against the change, and reports entries that are now wrong |

No instruction file (`CLAUDE.md`, rules, or a file they import) is written until
you approve the text. Rules: `knowledge.md` in the standards. Why:
[ADR-0008](decisions/0008-project-knowledge.md).

## When things go wrong

| Situation | What the lead does |
|---|---|
| The session ends in the middle | A new session reads the run file in `.engineering-team/`, checks it against the code, and continues with what is really left |
| A task fails | Same agent with the exact failure, then a stronger new agent, then a new plan, then it asks you. Never the same attempt twice |
| A step is risky | Saves a checkpoint first. Going back needs your approval |
| An engineer edits other files | The scope check lists every such file, and the lead has it undone or names it in the report |

Rules: `recovery.md` in the standards. Why: [ADR-0007](decisions/0007-recovery.md).

## Project settings

The team has no configuration file of its own. What a project would put there
already has a place, which Claude Code reads without the plugin:

| You want | Put it in | How strong |
|---|---|---|
| The commands that check the project | `CLAUDE.md` (`/engineering-team:onboard` proposes it) | An instruction the team follows |
| Files the team must not change | A sentence in `CLAUDE.md` | An instruction |
| The same, enforced | `permissions.deny` in `.claude/settings.json`, for example `"Edit(vendor/**)"` | Claude Code refuses the edit |
| Which models the roles use | A [profile](../profiles/README.md), chosen at launch | Applies to every agent of that tier |

A deny rule covers Claude Code's file tools, not every shell command that writes
a file; see [permissions.md](permissions.md). A model cannot be fixed per project
by a settings file (ADR-0005).

## Models and effort

Three layers, each with one job:

| Layer | Where | Use it to |
|---|---|---|
| **Agent defaults** | `model:` / `effort:` in each `agents/*.md` | Set what a role normally needs |
| **Per-task choice** | The lead passes `model` / `effort` on the Agent call, using the routing table in the `team` skill | Escalate hard tasks, de-escalate easy ones |
| **Profiles** | `profiles/*.env`, loaded by `scripts/team.sh` / `team.ps1` | Shift the whole team for one launch |

Main session: `--model` and `--effort` override the lead's own model and
effort, for example `scripts/team.sh --model sonnet --effort medium`. Without
the launcher, add `--effort high` yourself: Claude Code does not apply the
lead's `effort:` line to a main session, which then runs at medium (tested).

Precedence, as documented by Claude Code (model order also confirmed by
tests here, including that an agent's `model:` beats
`CLAUDE_CODE_SUBAGENT_MODEL` unless `_FORCE=1` is set):

- **Model of a subagent:** Agent-call `model` > agent `model:` >
  `CLAUDE_CODE_SUBAGENT_MODEL` > caller's model. Setting
  `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` makes the environment variable win.
- **Effort of a subagent:** `CLAUDE_CODE_EFFORT_LEVEL` > Agent-call `effort`
  > agent `effort:` > `CLAUDE_CODE_SUBAGENT_EFFORT` > session effort (same
  model only).
- **What a tier alias means** (`opus`, `sonnet`, `haiku`): the
  `ANTHROPIC_DEFAULT_*_MODEL` environment variables. Profiles set these.

Limitations:

- Profiles shift tiers, not individual agents. To change one role's default,
  edit its `model:` line.
- Profiles must be environment variables. `env` in `settings.json` or
  `--settings` does not change the model behind an agent's alias (tested,
  Claude Code 2.1.352). That is why there is a launcher.
- Effort levels depend on the model; an unsupported level falls back to the
  highest supported one below it. The effort in use is visible in the input
  Claude Code gives to hooks, which is how these settings were checked.
- Nothing names a model version: agents and profiles use tier names, and
  Claude Code decides the current model for each tier. On Bedrock, Vertex and
  Foundry that can be an older model than on the Anthropic API.
- A managed `availableModels` allowlist overrides all of the above.
- The lead delegates reliably when it is the **main session agent** (tested).
  When the lead itself runs as a subagent, it can delegate only if nested
  subagents are allowed (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` above 1;
  the documented default is 3). Some hosted environments set it to 1; then
  the lead works alone in subagent mode. Use `scripts/team.*` or
  `claude --agent` for team work.

## Where things live

```
plugins/engineering-team/agents/          the five agents (role only)
plugins/engineering-team/skills/
  engineering-standards/                  rules, approvals, report formats, templates
  team/ code-quality/ testing/            delegation rules, code and test rules
  feature-development/ bug-investigation/ project-audit/   procedures
  plan/ status/ checkpoint/               saved plans and snapshots
  onboard/                                proposes the project's CLAUDE.md
profiles/                                 model profiles (.env)
scripts/install.*                         install / update / status / uninstall
scripts/team.*                            launch the team, optionally with a profile
plugins/engineering-team/hooks/           evidence log and report check
evals/  tests/                            behavior evals; free hook and launcher tests
```
