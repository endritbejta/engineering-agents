---
name: checkpoint
description: Save, compare and restore snapshots of the working files, including uncommitted and new files. Use before a risky step, to see which files changed since a point and whether they were in scope, or to go back after a failed attempt.
argument-hint: "save [label] | list | changed <id> [paths] | restore <id>"
---

# Checkpoint

Request: $ARGUMENTS

Run the script in this skill's folder from anywhere in the repository:

- Bash: `sh "${CLAUDE_SKILL_DIR}/checkpoint.sh" <command>`
- PowerShell without Bash: `powershell -NoProfile -ExecutionPolicy Bypass -File "${CLAUDE_SKILL_DIR}/checkpoint.ps1" <command>`

| Command | Does |
|---|---|
| `save [label]` | Snapshots all files git does not ignore and prints an id. Changes no file, staged change, commit or stash |
| `list` | Shows the snapshots |
| `changed <id> [path...]` | Lists files that differ from a snapshot or commit, leaving out the given paths |
| `restore <id>` | Shows what going back would undo, and changes nothing |
| `restore <id> --approved` | Goes back, after saving the current state so it can be undone |

**Restoring needs the user's approval every time.** Run `restore <id>` first,
show the user the list, and use `--approved` only after they say yes to that
list. A user asking you to restore a named checkpoint still needs to see the
list if it would delete files or undo work that is not yours.

**Limits:** ignored files (such as `.env` or build output), changes inside
submodules, databases and anything outside the repository are not saved. Commits
stay on the branch. Snapshots are local and are not pushed.
