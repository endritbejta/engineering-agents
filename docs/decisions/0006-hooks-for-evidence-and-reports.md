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
