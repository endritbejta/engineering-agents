# Engineering Agents

A reusable AI software engineering team for [Claude Code](https://code.claude.com),
distributed as a Claude Code **plugin marketplace**. Install it once per
machine and use it in any repository, whatever the stack.

The `engineering-team` plugin provides:

| Component | Name | What it does | Default model / effort |
|---|---|---|---|
| Agent | `technical-lead` | Engineering manager + architect: inspects, classifies, decides, delegates, validates, reports with evidence | opus / high |
| Agent | `explorer` | Read-only code and docs research | haiku / low |
| Agent | `software-engineer` | Implements assigned changes in any stack, with tests | sonnet / medium |
| Agent | `code-reviewer` | Independent read-only review, security focus on request | opus / high |
| Agent | `qa-engineer` | Test strategy, acceptance/regression tests, verification | sonnet / medium |
| Skill | `engineering-standards` | The shared rulebook: principles, quality, testing, security, domains, git, team and delegation rules, approvals, definition of done, templates | - |
| Skill | `feature-development`, `bug-investigation`, `project-audit` | Procedures, scaled to task complexity | - |
| Skill | `plan`, `status` | Save a plan without building it; see where saved plans stand | - |
| Skill | `checkpoint` | Snapshots of your files, including uncommitted ones; removes old ones when you ask | - |
| Skill | `onboard` | Propose a short `CLAUDE.md` with tried commands, or a small update to yours | - |

All names are prefixed `engineering-team:` (e.g. `/engineering-team:project-audit`).

- **How the team works** (one page): [docs/team.md](docs/team.md)
- Why it is built this way: [docs/architecture.md](docs/architecture.md) and [docs/decisions/](docs/decisions/)
- How to extend it: [CONTRIBUTING.md](CONTRIBUTING.md)

## Requirements

- Claude Code installed and signed in (`claude --version` works).
- Access to this GitHub repository. For a private repository, Git on the
  machine must be able to clone it (GitHub CLI login or Git Credential Manager).

## Install

**Windows (PowerShell):**

```powershell
git clone https://github.com/endritbejta/engineering-agents.git
cd engineering-agents
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1
```

**macOS / Linux:**

```bash
git clone https://github.com/endritbejta/engineering-agents.git
```
```bash
cd engineering-agents && ./scripts/install.sh
```

The script checks for the `claude` CLI, adds the `engineering-agents`
marketplace from GitHub (if missing), installs or updates the plugin, and
validates that it is installed and enabled. It is safe to re-run. It only
calls the official `claude plugin` CLI, which adds its own two settings
entries and leaves the rest of your configuration alone.

**Without the script** (any OS):

```bash
claude plugin marketplace add endritbejta/engineering-agents
```
```bash
claude plugin install engineering-team@engineering-agents
```

Restart Claude Code (or run `/reload-plugins`) after installing.

### Options

| PowerShell | Bash | Meaning |
|---|---|---|
| `-Action install` | `install` | Default. Add marketplace if missing, install or update |
| `-Action update` | `update` | Pull the latest release |
| `-Action status` | `status` | Show installed version; exit 1 if missing or disabled |
| `-Action uninstall` | `uninstall` | Remove plugin and marketplace only |
| `-Source <src>` | `--source <src>` | `owner/repo` (default), git URL, or local clone path; append `#<ref>` to pin a branch or tag |
| `-Scope <scope>` | `--scope <scope>` | `user` (default, all projects), `project` (shared via the repo's `.claude/settings.json`), `local` |

## Update

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1 -Action update
```
```bash
./scripts/install.sh update
```

Or inside Claude Code: `/plugin marketplace update engineering-agents`. To
update automatically, enable auto-update for the marketplace in `/plugin`.
Machines receive a new release only when the plugin `version` is bumped.

## Use

Start a session led by the Technical Lead (recommended for real work):

```bash
claude --agent engineering-team:technical-lead --effort high
```

Include `--effort high`: Claude Code does not apply the lead's own effort
setting to a main session, and it would run at medium. The launcher below adds
it for you.

### Choosing models and effort

Each agent has a default model and effort (table above), and the Technical
Lead raises or lowers them per task. To change them for a whole session, use
the launcher in your clone. It starts the lead, optionally loads a model
profile, and passes every other argument to `claude`. It also starts parallel
engineers' worktrees from your current commit
([scripts/team-settings.json](scripts/team-settings.json)); if you pass your own
`--settings`, include that setting:

| Goal | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Defaults | `scripts/team.sh` | `.\scripts\team.ps1` |
| The defaults, by name | `scripts/team.sh --profile balanced` | `.\scripts\team.ps1 -ModelProfile balanced` |
| Cheaper: Opus roles run on Sonnet | `scripts/team.sh --profile economy` | `.\scripts\team.ps1 -ModelProfile economy` |
| Stronger: every role up one tier | `scripts/team.sh --profile max-quality` | `.\scripts\team.ps1 -ModelProfile max-quality` |
| Override only the lead's own model/effort | `scripts/team.sh --model sonnet --effort medium` | `.\scripts\team.ps1 --model sonnet --effort medium` |

Write your own profile as a `.env` file, starting from
[profiles/custom.env.example](profiles/custom.env.example); see [profiles/README.md](profiles/README.md).
Inside a session, `/model` and `/effort` change the lead's model and effort.
Details and limitations: [docs/team.md](docs/team.md#models-and-effort).

Or work in a normal session: Claude delegates non-trivial engineering
requests to the Technical Lead automatically, and you can ask for it by name
("use the technical-lead agent to ..."). Run workflows directly:

```text
/engineering-team:onboard
/engineering-team:project-audit
/engineering-team:project-audit full
/engineering-team:feature-development add CSV export to the reports page
/engineering-team:bug-investigation checkout fails with 500 when the cart is empty
```

To make it the default in one repository, add this to that repository's
`.claude/settings.json`. The last two settings do what the launcher does:

```json
{
  "agent": "engineering-team:technical-lead",
  "effortLevel": "high",
  "worktree": { "baseRef": "head" }
}
```

### Audits and cost

`/engineering-team:project-audit` is the **quick** audit: one reviewer on a
cheaper model, serious security and correctness problems only. Add `full` for
architecture, code quality, tests, dependencies, operations and technical debt.
Measured at list price: quick $0.25 to $0.65, full $0.40 on a
repository of a few files and $2.80 on one of 22,000 lines ($3.99 on a larger
real project with 0.5.1). A quick audit misses things: on the 22,000 line
project both found the four serious seeded problems, and only the full one found
further real defects, such as a revoked share link that kept working.

To see what a session cost, run `/usage` in it (or add `--output-format json` to
`claude -p` and read `total_cost_usd`). It includes every agent and is an
estimate at list price; on a Pro or Max plan it is not your bill. The team is
not told this figure, so it does not report one.

### Plan first, and continue later

```text
/engineering-team:plan add gift cards that can pay for part of a cart
```

This writes a plan to `.engineering-team/` in your repository and builds nothing.
Read it, edit it if you like, then say "carry out the plan", now or in a new session.
Larger tasks get such a file automatically and keep it up to date, so if a
session ends in the middle, start a new one and say **"continue the interrupted
work"**. `/engineering-team:status` shows what is done, checked against the code.
Git ignores the folder.

### Go back after a failed attempt

Before risky steps the lead saves a checkpoint of your files, including
uncommitted and new ones. Ask it to "go back to the checkpoint": it shows what
that would undo and waits for your approval. The files from before are saved
first, so you can return to them, and it refuses if a file it cannot save is in
the way. Checkpoints do not cover files git ignores, submodules or databases.
Claude Code's own `/rewind` does not restore files that specialists changed.

### Make the team available to everyone in a repository

From the target repository:

```bash
claude plugin install engineering-team@engineering-agents --scope project
```

This records the marketplace and plugin in the repository's committed
`.claude/settings.json`. Teammates are prompted to install it when they trust the folder.

### Project-specific knowledge

The team reads each repository's own `CLAUDE.md` and `.claude/rules/`. Put
the stack, commands and conventions of that project there; the team's
generic standards stay in this repo.

`/engineering-team:onboard` writes that file for you: it reads the repository,
runs each command before listing it (or marks it not verified), and shows the
text. The file is not written until you say yes. If you already have a `CLAUDE.md`,
you get a small diff instead. After larger tasks the lead checks the file and
tells you which entries the change made wrong, with a suggested fix.

## Commits

Finished, verified work is committed on a working branch, even a one-line fix.
Your request and your project's conventions come first, partial or failing work
stays uncommitted, your own uncommitted changes are left alone, and nothing is
pushed without your approval. Every report says what is committed and what is not.

## Permissions and safety

The Technical Lead works autonomously on ordinary engineering and stops for
explicit approval before destructive operations, irreversible database
changes, production deployments and infrastructure changes, out-of-scope
architectural changes, outward-facing actions and security-sensitive changes
(full list: "Autonomy and approvals" in the standards skill).

Those are instructions. **Enforcement comes from Claude Code's permission
settings,** which the plugin cannot change.

### Fewer questions

In the default mode Claude Code asks before edits and commands, and a team asks
more than one agent. [docs/permissions.md](docs/permissions.md) has a small set
of allow rules you can copy, what they do not protect against, and auto mode. For
one small fix in a test: 7 questions without the rules, 2 to 3 with them.

### Choose how much it may do alone

Claude Code's permission modes work with the team as they are. Add one to the
launcher, or press Shift+Tab during a session:

| You want | Start with | Tested result for "fix the typo and commit" |
|---|---|---|
| A plan only | `scripts/team.sh --permission-mode plan` | Described the steps, changed nothing |
| To approve each step | `scripts/team.sh --permission-mode manual` | Stopped at each edit and command that needs approval |
| It to work alone | `scripts/team.sh --permission-mode auto` | Fixed and committed on a new branch |

### Block what must never happen

Add rules to `~/.claude/settings.json` and adapt them to your tools. `ask`
always stops for your approval and `deny` always refuses, in every mode:

```json
{
  "permissions": {
    "ask": [
      "Bash(git push *)",
      "Bash(git reset --hard *)",
      "Bash(terraform apply *)",
      "Bash(kubectl apply *)",
      "Bash(kubectl delete *)"
    ],
    "deny": [
      "Bash(git push --force*)",
      "Bash(git push * --force*)",
      "Bash(git push -f*)",
      "Bash(git push * -f*)",
      "Bash(git push * +*)"
    ]
  }
}
```

In tests these stopped `git push --force`, `git push origin main --force`,
`-f`, `--force-with-lease` and `+main`. They match the text of a command, so
another spelling can slip past: `git -C . push origin main --force` did. For
branches that matter, also turn on **branch protection** on GitHub.

On Windows without Git Bash, Claude uses the PowerShell tool instead of Bash, and
`Bash(...)` rules do not apply to it. Repeat each rule as `PowerShell(...)`.

### What the plugin records

In team sessions, a hook writes each shell command an agent runs, and whether
it succeeded, to `engineering-team-evidence.log` in that session's folder under
`~/.claude/projects/` (or your `CLAUDE_CONFIG_DIR`). The lead is told the path
and uses the log to check claims such as "tests passed"; only your user can read
it, and a later session led by the Technical Lead deletes it once it is 30 days
old. It never stores command output, and it hides
values that look like secrets, on a best-effort basis. The body of a heredoc that
`cat` or `tee` only writes out is logged as its line count. A command still over
4000 characters keeps its start and its end; what is between is not logged. Other sessions are
ignored. Before 0.5.1 this log was written only in cloud containers. Details:
[ADR-0006](docs/decisions/0006-hooks-for-evidence-and-reports.md).

## Repository layout

```
.claude-plugin/marketplace.json     marketplace catalog
plugins/engineering-team/           the plugin
  .claude-plugin/plugin.json        name and version
  agents/                           technical-lead, explorer, software-engineer,
                                    code-reviewer, qa-engineer
  skills/engineering-standards/     rules, approvals, templates (single source of truth)
  skills/team/, code-quality/, testing/
  skills/feature-development/
  skills/bug-investigation/
  skills/project-audit/
  skills/plan/, status/, checkpoint/, onboard/
  hooks/                            evidence log and report check
profiles/                           model profiles (.env) for the launcher
scripts/install.ps1, install.sh     install / update / status / uninstall
scripts/team.ps1, team.sh           launch the team, optionally with a profile
evals/                              behavior evals (run before a release)
tests/                              free tests for the hook, launchers and permission rules
docs/ROADMAP.md                     what is done, in progress and next
docs/team.md                        how the team works (start here)
docs/architecture.md                design and trade-offs
docs/decisions/                     ADRs for this repository
.github/workflows/validate.yml      CI: manifests, hook and scripts on Linux, macOS, Windows
CONTRIBUTING.md                     adding agents and skills, releasing
CHANGELOG.md
```

## Validation

```bash
claude plugin validate . --strict
```
```bash
claude plugin validate ./plugins/engineering-team --strict
```
