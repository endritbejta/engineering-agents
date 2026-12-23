# ADR-0007: Run files and git checkpoints for recovery

- Status: accepted
- Date: 2026-12-23

## Context
Plans lived only in the conversation. When a session ended, the request and the
progress were lost: in a test that killed 0.3.0 in the middle of four tasks, a new
session never finished them, and one reported the work as complete. Claude Code's
`/rewind` does not restore files changed by subagents or shell commands.

## Decision
1. **Run file.** Large work is tracked in `.engineering-team/<date>-<name>.md` in the
   target repository: goal, criteria, tasks with owner, files, dependencies, state and
   evidence, and a log. The folder holds a `.gitignore` with `*`. A new session checks
   each finished task against the code before trusting it.
2. **Checkpoints.** A script snapshots the working files into a commit under
   `refs/engineering-team/checkpoints/`, using its own index, so files, staged changes,
   branches and the stash stay as they are. Restoring first shows what would be undone,
   needs `--approved`, proves that a copy of the current files exists, changes only the
   files that differ, and checks the result. It refuses when something that is in no copy
   is in the way: an ignored file, or a file in another repository. Two rounds of
   independent review reproduced five ways in which earlier versions lost files; each
   is now a test in `tests/checkpoint.py`.
3. **Failure ladder.** Same agent with the failure; stronger new agent; new plan;
   ask. A resumed agent cannot change model, so a stronger one has to be new.

## Options considered
- **Run file in `.claude/`** - Claude Code protects that folder and would ask for
  permission on every update.
- **Run file committed to the repository** - puts working notes in the user's history.
- **Agent memory or the session's task list** - not shared between sessions, or not
  reviewable by the user.
- **Checkpoints as commits on the branch** - mixes the user's unfinished work into
  history. **`git stash`** - changes the working files, and plain `git stash create`
  leaves out new files.
- **Git commands as instructions, without a script** - needs different syntax in each
  shell, and a mistake while restoring loses work.

## Consequences
The run file is only as good as its last update; the check against the code covers
that. `--approved` is a reminder, not enforcement: for that, add an `ask` rule for
the script. Checkpoints leave out ignored files, submodule contents and anything
outside the repository. They stay until deleted (`git update-ref -d <ref>`).
