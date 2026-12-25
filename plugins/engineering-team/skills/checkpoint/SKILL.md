---
name: checkpoint
description: Save, compare, restore and clean up snapshots of the working files, including uncommitted and new files. Use before a risky step, to see which files changed since a point and whether they were in scope, or to go back after a failed attempt.
argument-hint: "save [label] | list | changed <id> [paths] | restore <id> | prune <days> | delete <id>"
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
| `prune <days>` | Shows the snapshots older than that, and deletes nothing |
| `delete <id>...` | Deletes exactly these snapshots, or none if one does not exist |

Delete only when the user asked to remove checkpoints: show the list first
(`prune` or `list`) and delete what they said yes to. Never as part of other work.

**Before restoring:**

1. Only the lead restores, and only after every engineer working in this folder
   has stopped: it affects the whole working tree.
2. Run `restore <id>` first and show the user the list. Use `--approved` only
   after they say yes to that list, every time, even if they named the checkpoint.
3. If it refuses because something without a backup is in the way, ask the user
   what to do with it. Never move or delete it yourself.
4. Afterwards, reopen the tasks in the run file whose work is gone.

To get one file back, there is no need to restore everything:
`git show refs/engineering-team/checkpoints/<id>:<path>` prints it. (Redirecting
that to a file in Windows PowerShell changes the encoding; use `cmd /c` for it.)

**Limits:** ignored files (such as `.env` or build output), submodules and other
repositories inside this one, databases, and anything outside the repository are
not saved. Files are stored the way git stores them, so line endings, content that
a git filter strips, and permissions other than "executable" can differ in files
that are restored. Commits stay on the branch. Snapshots are local and not pushed.
