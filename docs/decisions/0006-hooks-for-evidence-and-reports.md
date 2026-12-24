# ADR-0006: Hooks record evidence and check reports

- Status: accepted
- Date: 2026-12-23

## Context
0.2.0 shipped no hooks: they needed a script that runs on every platform and
would affect sessions that do not use the team. So "never claim success without
evidence" was only an instruction, and the lead could not see what a specialist
had really run.

## Decision
Ship one small hook that only reports and never blocks a tool:
1. After each shell command by a team agent, it adds a line to
   `engineering-team-evidence.log` in the session's scratchpad directory.
2. When a specialist finishes without the required report sections, it sends the
   specialist back once. If the report is still incomplete, it notes that in the log.

It ignores every session and agent that is not `engineering-team:*`, and it
does nothing when something unexpected happens.

**One command line for every platform.** Claude Code runs hooks with `sh` on macOS
and Linux, Git Bash on Windows, or PowerShell when Git Bash is missing.
`. "<path>/run.ps1"` is valid in all of them, and `run.ps1` is written so that
each shell runs only its own part. CI checks all four setups with the real CLI.

**Privacy.** Command output is never logged, and values that look like secrets are
replaced. That is best effort: a secret in an unusual form can get through. The
log stays on the machine, in a folder Claude Code uses for temporary files.

## Options considered
1. **Shell plus PowerShell scripts (chosen)** - nothing to install; two versions
   of the logic, kept equal by a shared test suite.
2. **Node or Python script** - one version, but neither is sure to be installed.
3. **Two hooks, one per shell** - the wrong one fails with an error on every command.
4. **A file without extension for sh next to a `.ps1`** - PowerShell picks the
   file without extension and silently does nothing (tested).
5. **Hooks that a model evaluates** - no script, but slower, costs money, and
   cannot write a log.

Blocking dangerous commands stays with the user's permission rules, which
Claude Code enforces and which hold in every mode.

## Consequences
The lead can compare claims with what ran. The log shows success or failure, not
meaning: `npm test | tail` is `ok` even when tests fail, so the lead still re-runs
the key check. A log line may be missing if the session ends abruptly or many agents write at
the same moment; missing means unproven, not false. Agents can write to the scratchpad, so this guards
against mistakes, not against a deliberately deceptive agent.

## Correction, 2026-12-24 (0.5.1)

**The log described above did not exist on normal installations.** The hook
wrote it to the `scratchpad_dir` field of the hook input and did nothing when the
field was missing. Claude Code 2.1.358 sends it in a cloud container, but not on
a normal computer. The tests always supplied the field, and the evals ran in a
cloud container, so from 0.3.0 to 0.5.0 nobody noticed. The report check
(point 2 of the decision) did work, but its `INCOMPLETE` note was lost too.

**Changed in 0.5.1**

- The log is in the session's own folder, next to its transcript:
  `~/.claude/projects/<project>/<session>/engineering-team-evidence.log`
  (`CLAUDE_CONFIG_DIR` moves it with the rest). The path comes from
  `transcript_path`, which every hook gets, and is the same in every setup.
- The hook tells the lead that path: when the lead's session or subagent starts,
  and whenever a team specialist returns. It says so when the log cannot be written.
- Only the user can read the file (on Windows it has the permissions of the
  folder, which in the user profile is the same). When a lead session starts,
  the hook deletes logs older than 30 days.

**Why this folder** (tested with 2.1.358, default permission mode):

| Location | Reading it with `Read` or `cat` | Verdict |
|---|---|---|
| Plugin data folder (`CLAUDE_PLUGIN_DATA`, also set with `--plugin-dir`) | Permission prompt | Rejected |
| A folder of our own in the system temp folder | Permission prompt | Rejected |
| The session's folder | No prompt; writing there still prompts | Chosen |

The permission behavior and the folder's place next to the transcript are how
Claude Code works today, not a documented promise. The `evidence` eval case fails
if either changes. An agent in a mode that writes without asking can still edit
the log, so as before it guards against mistakes, not deliberate deception.

